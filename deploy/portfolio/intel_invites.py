import hashlib
import json
import re
import secrets
import sqlite3
from datetime import datetime
from http.cookies import CookieError, SimpleCookie
from time import time

SCHEMA = '''
CREATE TABLE IF NOT EXISTS intel_invite (
  id TEXT PRIMARY KEY, label TEXT NOT NULL, digest TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL, created INTEGER NOT NULL, expires INTEGER,
  used INTEGER, revoked INTEGER
);
CREATE TABLE IF NOT EXISTS intel_session (
  digest TEXT PRIMARY KEY, invite_id TEXT NOT NULL REFERENCES intel_invite(id),
  expires INTEGER NOT NULL
);
'''
CODE = re.compile(r'[a-f0-9]{48}')
COOKIE = '__Host-ryder-intel'
OWNER_COOKIE = '__Host-ryder-intel-owner'
MAX_DAYS = 365


def digest(secret):
    return hashlib.sha256(secret.encode('ascii')).hexdigest()


def create(connection, label, kind, expires, now, code):
    invite_id = secrets.token_hex(12)
    connection.execute(
        'INSERT INTO intel_invite (id,label,digest,kind,created,expires) VALUES (?,?,?,?,?,?)',
        (invite_id, label, digest(code), kind, now, expires),
    )
    return invite_id


def cookie_token(environ, name):
    try:
        item = SimpleCookie(environ.get('HTTP_COOKIE', '')).get(name)
    except CookieError:
        return None
    return item.value if item and CODE.fullmatch(item.value) else None


def active_session(connection, environ, name, now):
    token = cookie_token(environ, name)
    if not token:
        return None
    return connection.execute('''SELECT i.kind FROM intel_session s JOIN intel_invite i ON i.id=s.invite_id
        WHERE s.digest=? AND s.expires>? AND i.revoked IS NULL AND (i.expires IS NULL OR i.expires>?)''',
        (digest(token), now, now)).fetchone()


def redeem(connection, body, owner, now):
    code = body.get('code')
    if not isinstance(code, str) or not CODE.fullmatch(code):
        return None
    row = connection.execute('''SELECT * FROM intel_invite WHERE digest=? AND revoked IS NULL
        AND (expires IS NULL OR expires>?)''', (digest(code), now)).fetchone()
    if not row or (row['kind'] == 'owner') != owner or (row['kind'] == 'single' and row['used'] is not None):
        return None
    if row['used'] is None:
        connection.execute('UPDATE intel_invite SET used=? WHERE id=?', (now, row['id']))
    duration = 12 * 3600 if owner else (row['expires'] - now if row['expires'] else 30 * 86400)
    token = secrets.token_hex(24)
    connection.execute('INSERT INTO intel_session VALUES (?,?,?)', (digest(token), row['id'], now + duration))
    name = OWNER_COOKIE if owner else COOKIE
    return f'{name}={token}; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age={duration}'


def parse_body(environ):
    if environ.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'application/json':
        raise ValueError('type')
    length = environ.get('CONTENT_LENGTH', '')
    if not length.isascii() or not length.isdecimal() or len(length) > 4 or not 0 < int(length) <= 2048:
        raise ValueError('length')
    body = json.loads(environ['wsgi.input'].read(int(length)))
    if not isinstance(body, dict):
        raise ValueError('body')
    return body


def expires_at(body, now):
    value = body.get('expires')
    if not isinstance(value, str) or len(value) > 35:
        raise ValueError('expires')
    date = datetime.fromisoformat(value)
    if date.tzinfo is None:
        raise ValueError('expires')
    timestamp = int(date.timestamp())
    if not now < timestamp <= now + MAX_DAYS * 86400:
        raise ValueError('expires')
    return timestamp


def list_invites(connection, now):
    return [dict(row) for row in connection.execute('''SELECT id,label,kind,created,expires,used,revoked
        FROM intel_invite WHERE kind!='owner' AND (expires IS NULL OR expires>? OR created>?)
        ORDER BY CASE WHEN kind='permanent' THEN 0 ELSE 1 END, created DESC, id''', (now, now - 30 * 86400))]


def application(environ, start, connect, response, origin):
    path = environ.get('PATH_INFO')
    method = environ.get('REQUEST_METHOD')
    now = int(time())

    def send(status, payload, headers=()):
        return response(start, status, payload, headers)

    try:
        with connect() as connection:
            if path == '/_intel_auth':
                valid = (active_session(connection, environ, COOKIE, now)
                         or active_session(connection, environ, OWNER_COOKIE, now))
                return send('200 OK', {}) if valid else send('401 Unauthorized', {})
            if path == '/api/intel/invites' and method == 'GET':
                if not active_session(connection, environ, OWNER_COOKIE, now):
                    return send('401 Unauthorized', {'error': 'owner_required'})
                return send('200 OK', {'invites': list_invites(connection, now)})
            if method != 'POST':
                return send('405 Method Not Allowed', {'error': 'method'})
            if environ.get('HTTP_ORIGIN') != origin or environ.get('HTTP_SEC_FETCH_SITE') not in (None, '', 'same-origin'):
                return send('403 Forbidden', {'error': 'origin'})
            body = parse_body(environ)
            connection.execute('BEGIN IMMEDIATE')
            if path in ('/api/intel/redeem', '/api/intel/owner'):
                owner = path.endswith('/owner')
                cookie = redeem(connection, body, owner, now)
                if not cookie:
                    return send('401 Unauthorized', {'error': 'invalid_code'})
                connection.commit()
                return send('200 OK', {}, [('Set-Cookie', cookie)])
            if not active_session(connection, environ, OWNER_COOKIE, now):
                return send('401 Unauthorized', {'error': 'owner_required'})
            if path == '/api/intel/invites':
                label = body.get('label')
                if not isinstance(label, str) or len(label) > 80 or not label.strip() or not label.strip().isprintable():
                    raise ValueError('label')
                expires = expires_at(body, now)
                code = secrets.token_hex(24)
                invite_id = create(connection, label.strip(), 'single', expires, now, code)
                connection.commit()
                return send('201 Created', {'id': invite_id, 'code': code})
            if path == '/api/intel/revoke':
                invite_id = body.get('id')
                if not isinstance(invite_id, str) or not re.fullmatch(r'[a-f0-9]{24}', invite_id):
                    raise ValueError('id')
                connection.execute('''UPDATE intel_invite SET revoked=?
                    WHERE id=? AND kind!='owner' AND revoked IS NULL''', (now, invite_id))
                connection.execute('DELETE FROM intel_session WHERE invite_id IN (SELECT id FROM intel_invite WHERE revoked IS NOT NULL)')
                connection.commit()
                return send('200 OK', {})
    except (ValueError, OverflowError, RecursionError):
        return send('422 Unprocessable Content', {'error': 'invalid'})
    except sqlite3.OperationalError:
        return send('503 Service Unavailable', {'error': 'unavailable'})
    return send('404 Not Found', {'error': 'not_found'})


def seed(connect, read):
    entries = json.load(read)
    if set(entries) != {'owner', 'permanent-1', 'permanent-2'} or any(
        not isinstance(code, str) or not CODE.fullmatch(code) for code in entries.values()
    ) or len(set(entries.values())) != 3:
        raise ValueError('invalid bootstrap records')
    with connect() as connection:
        connection.execute('BEGIN IMMEDIATE')
        for name, code in entries.items():
            if connection.execute('SELECT 1 FROM intel_invite WHERE label=? AND kind!=?', (name, 'single')).fetchone():
                raise ValueError('bootstrap already initialized')
            create(connection, name, 'owner' if name == 'owner' else 'permanent', None, int(time()), code)
