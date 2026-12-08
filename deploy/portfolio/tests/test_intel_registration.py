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

PROFILE = {'name': 'Example Visitor', 'contact': 'example@invalid.example',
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

    def request(self, route, payload=None, cookies='', *, auth=False):
        body = json.dumps(payload).encode() if payload is not None else b''
        result = []
        environ = {'PATH_INFO': '/_intel_auth' if auth else '/api/intel/' + route,
                   'REQUEST_METHOD': 'POST' if payload is not None else 'GET',
                   'HTTP_ORIGIN': site_service.ORIGIN, 'HTTP_COOKIE': cookies, 'CONTENT_TYPE': 'application/json',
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
