import hashlib
import json
import logging
import re
import secrets
import sqlite3
from datetime import datetime
from functools import lru_cache
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from smtplib import SMTPException
from time import time
from urllib.parse import parse_qs

import intel_mail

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
CREATE INDEX IF NOT EXISTS intel_session_invite ON intel_session(invite_id);
CREATE TABLE IF NOT EXISTS intel_registration (
  invite_id TEXT PRIMARY KEY REFERENCES intel_invite(id),
  device_digest TEXT NOT NULL, name TEXT NOT NULL, contact TEXT NOT NULL,
  affiliation TEXT NOT NULL, company TEXT NOT NULL, registered INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS intel_email_account (
  invite_id TEXT PRIMARY KEY REFERENCES intel_invite(id), email TEXT NOT NULL,
  last_login INTEGER
);
CREATE INDEX IF NOT EXISTS intel_email_address ON intel_email_account(email);
CREATE TABLE IF NOT EXISTS intel_email_challenge (
  invite_id TEXT PRIMARY KEY REFERENCES intel_email_account(invite_id),
  challenge TEXT NOT NULL UNIQUE, verifier TEXT NOT NULL, expires INTEGER NOT NULL,
  attempts INTEGER NOT NULL, sent INTEGER NOT NULL, window_start INTEGER NOT NULL, sends INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS intel_activity (
  invite_id TEXT NOT NULL REFERENCES intel_invite(id), visit TEXT NOT NULL,
  section TEXT NOT NULL, started INTEGER NOT NULL, seconds INTEGER NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (invite_id, visit)
);
CREATE INDEX IF NOT EXISTS intel_activity_started ON intel_activity(started);
CREATE TABLE IF NOT EXISTS intel_consent (
  invite_id TEXT PRIMARY KEY REFERENCES intel_invite(id),
  version TEXT NOT NULL, accepted INTEGER NOT NULL, hk_processing INTEGER NOT NULL, analytics INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS intel_library (
  invite_id TEXT NOT NULL REFERENCES intel_invite(id),
  kind TEXT NOT NULL, item_id TEXT NOT NULL, created INTEGER NOT NULL,
  PRIMARY KEY (invite_id, kind, item_id)
);
'''
CODE = re.compile(r'[a-f0-9]{48}')
SHORT_ALPHABET = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
SHORT_CODE = re.compile(fr'[{SHORT_ALPHABET}]{{2}}-?[{SHORT_ALPHABET}]{{2}}')
COOKIE = '__Host-ryder-intel'
OWNER_COOKIE = '__Host-ryder-intel-owner'
DEVICE_COOKIE = '__Host-ryder-intel-device'
SECTIONS = {'home', 'ai-dynamics', 'industry', 'policy-intel', 'papers', 'university-eco', 'tech-frontier', 'following', 'favorites'}
NOTICE = 'trial-20261219-v1'
CATALOG = Path('/srv/intelligence-external/data/current/.library')
LIBRARY_KINDS = ('bookmark', 'source', 'topic', 'event')
LIBRARY_LIMIT = 300
RETENTION = 90 * 86400
MAX_DAYS = 365


def digest(secret):
    return hashlib.sha256(secret.encode('ascii')).hexdigest()


def password_digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1,
                          maxmem=64 * 1024 * 1024, dklen=32).hex()


def owner_invite(connection, body):
    row = connection.execute("SELECT * FROM intel_invite WHERE kind='owner' AND revoked IS NULL").fetchone()
    if not row:
        return None
    stored = row['digest']
    if stored.startswith('scrypt$'):
        password = body.get('password')
        if not isinstance(password, str) or not 1 <= len(password) <= 128:
            return None
        _, salt, expected = stored.split('$')
        return row if secrets.compare_digest(password_digest(password, bytes.fromhex(salt)), expected) else None
    # An existing installation uses its bootstrap code until the first password is set.
    code = body.get('password', body.get('code'))
    return row if isinstance(code, str) and CODE.fullmatch(code) and secrets.compare_digest(digest(code), stored) else None


def set_owner_password(connect, password):
    if not 12 <= len(password) <= 128 or not password.isprintable() or not password.strip():
        raise ValueError('Use a password of 12 to 128 printable characters.')
    salt = secrets.token_bytes(16)
    stored = f'scrypt${salt.hex()}${password_digest(password, salt)}'
    with connect() as connection:
        connection.execute('BEGIN IMMEDIATE')
        result = connection.execute("UPDATE intel_invite SET digest=? WHERE kind='owner' AND revoked IS NULL", (stored,))
        if result.rowcount != 1:
            raise ValueError('Expected one active admin record.')
        connection.execute("DELETE FROM intel_session WHERE invite_id IN (SELECT id FROM intel_invite WHERE kind='owner')")
        connection.commit()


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


def active_session(connection, environ, name, now, *, legacy=False):
    token = cookie_token(environ, name)
    if not token:
        return None
    device = cookie_token(environ, DEVICE_COOKIE)
    return connection.execute('''SELECT i.kind, i.id FROM intel_session s JOIN intel_invite i ON i.id=s.invite_id
        LEFT JOIN intel_registration r ON r.invite_id=i.id
        LEFT JOIN intel_email_account a ON a.invite_id=i.id
        WHERE s.digest=? AND s.expires>? AND i.revoked IS NULL AND (i.expires IS NULL OR i.expires>?)
          AND ((? AND i.kind='owner') OR (NOT ? AND i.kind!='owner' AND
               (a.last_login IS NOT NULL OR r.device_digest=? OR (? AND r.invite_id IS NULL))))''',
        (digest(token), now, now, name == OWNER_COOKIE, name == OWNER_COOKIE,
         digest(device) if device else '', legacy)).fetchone()


def profile_field(body, name, maximum, minimum=1):
    value = body.get(name)
    if not isinstance(value, str):
        raise ValueError(name)
    value = value.strip()
    if not minimum <= len(value) <= maximum or (value and not value.isprintable()):
        raise ValueError(name)
    return value


def access_cookie(name, token, duration):
    return f'{name}={token}; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age={duration}'


def short_code(credential_digest):
    value = int(credential_digest[:5], 16)
    letters = ''.join(SHORT_ALPHABET[(value >> shift) & 31] for shift in (15, 10, 5, 0))
    return letters[:2] + '-' + letters[2:]


def guest_credential(connection, body, device):
    code = body.get('code')
    if not isinstance(code, str):
        return None, 'invalid_code'
    if CODE.fullmatch(code):
        return digest(code), None
    code = code.upper()
    if not SHORT_CODE.fullmatch(code):
        return None, 'invalid_code'
    code = code[:2] + '-' + code[-2:]
    proof = body.get('proof')
    if isinstance(proof, str) and CODE.fullmatch(proof):
        credential_digest = digest(proof)
        if secrets.compare_digest(short_code(credential_digest), code):
            return credential_digest, None
        return None, 'invalid_code'
    if device:
        rows = connection.execute('''SELECT i.digest FROM intel_registration r JOIN intel_invite i ON i.id=r.invite_id
            WHERE r.device_digest=? AND i.revoked IS NULL''', (digest(device),))
        matches = [row['digest'] for row in rows if short_code(row['digest']) == code]
        if len(matches) == 1:
            return matches[0], None
    return None, 'invite_link_required'


def trial_ended(connection, environ, now):
    device = cookie_token(environ, DEVICE_COOKIE)
    if not device:
        return False
    session = cookie_token(environ, COOKIE)
    row = connection.execute('''SELECT i.revoked, i.expires
        FROM intel_registration r JOIN intel_invite i ON i.id=r.invite_id
        LEFT JOIN intel_session s ON s.invite_id=i.id AND s.digest=?
        WHERE r.device_digest=? ORDER BY s.digest IS NOT NULL DESC, r.registered DESC, i.created DESC, i.id
        LIMIT 1''', (digest(session) if session else '', digest(device))).fetchone()
    return bool(row and (row['revoked'] is not None or (row['expires'] is not None and row['expires'] <= now)))


def redeem(connection, body, owner, now, environ):
    if owner:
        # Run the expensive hash outside SQLite's write lock.
        verified = owner_invite(connection, body)
        if not verified:
            return 'invalid_code', []
        credential_digest = verified['digest']
    else:
        device = cookie_token(environ, DEVICE_COOKIE)
        credential_digest, error = guest_credential(connection, body, device)
        if error:
            return error, []
    connection.execute('BEGIN IMMEDIATE')
    row = connection.execute('SELECT * FROM intel_invite WHERE digest=? AND revoked IS NULL', (credential_digest,)).fetchone()
    if not row or (row['kind'] == 'owner') != owner:
        return 'invalid_code', []
    if row['expires'] is not None and row['expires'] <= now:
        return ('invalid_code' if owner else 'trial_ended'), []
    cookies = []
    if not owner and connection.execute('SELECT 1 FROM intel_email_account WHERE invite_id=?', (row['id'],)).fetchone():
        return 'email_required', []
    if not owner:
        registration = connection.execute('SELECT device_digest FROM intel_registration WHERE invite_id=?',
                                          (row['id'],)).fetchone()
        if registration:
            if not device or digest(device) != registration['device_digest']:
                return 'device_mismatch', []
        else:
            if row['kind'] == 'single' and row['used'] is not None:
                previous = active_session(connection, environ, COOKIE, now, legacy=True)
                if not previous or previous['id'] != row['id']:
                    return 'device_mismatch', []
            if body.get('consent') is not True or body.get('hkProcessing') is not True or body.get('notice') != NOTICE:
                return 'registration_required', []
            name = profile_field(body, 'name', 80)
            contact = profile_field(body, 'contact', 160, 3)
            affiliation = profile_field(body, 'affiliation', 10)
            if affiliation not in ('personal', 'company'):
                raise ValueError('affiliation')
            company = profile_field(body, 'company', 120) if affiliation == 'company' else ''
            device = device or secrets.token_hex(24)
            connection.execute('INSERT INTO intel_registration VALUES (?,?,?,?,?,?,?)',
                               (row['id'], digest(device), name, contact, affiliation, company, now))
            connection.execute('INSERT INTO intel_consent VALUES (?,?,?,?,?)',
                               (row['id'], NOTICE, now, 1, int(body.get('analytics') is True)))
        cookies.append(('Set-Cookie', access_cookie(DEVICE_COOKIE, device, MAX_DAYS * 86400)))
    if row['used'] is None:
        connection.execute('UPDATE intel_invite SET used=? WHERE id=?', (now, row['id']))
    duration = 12 * 3600 if owner else MAX_DAYS * 86400
    token = secrets.token_hex(24)
    # A renewed session replaces the previous one for this invitation.
    if not owner:
        connection.execute('DELETE FROM intel_session WHERE invite_id=?', (row['id'],))
    connection.execute('INSERT INTO intel_session VALUES (?,?,?)', (digest(token), row['id'], now + duration))
    cookies.append(('Set-Cookie', access_cookie(OWNER_COOKIE if owner else COOKIE, token, duration)))
    return None, cookies


def email_login(connection, body, now, send):
    action = body['emailAction']
    if action not in ('send', 'verify'):
        raise ValueError('action')
    if not intel_mail.configured():
        return send('503 Service Unavailable', {'error': 'email_unavailable'})
    connection.execute('BEGIN IMMEDIATE')
    if action == 'send':
        email = intel_mail.address(body.get('email'))
        activation = 'code' in body
        credential = guest_credential(connection, body, None)[0] if activation else None
        entry = connection.execute('''SELECT a.invite_id FROM intel_email_account a
            JOIN intel_invite i ON i.id=a.invite_id WHERE a.email=? AND i.revoked IS NULL AND i.expires>?
            AND ((? AND i.digest=?) OR (NOT ? AND a.last_login IS NOT NULL))''',
            (email, now, activation, credential, activation)).fetchone()
        challenge = secrets.token_hex(24)
        if not entry:
            return send('202 Accepted', {'challenge': challenge})
        identity = entry['invite_id']
        previous = connection.execute('SELECT * FROM intel_email_challenge WHERE invite_id=?', (identity,)).fetchone()
        fresh_window = not previous or previous['window_start'] <= now - 3600
        if previous and (previous['sent'] > now - 60 or (not fresh_window and previous['sends'] >= 5)):
            return send('202 Accepted', {'challenge': challenge})
        code = f'{secrets.randbelow(1000000):06d}'
        connection.execute('''INSERT OR REPLACE INTO intel_email_challenge
            (invite_id, challenge, verifier, expires, attempts, sent, window_start, sends)
            VALUES (?,?,?,?,5,?,?,?)''',
            (identity, challenge, intel_mail.verifier(challenge, code), now + 600, now,
             now if fresh_window else previous['window_start'], 1 if fresh_window else previous['sends'] + 1))
        connection.commit()
        try:
            intel_mail.send_code(email, code)
        except (OSError, SMTPException):
            logging.warning('Institutional sign-in email delivery failed')
            connection.execute('UPDATE intel_email_challenge SET expires=0 WHERE challenge=?', (challenge,))
            connection.commit()
        return send('202 Accepted', {'challenge': challenge})

    challenge, otp = body.get('challenge'), body.get('otp')
    if not isinstance(challenge, str) or not CODE.fullmatch(challenge) or not isinstance(otp, str) or not re.fullmatch(r'[0-9]{6}', otp):
        raise ValueError('verification')
    entry = connection.execute('''SELECT c.*, a.email, a.last_login, i.expires AS invite_expiry
        FROM intel_email_challenge c JOIN intel_email_account a ON a.invite_id=c.invite_id
        JOIN intel_invite i ON i.id=c.invite_id WHERE c.challenge=? AND c.expires>?
        AND c.attempts>0 AND i.revoked IS NULL AND i.expires>?''', (challenge, now, now)).fetchone()
    if not entry or not secrets.compare_digest(entry['verifier'], intel_mail.verifier(challenge, otp)):
        if entry:
            connection.execute('UPDATE intel_email_challenge SET attempts=attempts-1 WHERE challenge=?', (challenge,))
            connection.commit()
        return send('401 Unauthorized', {'error': 'invalid_otp'})

    identity = entry['invite_id']
    if entry['last_login'] is None:
        if body.get('consent') is not True or body.get('hkProcessing') is not True or body.get('notice') != NOTICE:
            return send('409 Conflict', {'error': 'registration_required', 'expires': entry['invite_expiry'], 'notice': NOTICE})
        name = profile_field(body, 'name', 80)
        company = profile_field(body, 'company', 120)
        connection.execute('INSERT INTO intel_registration VALUES (?,?,?,?,?,?,?)',
                           (identity, '', name, entry['email'], 'company', company, now))
        connection.execute('INSERT INTO intel_consent VALUES (?,?,?,?,?)',
                           (identity, NOTICE, now, 1, int(body.get('analytics') is True)))
        connection.execute('UPDATE intel_invite SET used=? WHERE id=?', (now, identity))
    connection.execute('UPDATE intel_email_challenge SET expires=0 WHERE challenge=?', (challenge,))
    connection.execute('UPDATE intel_email_account SET last_login=? WHERE invite_id=?', (now, identity))
    # Keep a bounded number of independent sessions for a visitor's devices.
    connection.execute('''DELETE FROM intel_session WHERE invite_id=? AND digest NOT IN (
        SELECT digest FROM intel_session WHERE invite_id=? ORDER BY rowid DESC LIMIT 4)''', (identity, identity))
    token = secrets.token_hex(24)
    duration = min(30 * 86400, entry['invite_expiry'] - now)
    connection.execute('INSERT INTO intel_session VALUES (?,?,?)', (digest(token), identity, now + duration))
    connection.commit()
    return send('200 OK', {}, [('Set-Cookie', access_cookie(COOKIE, token, duration))])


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
    invites = {row['id']: dict(row, activity=[]) for row in connection.execute('''SELECT i.id,i.label,i.kind,i.created,
        i.expires,i.used,i.revoked,r.name,r.contact,r.affiliation,r.company,a.email,a.last_login AS lastLogin FROM intel_invite i
        LEFT JOIN intel_registration r ON r.invite_id=i.id LEFT JOIN intel_email_account a ON a.invite_id=i.id
        WHERE i.kind!='owner'
          AND (i.expires IS NULL OR i.expires>? OR i.created>?)
        ORDER BY CASE WHEN i.kind='permanent' THEN 0 ELSE 1 END, i.created DESC, i.id''', (now, now - 30 * 86400))}
    for row in connection.execute('''SELECT invite_id,section,detail,COUNT(*) AS visits,
        SUM(seconds) AS seconds,MAX(started) AS last FROM intel_activity WHERE started>=?
        GROUP BY invite_id,section,detail ORDER BY last DESC''', (now - RETENTION,)):
        if row['invite_id'] in invites:
            invites[row['invite_id']]['activity'].append({key: row[key] for key in ('section', 'detail', 'visits', 'seconds', 'last')})
    return list(invites.values())


def record_activity(connection, invite_id, body, now):
    visit, section, seconds = (body.get(key) for key in ('visit', 'section', 'seconds'))
    detail = body.get('detail', '')
    if (not isinstance(visit, str) or not re.fullmatch(r'[a-f0-9]{32}', visit)
            or not isinstance(section, str) or section not in SECTIONS
            or type(seconds) is not int or not 0 <= seconds <= 3600
            or not isinstance(detail, str) or len(detail) > 180 or (detail and (not detail.isprintable() or seconds != 0))):
        raise ValueError('activity')
    connection.execute('''INSERT INTO intel_activity (invite_id,visit,section,started,seconds,detail) VALUES (?,?,?,?,?,?)
        ON CONFLICT(invite_id,visit) DO UPDATE SET seconds=max(intel_activity.seconds,excluded.seconds)
        WHERE intel_activity.section=excluded.section AND intel_activity.detail=excluded.detail AND intel_activity.started>=?''',
        (invite_id, visit, section, now, seconds, detail, now - 7200))


def prune_activity(connection, now):
    cutoff = now - RETENTION
    connection.execute('DELETE FROM intel_activity WHERE started < ?', (cutoff,))
    connection.execute('DELETE FROM intel_email_challenge WHERE sent < ?', (now - 86400,))
    connection.execute('''DELETE FROM intel_email_account WHERE invite_id IN (
        SELECT id FROM intel_invite WHERE expires<? OR revoked<?)''', (cutoff, cutoff))
    for table in ('intel_registration', 'intel_consent', 'intel_library'):
        connection.execute(f'''DELETE FROM {table} WHERE invite_id IN (
            SELECT id FROM intel_invite WHERE expires<? OR revoked<?)''', (cutoff, cutoff))
    connection.execute("""UPDATE intel_invite SET label='已到期邀请'
        WHERE kind='single' AND (expires<? OR revoked<?) AND label!='已到期邀请'""", (cutoff, cutoff))


def analytics_allowed(connection, visitor):
    if not visitor:
        return False
    row = connection.execute('SELECT analytics FROM intel_consent WHERE invite_id=?', (visitor['id'],)).fetchone()
    # Legacy registration already required opting in to activity reporting.
    return row is None or bool(row['analytics'])


@lru_cache(maxsize=1)
def read_catalog(path):
    # A symlink changes on every atomic publication. Never reuse an older edition on failure.
    with path.open('rb') as stream:
        raw = stream.read(32 * 1024 * 1024 + 1)
    if len(raw) > 32 * 1024 * 1024:
        raise OSError('oversize catalog')
    value = json.loads(raw)
    if not isinstance(value, dict) or not all(isinstance(value.get(key), dict) for key in LIBRARY_KINDS):
        raise OSError('invalid catalog')
    return value


def library(connection, environ, visitor, body, now, send):
    person = visitor['id']
    if body is not None:
        if set(body) != {'kind', 'id', 'active'} or type(body['active']) is not bool or body['kind'] not in LIBRARY_KINDS:
            raise ValueError('library')
        kind, identity = body['kind'], profile_field(body, 'id', 230)
        if body['active']:
            if identity not in read_catalog(CATALOG.resolve(strict=True))[kind]:
                return send('404 Not Found', {'error': 'outside_window'})
            count = connection.execute('SELECT COUNT(*) FROM intel_library WHERE invite_id=?', (person,)).fetchone()[0]
            if count >= LIBRARY_LIMIT and not connection.execute(
                    'SELECT 1 FROM intel_library WHERE invite_id=? AND kind=? AND item_id=?', (person, kind, identity)).fetchone():
                return send('409 Conflict', {'error': 'library_full'})
            connection.execute('INSERT OR IGNORE INTO intel_library VALUES (?,?,?,?)', (person, kind, identity, now))
        else:
            connection.execute('DELETE FROM intel_library WHERE invite_id=? AND kind=? AND item_id=?', (person, kind, identity))
        connection.commit()
        return send('200 OK', {'active': body['active']})

    query = parse_qs(environ.get('QUERY_STRING', ''), max_num_fields=4)
    view = query.get('view', ['state'])[0]
    if view not in ('state', 'saved', 'feed') or query.keys() - {'view', 'offset', 'source'}:
        raise ValueError('library')
    rows = connection.execute('''SELECT kind,item_id AS id,created FROM intel_library
        WHERE invite_id=? ORDER BY created DESC, rowid DESC LIMIT ?''', (person, LIBRARY_LIMIT)).fetchall()
    if view == 'state' or not rows:
        return send('200 OK', {'items': [dict(row) for row in rows]})
    catalog = read_catalog(CATALOG.resolve(strict=True))
    if view == 'saved':
        items = []
        for row in rows:
            entry = catalog[row['kind']].get(row['id'])
            items.append({**(entry or {}), **row, 'available': entry is not None})
        return send('200 OK', {'items': items})
    offset = int(query.get('offset', ['0'])[0])
    source = query.get('source', [''])[0]
    if not 0 <= offset <= 100000:
        raise ValueError('offset')
    sources = {row['id'] for row in rows if row['kind'] == 'source' and (not source or row['id'] == source)}
    feed = [{'id': key, 'kind': 'bookmark', 'available': True, **entry}
            for key, entry in catalog['bookmark'].items() if entry.get('sourceKey') in sources] if sources else []
    if not source:
        for row in rows:
            if row['kind'] in ('topic', 'event') and (entry := catalog[row['kind']].get(row['id'])):
                feed.append({**entry, **row, 'available': True})
    feed.sort(key=lambda item: (item.get('date') or '', item['id']), reverse=True)
    return send('200 OK', {'items': feed[offset:offset+32], 'total': len(feed)})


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
            if path == '/api/intel/status' and method == 'GET':
                if environ.get('QUERY_STRING') == 'analytics=1':
                    visitor = active_session(connection, environ, COOKIE, now)
                    return send('200 OK', {'allowed': analytics_allowed(connection, visitor)})
                return send('200 OK', {'ended': trial_ended(connection, environ, now)})
            if path == '/api/intel/library' and method in ('GET', 'POST'):
                if environ.get('HTTP_SEC_FETCH_SITE') not in (None, '', 'same-origin') or (
                        method == 'POST' and environ.get('HTTP_ORIGIN') != origin):
                    return send('403 Forbidden', {'error': 'origin'})
                body = parse_body(environ) if method == 'POST' else None
                if body is not None:
                    connection.execute('BEGIN IMMEDIATE')
                visitor = active_session(connection, environ, COOKIE, now) or active_session(connection, environ, OWNER_COOKIE, now)
                if not visitor:
                    return send('401 Unauthorized', {'error': 'visitor_required'})
                try:
                    return library(connection, environ, visitor, body, now, send)
                except (OSError, json.JSONDecodeError):
                    return send('503 Service Unavailable', {'error': 'catalog_unavailable'})
            if method != 'POST':
                return send('405 Method Not Allowed', {'error': 'method'})
            if environ.get('HTTP_ORIGIN') != origin or environ.get('HTTP_SEC_FETCH_SITE') not in (None, '', 'same-origin'):
                return send('403 Forbidden', {'error': 'origin'})
            body = parse_body(environ)
            if path == '/api/intel/redeem' and 'emailAction' in body:
                return email_login(connection, body, now, send)
            if path in ('/api/intel/redeem', '/api/intel/owner'):
                owner = path.endswith('/owner')
                error, cookies = redeem(connection, body, owner, now, environ)
                if error:
                    status = {'registration_required': '409 Conflict', 'device_mismatch': '403 Forbidden',
                              'invite_link_required': '403 Forbidden', 'trial_ended': '410 Gone'}
                    if error in ('registration_required', 'email_required'):
                        credential, _ = guest_credential(connection, body, cookie_token(environ, DEVICE_COOKIE))
                        valid = connection.execute('SELECT expires FROM intel_invite WHERE digest=?', (credential,)).fetchone()
                        return send('409 Conflict', {'error': error, 'expires': valid['expires'], 'notice': NOTICE})
                    return send(status.get(error, '401 Unauthorized'), {'error': error})
                connection.commit()
                return send('200 OK', {}, cookies)
            connection.execute('BEGIN IMMEDIATE')
            if path == '/api/intel/activity':
                visitor = active_session(connection, environ, COOKIE, now)
                if not visitor:
                    return send('401 Unauthorized', {'error': 'visitor_required'})
                if not analytics_allowed(connection, visitor):
                    return send('403 Forbidden', {'error': 'analytics_disabled'})
                record_activity(connection, visitor['id'], body, now)
                connection.commit()
                return send('202 Accepted', {})
            if not active_session(connection, environ, OWNER_COOKIE, now):
                return send('401 Unauthorized', {'error': 'owner_required'})
            if path == '/api/intel/invites':
                label = body.get('label')
                if not isinstance(label, str) or len(label) > 80 or not label.strip() or not label.strip().isprintable():
                    raise ValueError('label')
                expires = expires_at(body, now)
                code = secrets.token_hex(24)
                email = intel_mail.address(body['email']) if 'email' in body else None
                if email:
                    if not intel_mail.configured():
                        return send('503 Service Unavailable', {'error': 'email_unavailable'})
                    if connection.execute('''SELECT 1 FROM intel_email_account a JOIN intel_invite i ON i.id=a.invite_id
                        WHERE a.email=? AND i.revoked IS NULL AND i.expires>?''', (email, now)).fetchone():
                        return send('409 Conflict', {'error': 'email_exists'})
                invite_id = create(connection, label.strip(), 'single', expires, now, code)
                if email:
                    connection.execute('INSERT INTO intel_email_account (invite_id,email) VALUES (?,?)', (invite_id, email))
                connection.commit()
                return send('201 Created', {'id': invite_id, 'code': code, 'shortCode': short_code(digest(code))})
            if path == '/api/intel/expiry':
                invite_id = body.get('id')
                if not isinstance(invite_id, str) or not re.fullmatch(r'[a-f0-9]{24}', invite_id):
                    raise ValueError('id')
                expires = expires_at(body, now)
                result = connection.execute('''UPDATE intel_invite SET expires=?
                    WHERE id=? AND kind='single' AND revoked IS NULL AND expires>?''', (expires, invite_id, now))
                if result.rowcount != 1:
                    return send('409 Conflict', {'error': 'invite_expired'})
                connection.commit()
                return send('200 OK', {})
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
