import argparse
import getpass
import json
import os
import re
import sqlite3
import sys
from contextlib import closing, contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import intel_invites

# The existing internal ticket adapter is installed separately on the main host.
try:
    import site_sso
except ModuleNotFoundError as error:
    if error.name != 'site_sso':
        raise
    site_sso = None

DB = Path(os.environ.get('RYDER_SITE_DB', '/var/lib/ryder-site/site.sqlite3'))
ORIGIN = os.environ.get('RYDER_SITE_ORIGIN', 'https://ryder-sun-ai.com')
TZ = ZoneInfo('Asia/Shanghai')
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}')
PAGES = {'/', '/resources', '/business', '/intel', '/intel-preview', '/project/meldwork',
         '/project/intelligence-engine', '/legal', '/privacy'}
PURPOSES = {'promotion', 'collaboration', 'speaking', 'other'}
METHODS = {'email', 'wechat', 'other'}
BODY_LIMIT = 24576

SCHEMA = '''
CREATE TABLE IF NOT EXISTS page_view (
  id TEXT PRIMARY KEY, session TEXT NOT NULL, path TEXT NOT NULL,
  started TEXT NOT NULL, seconds INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS page_view_started ON page_view(started);
CREATE TABLE IF NOT EXISTS inquiry (
  id TEXT PRIMARY KEY, created TEXT NOT NULL, purpose TEXT NOT NULL,
  name TEXT NOT NULL, organization TEXT NOT NULL, method TEXT NOT NULL,
  contact TEXT NOT NULL, details TEXT NOT NULL, product TEXT NOT NULL, brief TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS inquiry_created ON inquiry(created);
'''


def connect():
    connection = sqlite3.connect(DB, timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with closing(connect()) as connection, connection:
        connection.execute('PRAGMA journal_mode=WAL')
        connection.executescript(SCHEMA + intel_invites.SCHEMA + (site_sso.SCHEMA if site_sso else ''))
        connection.execute('BEGIN IMMEDIATE')
        if not any(row['name'] == 'detail' for row in connection.execute('PRAGMA table_info(intel_activity)')):
            connection.execute("ALTER TABLE intel_activity ADD COLUMN detail TEXT NOT NULL DEFAULT ''")
        connection.execute('''INSERT OR IGNORE INTO intel_invite_device (invite_id,device_digest,registered)
            SELECT r.invite_id,r.device_digest,r.registered FROM intel_registration r
            JOIN intel_invite i ON i.id=r.invite_id WHERE i.kind IN ('single','permanent')''')


def valid_id(value):
    return isinstance(value, str) and UUID.fullmatch(value) is not None


def field(payload, key, minimum, maximum):
    raw = payload.get(key, '')
    if not isinstance(raw, str) or len(raw) > maximum + 10:
        raise ValueError(key)
    value = raw.strip()
    if not minimum <= len(value) <= maximum or any(not (ch.isprintable() or ch == '\n') for ch in value):
        raise ValueError(key)
    return value


def save_contact(connection, payload, now):
    allowed = {'id', 'purpose', 'name', 'organization', 'method', 'contact',
               'details', 'product', 'brief', 'website', 'consent'}
    if payload.keys() - allowed:
        raise ValueError('fields')
    if field(payload, 'website', 0, 120):
        return
    if not valid_id(payload.get('id')) or payload.get('consent') is not True:
        raise ValueError('consent')
    purpose = field(payload, 'purpose', 1, 20)
    method = field(payload, 'method', 1, 20)
    if purpose not in PURPOSES or method not in METHODS:
        raise ValueError('choice')
    contact = field(payload, 'contact', 3, 160)
    if '\n' in contact or (method == 'email' and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', contact)):
        raise ValueError('contact')
    promotion = purpose == 'promotion'
    row = (payload['id'], now.isoformat(), purpose, field(payload, 'name', 1, 80),
           field(payload, 'organization', 0, 120), method, contact,
           field(payload, 'details', 10, 2500), field(payload, 'product', 1 if promotion else 0, 160),
           field(payload, 'brief', 0, 1500))
    connection.execute('INSERT INTO inquiry VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING', row)


def save_intel_request(connection, payload, now):
    """Receive a trial inquiry without issuing credentials or attaching a visitor session."""
    if payload.keys() != {'id', 'name', 'contact', 'organization', 'department', 'role', 'consent'}:
        raise ValueError('fields')
    if not valid_id(payload['id']) or payload['consent'] is not True:
        raise ValueError('consent')
    roles = {'student': '学生', 'teacher': '老师', 'other': '其他'}
    role = field(payload, 'role', 1, 12)
    name = field(payload, 'name', 1, 80)
    organization = field(payload, 'organization', 1, 120)
    department = field(payload, 'department', 1, 120)
    contact = field(payload, 'contact', 3, 160)
    if role not in roles or any('\n' in value for value in (name, organization, department, contact)):
        raise ValueError('profile')
    if '@' in contact and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', contact):
        raise ValueError('contact')
    row = (payload['id'], now.isoformat(), 'intel_trial', name, organization,
           'email' if '@' in contact else 'other', contact,
           f'院系或部门：{department}\n使用者身份：{roles[role]}', '情报引擎', '')
    connection.execute('INSERT INTO inquiry VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING', row)


def save_metric(connection, payload, now):
    if payload.keys() != {'id', 'session', 'page', 'seconds'}:
        raise ValueError('fields')
    view, session, page, seconds = (payload[key] for key in ('id', 'session', 'page', 'seconds'))
    if not valid_id(view) or not valid_id(session) or not isinstance(page, str) or page not in PAGES:
        raise ValueError('page')
    if type(seconds) is not int or not 0 <= seconds <= 3600:
        raise ValueError('seconds')
    connection.execute('''INSERT INTO page_view VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE
        SET seconds = max(page_view.seconds, excluded.seconds)
        WHERE page_view.session = excluded.session AND page_view.path = excluded.path
        AND page_view.started >= ?''',
        (view, session, page, now.isoformat(), seconds, (now - timedelta(hours=4)).isoformat()))


@contextmanager
def invite_connection():
    with closing(connect()) as connection, connection:
        yield connection


def prune(connection, now):
    intel_invites.prune_activity(connection, int(now.timestamp()))
    if site_sso:
        connection.execute('DELETE FROM intel_sso_tickets WHERE expires <= ?', (int(now.timestamp()),))
    connection.execute('DELETE FROM intel_session WHERE expires <= ?', (int(now.timestamp()),))
    connection.execute('DELETE FROM page_view WHERE started < ?', ((now - timedelta(days=30)).isoformat(),))
    connection.execute('DELETE FROM inquiry WHERE created < ?', ((now - timedelta(days=180)).isoformat(),))


def response(start, status, payload, extra=()):
    body = json.dumps(payload, ensure_ascii=False).encode()
    start(status, [('Content-Type', 'application/json; charset=utf-8'), ('Cache-Control', 'no-store'),
                   ('Content-Length', str(len(body))), *extra])
    return [body]


def application(environ, start_response):
    path = environ.get('PATH_INFO', '')
    intel_host = environ.get('HTTP_HOST') == 'intel.ryder-sun-ai.com'
    origin = 'https://intel.ryder-sun-ai.com' if intel_host else ORIGIN
    if not intel_host and site_sso and path in site_sso.PATHS:
        return site_sso.application(environ, start_response, invite_connection, response, ORIGIN)
    if intel_host and path in ('/api/site/contact', '/api/intel/owner', '/api/intel/invites', '/api/intel/expiry', '/api/intel/revoke'):
        return response(start_response, '404 Not Found', {'error': 'not_found'})
    if path in ('/_intel_auth', '/api/intel/redeem', '/api/intel/owner', '/api/intel/invites', '/api/intel/revoke',
                '/api/intel/expiry', '/api/intel/activity', '/api/intel/status', '/api/intel/library'):
        return intel_invites.application(environ, start_response, invite_connection, response, origin)
    if path not in ('/api/site/contact', '/api/site/metrics', '/api/intel/request-access'):
        return response(start_response, '404 Not Found', {'error': 'not_found'})
    if environ.get('REQUEST_METHOD') != 'POST':
        return response(start_response, '405 Method Not Allowed', {'error': 'method'}, [('Allow', 'POST')])
    if environ.get('HTTP_ORIGIN') != origin or environ.get('HTTP_SEC_FETCH_SITE') not in (None, '', 'same-origin'):
        return response(start_response, '403 Forbidden', {'error': 'origin'})
    if environ.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'application/json':
        return response(start_response, '415 Unsupported Media Type', {'error': 'content_type'})
    length = environ.get('CONTENT_LENGTH', '')
    limit = 4096 if path == '/api/intel/request-access' else BODY_LIMIT
    if not length.isascii() or not length.isdecimal() or len(length) > 5 or not 0 < int(length) <= limit:
        return response(start_response, '413 Content Too Large', {'error': 'size'})
    try:
        payload = json.loads(environ['wsgi.input'].read(int(length)))
        if not isinstance(payload, dict):
            raise ValueError('payload')
        now = datetime.now(TZ)
        with closing(connect()) as connection, connection:
            if path == '/api/site/contact':
                save_contact(connection, payload, now)
            elif path == '/api/intel/request-access':
                save_intel_request(connection, payload, now)
            else:
                save_metric(connection, payload, now)
    except (ValueError, RecursionError):
        return response(start_response, '422 Unprocessable Content', {'error': 'invalid'})
    except sqlite3.OperationalError:
        return response(start_response, '503 Service Unavailable', {'error': 'unavailable'})
    return response(start_response, '202 Accepted', {'received': True})


def main():
    parser = argparse.ArgumentParser(description='Ryder website data, read over SSH')
    parser.add_argument('command', choices=['init', 'prune', 'report', 'inquiries', 'seed-intel', 'set-intel-owner-password'])
    parser.add_argument('--days', type=int, choices=range(1, 181), metavar='1-180', default=7)
    args = parser.parse_args()
    if args.command == 'init':
        init_db()
        return
    if args.command == 'seed-intel':
        intel_invites.seed(invite_connection, sys.stdin)
        return
    if args.command == 'set-intel-owner-password':
        password = getpass.getpass() if sys.stdin.isatty() else sys.stdin.readline().removesuffix('\n')
        intel_invites.set_owner_password(invite_connection, password)
        return
    now = datetime.now(TZ)
    cutoff = (now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=args.days - 1)).isoformat()
    with closing(connect()) as connection, connection:
        if args.command == 'prune':
            prune(connection, now)
            return
        if args.command == 'inquiries':
            data = [dict(row) for row in connection.execute('SELECT * FROM inquiry WHERE created >= ? ORDER BY created DESC LIMIT 200', (cutoff,))]
        else:
            traffic_cutoff = max(cutoff, (now - timedelta(days=30)).isoformat())
            totals = dict(connection.execute('SELECT count(*) AS page_views, count(DISTINCT session) AS tab_sessions FROM page_view WHERE started >= ?', (traffic_cutoff,)).fetchone())
            pages = [dict(row) for row in connection.execute('''SELECT path, count(*) AS views,
                count(CASE WHEN seconds > 0 THEN 1 END) AS timed_views,
                round(avg(CASE WHEN seconds > 0 THEN seconds END), 1) AS avg_visible_seconds
                FROM page_view WHERE started >= ? GROUP BY path ORDER BY views DESC, path''', (traffic_cutoff,))]
            by_purpose = {row['purpose']: row['total'] for row in connection.execute('SELECT purpose,count(*) AS total FROM inquiry WHERE created >= ? GROUP BY purpose', (cutoff,))}
            data = {**totals, 'traffic_since': traffic_cutoff, 'inquiries': sum(by_purpose.values()),
                    'by_purpose': by_purpose, 'pages': pages}
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
