import io
import json
import os
import secrets
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import intel_auth
import intel_invites
import site_service

PROFILE = {'name': 'Example Visitor', 'contact': 'example@invalid.example', 'notice': intel_invites.NOTICE,
           'hkProcessing': True, 'analytics': True,
           'affiliation': 'company', 'company': 'Example Company', 'consent': True}


class RegistrationTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        db = Path(temporary.name) / 'test.sqlite'
        self.enterContext(patch.object(site_service, 'DB', db))
        self.enterContext(patch.object(intel_auth, 'DB', db))
        site_service.init_db()
        self.codes = {key: secrets.token_hex(24) for key in ('owner', 'permanent-1', 'permanent-2')}
        intel_invites.seed(site_service.invite_connection, io.StringIO(json.dumps(self.codes)))
        self.owner = self.cookies(self.request('owner', {'code': self.codes['owner']}))

    def request(self, route, payload=None, cookies='', *, auth=False, host='ryder-sun-ai.com', origin=None):
        body = json.dumps(payload).encode() if payload is not None else b''
        result = []
        route, _, query = route.partition('?')
        environ = {'PATH_INFO': '/_intel_auth' if auth else '/api/intel/' + route,
                   'REQUEST_METHOD': 'POST' if payload is not None else 'GET',
                   'HTTP_HOST': host, 'QUERY_STRING': query, 'HTTP_ORIGIN': origin or 'https://' + host,
                   'HTTP_COOKIE': cookies, 'CONTENT_TYPE': 'application/json',
                   'CONTENT_LENGTH': str(len(body)), 'wsgi.input': io.BytesIO(body)}
        app = intel_auth.application if auth else site_service.application
        data = b''.join(app(environ, lambda status, headers: result.extend((int(status.split()[0]), headers))))
        return result[0], result[1], json.loads(data) if data else {}

    def cookies(self, result):
        self.assertEqual(result[0], 200)
        return '; '.join(value.split(';')[0] for key, value in result[1] if key == 'Set-Cookie')

    def create(self):
        expiry = datetime.now(timezone.utc) + timedelta(days=1)
        status, _, data = self.request('invites', {'label': 'Guest', 'expires': expiry.isoformat()}, self.owner)
        self.assertEqual(status, 201)
        return data

    def email_invite(self):
        mail = self.enterContext(patch.object(intel_invites.intel_mail, 'send_code'))
        self.enterContext(patch.dict(os.environ, {
            'INTEL_OTP_KEY': secrets.token_hex(32), 'INTEL_SMTP_HOST': 'mail.example.invalid',
            'INTEL_SMTP_USER': 'sender@example.invalid', 'INTEL_SMTP_PASSWORD': 'test-only',
        }))
        email = 'instructor@university.example'
        payload = {'label': 'University test', 'email': email,
                   'expires': (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()}
        status, _, invite = self.request('invites', payload, self.owner)
        self.assertEqual(status, 201)
        self.assertEqual(self.request('invites', payload, self.owner)[2]['error'], 'email_exists')
        return invite, email, mail

    def test_email_invitation_activates_and_returns_on_another_device(self):
        invite, email, mail = self.email_invite()
        credentials = {'code': invite['shortCode'], 'proof': invite['code']}
        self.assertEqual(self.request('redeem', {**credentials, **PROFILE})[2]['error'], 'email_required')
        self.assertEqual(self.request('redeem', {'emailAction': 'send', 'email': email})[0], 202)
        self.assertEqual(self.request('redeem', {**credentials, 'emailAction': 'send',
                                                'email': 'forwarded@example.invalid'})[0], 202)
        mail.assert_not_called()
        status, _, start = self.request('redeem', {**credentials, 'emailAction': 'send', 'email': email})
        self.assertEqual(status, 202)
        recipient, code = mail.call_args.args
        self.assertEqual(recipient, email)
        attempt = {'emailAction': 'verify', 'challenge': start['challenge'], 'otp': code}
        self.assertEqual(self.request('redeem', attempt)[0], 409)
        profile = {**PROFILE, 'contact': 'ignore@example.invalid'}
        desktop = self.cookies(self.request('redeem', {**attempt, **profile}))
        self.assertNotIn(intel_invites.DEVICE_COOKIE, desktop)
        self.assertEqual(self.request('redeem', {**attempt, **profile})[0], 401)
        self.assertEqual(self.request('check', cookies=desktop, auth=True)[0], 204)

        with site_service.invite_connection() as db:
            db.execute('INSERT INTO intel_library VALUES (?,?,?,?)', (invite['id'], 'bookmark', 'article:one', 1))
            db.execute('UPDATE intel_email_challenge SET sent=sent-61')
            db.commit()
        status, _, again = self.request('redeem', {'emailAction': 'send', 'email': email})
        self.assertEqual(status, 202)
        mobile = self.cookies(self.request('redeem', {
            'emailAction': 'verify', 'challenge': again['challenge'], 'otp': mail.call_args.args[1],
        }))
        self.assertNotEqual(desktop, mobile)
        self.assertEqual(self.request('check', cookies=desktop, auth=True)[0], 204)
        self.assertEqual(self.request('check', cookies=mobile, auth=True)[0], 204)
        self.assertEqual(self.request('library', cookies=mobile)[2]['items'][0]['id'], 'article:one')
        record = next(row for row in self.request('invites', cookies=self.owner)[2]['invites'] if row['id'] == invite['id'])
        self.assertEqual(record['email'], email)
        self.assertTrue(record['lastLogin'])
        self.assertEqual(record['contact'], email)
        expiry = datetime.now(timezone.utc) + timedelta(days=3)
        self.assertEqual(self.request('expiry', {'id': invite['id'], 'expires': expiry.isoformat()}, self.owner)[0], 200)
        self.assertEqual(self.request('revoke', {'id': invite['id']}, self.owner)[0], 200)
        for session in (desktop, mobile):
            self.assertEqual(self.request('check', cookies=session, auth=True)[0], 401)
            self.assertEqual(self.request('library', cookies=session)[0], 401)
        with site_service.invite_connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM intel_library WHERE invite_id=?', (invite['id'],)).fetchone()[0], 1)

    def test_email_code_attempts_expiry_and_resend_limit(self):
        invite, email, mail = self.email_invite()
        payload = {'emailAction': 'send', 'email': email, 'code': invite['code']}
        start = self.request('redeem', payload)[2]
        self.assertEqual(self.request('redeem', payload)[0], 202)
        mail.assert_called_once()
        otp = mail.call_args.args[1]
        attempt = {'emailAction': 'verify', 'challenge': start['challenge'], **PROFILE}
        wrong = '000000' if otp != '000000' else '000001'
        for _ in range(5):
            self.assertEqual(self.request('redeem', {**attempt, 'otp': wrong})[0], 401)
        self.assertEqual(self.request('redeem', {**attempt, 'otp': otp})[0], 401)
        with site_service.invite_connection() as db:
            db.execute('UPDATE intel_email_challenge SET sent=sent-61')
            db.commit()
        challenge = self.request('redeem', payload)[2]['challenge']
        code = mail.call_args.args[1]
        with site_service.invite_connection() as db:
            db.execute('UPDATE intel_email_challenge SET expires=0')
            db.commit()
        self.assertEqual(self.request('redeem', {**attempt, 'challenge': challenge, 'otp': code})[0], 401)

    def catalog(self):
        edition = site_service.DB.parent / 'edition-one'
        edition.mkdir()
        path = edition / '.library'
        path.write_text(json.dumps({
            'bookmark': {'article:one': {'title': 'One', 'sourceKey': 'web:uni', 'date': '2026-12-18'},
                         'article:two': {'title': 'Two', 'sourceKey': 'web:other', 'date': '2026-12-19'}},
            'source': {'web:uni': {'title': 'University'}}, 'topic': {'ai': {'title': 'AI'}},
            'event': {'test': {'title': 'Test'}}}))
        current = edition.parent / 'current'
        current.symlink_to(edition)
        self.enterContext(patch.object(intel_invites, 'CATALOG', current / '.library'))
        return current

    def test_consent_and_tracking_controls(self):
        invite = self.create()
        profile = {**PROFILE, 'code': invite['code'], 'analytics': False}
        for inactive in ({'consent': False}, {'hkProcessing': False}, {'notice': 'obsolete'}):
            status, _, info = self.request('redeem', {**profile, **inactive})
            self.assertEqual((status, info['notice']), (409, intel_invites.NOTICE))
            self.assertNotIn('label', info)
        visitor = self.cookies(self.request('redeem', profile))
        self.assertEqual(self.request('status?analytics=1', cookies=visitor)[2], {'allowed': False})
        event = {'visit': secrets.token_hex(16), 'section': 'following', 'seconds': 0}
        self.assertEqual(self.request('activity', event, visitor)[0], 403)
        self.assertEqual(self.request('', cookies=visitor, auth=True)[0], 204)
        with site_service.invite_connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM intel_activity').fetchone()[0], 0)
            self.assertEqual(tuple(db.execute('SELECT version,hk_processing,analytics FROM intel_consent').fetchone()),
                             (intel_invites.NOTICE, 1, 0))

    def test_origin_and_host_separation(self):
        host = 'intel.ryder-sun-ai.com'
        data = {**PROFILE, 'code': self.create()['code']}
        self.assertEqual(self.request('redeem', data, host=host, origin=site_service.ORIGIN)[0], 403)
        self.assertEqual(self.request('redeem', data, origin='https://' + host)[0], 403)
        visitor = self.cookies(self.request('redeem', data, host=host))
        self.assertEqual(self.request('invites', cookies=self.owner, host=host)[0], 404)
        self.assertEqual(self.request('library', cookies=visitor, host=host)[0], 200)
        self.assertEqual(self.request('library', {}, visitor, host=host, origin='https://untrusted.example')[0], 403)
        for section in ('following','favorites','university-eco','tech-frontier'):
            event = {'visit': secrets.token_hex(16), 'section': section, 'seconds': 5}
            self.assertEqual(self.request('activity', event, visitor, host=host)[0], 202)

    def test_library_is_scoped_to_active_invite_and_current_edition(self):
        current = self.catalog()
        first, second = self.create(), self.create()
        alice = self.cookies(self.request('redeem', {**PROFILE, 'code': first['code']}))
        bob = self.cookies(self.request('redeem', {**PROFILE, 'code': second['code']}))
        mark = {'kind': 'bookmark', 'id': 'article:one', 'active': True}
        self.assertEqual(self.request('library')[0], 401)
        self.assertEqual(self.request('library', mark)[0], 401)
        for invalid in ({'kind': 'owner'}, {'id': ''}, {'active': 1}, {'invite_id': second['id']}, {'url': 'https://example.org'}):
            self.assertEqual(self.request('library', {**mark, **invalid}, alice)[0], 422)
        self.assertEqual(self.request('library', {**mark, 'id':'article:unpublished'}, alice)[0], 404)
        self.assertEqual(self.request('library?invite_id=other', cookies=bob)[0], 422)
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual([res[0] for res in pool.map(lambda _: self.request('library', mark, alice), range(24))], [200]*24)
        self.assertEqual(len(self.request('library', cookies=alice)[2]['items']), 1)
        for kind, key in [('source','web:uni'), ('event','test'), ('topic','ai')]:
            self.assertEqual(self.request('library', {'kind': kind,'id':key,'active':True}, alice)[0], 200)
        self.assertEqual({i['id'] for i in self.request('library?view=feed', cookies=alice)[2]['items']},
                         {'article:one', 'ai', 'test'})
        self.assertEqual(self.request('library?view=feed&source=web:other', cookies=alice)[2]['items'], [])
        self.assertEqual(self.request('library?view=saved', cookies=bob)[2]['items'], [])
        self.assertEqual(self.request('library', dict(mark, active=False), bob)[0], 200)
        self.assertEqual(len(self.request('library', cookies=alice)[2]['items']), 4)
        new = current.parent / 'edition-two'
        new.mkdir()
        (new / '.library').write_text(json.dumps({k:{} for k in intel_invites.LIBRARY_KINDS}))
        current.unlink()
        current.symlink_to(new)
        items = self.request('library?view=saved', cookies=alice)[2]['items']
        self.assertTrue(all(not row['available'] and 'title' not in row for row in items))
        self.assertEqual(self.request('library', dict(mark,active=False), alice)[0], 200)
        with patch.object(intel_invites, 'time', return_value=datetime.now().timestamp()+2*86400):
            self.assertEqual(self.request('library', cookies=alice)[0], 401)
        self.request('revoke', {'id': first['id']}, self.owner)
        self.assertEqual(self.request('library', cookies=alice)[0], 401)
        self.assertEqual(self.request('library', mark, alice)[0], 401)
        with site_service.invite_connection() as db:
            intel_invites.prune_activity(db, int(datetime.now().timestamp()) + 95*86400)
            for table in ('intel_library','intel_consent','intel_registration'):
                self.assertEqual(db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0], 0)

    def test_owner_password_replaces_code_and_ends_only_owner_sessions(self):
        invite = self.create()
        guest = self.cookies(self.request('redeem', {'code': invite['code'], **PROFILE}))
        password = 'Mixed Case ' + secrets.token_hex(12)
        intel_invites.set_owner_password(site_service.invite_connection, password)
        self.assertEqual(self.request('invites', cookies=self.owner)[0], 401)
        self.assertEqual(self.request('', cookies=guest, auth=True)[0], 204)
        self.assertEqual(self.request('owner', {'code': self.codes['owner']})[0], 401)
        self.assertEqual(self.request('owner', {'password': self.codes['owner']})[0], 401)
        self.assertEqual(self.request('owner', {'password': password.lower()})[0], 401)
        self.assertEqual(self.request('redeem', {'code': password})[0], 401)
        owner = self.cookies(self.request('owner', {'password': password}))
        self.assertEqual(self.request('invites', cookies=owner)[0], 200)

    def test_once_bound_can_return_and_other_browsers_cannot(self):
        data = self.create()
        self.assertEqual(self.request('redeem', {'code': data['code']})[0], 409)
        missing_company = {**PROFILE, 'company': ''}
        self.assertEqual(self.request('redeem', {'code': data['code'], **missing_company})[0], 422)
        body = {'code': data['code'], **PROFILE}
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(lambda _: self.request('redeem', body), range(2)))
        self.assertEqual(sorted(result[0] for result in results), [200, 403])
        valid = self.cookies(next(row for row in results if row[0] == 200))
        device = next(cookie for cookie in valid.split('; ') if cookie.startswith(intel_invites.DEVICE_COOKIE + '='))
        self.assertEqual(self.request('', cookies=valid, auth=True)[0], 204)
        self.assertEqual(self.request('', cookies=valid.replace(device, ''), auth=True)[0], 401)
        renewed = self.cookies(self.request('redeem', {'code': data['code']}, device))
        self.assertEqual(self.request('', cookies=renewed, auth=True)[0], 204)
        self.assertEqual(self.request('', cookies=valid, auth=True)[0], 401)

    def test_short_code_needs_the_link_or_the_registered_browser(self):
        invite = self.create()
        short = invite['shortCode']
        self.assertRegex(short, r'^[2-9A-HJ-NP-Z]{2}-[2-9A-HJ-NP-Z]{2}$')
        denied = self.request('redeem', {'code': short, **PROFILE})
        self.assertEqual((denied[0], denied[2]['error']), (403, 'invite_link_required'))
        linked = {'code': short, 'proof': invite['code']}
        self.assertEqual(self.request('redeem', linked)[0], 409)
        self.assertEqual(self.request('redeem', {**linked, 'code': '00-00'})[0], 401)
        guest = self.cookies(self.request('redeem', {**linked, **PROFILE}))
        self.assertEqual(self.request('redeem', linked)[0], 403)
        self.assertEqual(self.request('redeem', {'code': short})[0], 403)
        device = next(cookie for cookie in guest.split('; ') if cookie.startswith(intel_invites.DEVICE_COOKIE + '='))
        returning = self.cookies(self.request('redeem', {'code': short.lower().replace('-', '')}, device))
        self.assertEqual(self.request('', cookies=returning, auth=True)[0], 204)
        self.assertEqual(self.request('revoke', {'id': invite['id']}, self.owner)[0], 200)
        self.assertEqual(self.request('redeem', {'code': short}, device)[0], 403)

    def test_expired_trial_is_visible_only_to_the_bound_browser(self):
        invite = self.create()
        guest = self.cookies(self.request('redeem', {'code': invite['code'], **PROFILE}))
        device = next(cookie for cookie in guest.split('; ') if cookie.startswith(intel_invites.DEVICE_COOKIE + '='))
        self.assertEqual(self.request('status', cookies=guest)[2], {'ended': False})
        after_expiry = (datetime.now(timezone.utc) + timedelta(days=2)).timestamp()
        with patch.object(intel_invites, 'time', return_value=after_expiry), patch.object(intel_auth, 'time', return_value=after_expiry):
            self.assertEqual(self.request('status', cookies=guest)[2], {'ended': True})
            self.assertEqual(self.request('status', cookies=device)[2], {'ended': True})
            self.assertEqual(self.request('status')[2], {'ended': False})
            self.assertEqual(self.request('redeem', {'code': invite['shortCode']}, device)[0], 410)
            self.assertEqual(self.request('', cookies=guest, auth=True)[0], 401)

    def test_activity_is_per_invite_and_owner_only_and_expiry_can_change(self):
        invite = self.create()
        guest = self.cookies(self.request('redeem', {'code': invite['code'], **PROFILE}))
        visit = {'visit': secrets.token_hex(16), 'section': 'papers', 'seconds': 0}
        self.assertEqual(self.request('activity', visit)[0], 401)
        self.assertEqual(self.request('activity', visit, guest)[0], 202)
        self.assertEqual(self.request('activity', {**visit, 'seconds': 32}, guest)[0], 202)
        detail = {'visit': secrets.token_hex(16), 'section': 'papers', 'seconds': 0, 'detail': 'Example post'}
        self.assertEqual(self.request('activity', {**detail, 'seconds': 32}, guest)[0], 422)
        self.assertEqual(self.request('activity', detail, guest)[0], 202)
        self.assertEqual(self.request('activity', detail, guest)[0], 202)
        self.assertEqual(self.request('invites', cookies=guest)[0], 401)
        item = next(row for row in self.request('invites', cookies=self.owner)[2]['invites'] if row['id'] == invite['id'])
        self.assertEqual(item['name'], PROFILE['name'])
        activity = {entry['detail']: (entry['visits'], entry['seconds']) for entry in item['activity']}
        self.assertEqual(activity, {'': (1, 32), 'Example post': (1, 0)})
        expiry = datetime.now(timezone.utc) + timedelta(seconds=30)
        self.assertEqual(self.request('expiry', {'id': invite['id'], 'expires':expiry.isoformat()}, self.owner)[0], 200)
        with patch.object(intel_auth, 'time', return_value=expiry.timestamp()+1):
            self.assertEqual(self.request('', cookies=guest, auth=True)[0], 401)
        self.assertEqual(self.request('revoke', {'id':invite['id']}, self.owner)[0], 200)
        self.assertEqual(self.request('', cookies=guest, auth=True)[0], 401)


if __name__ == '__main__':
    unittest.main()
