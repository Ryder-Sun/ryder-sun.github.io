"""Fast, read-only authorization worker for Nginx subrequests."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from time import time

from intel_invites import COOKIE, OWNER_COOKIE, active_session, cookie_token

DB = Path(os.environ.get('RYDER_SITE_DB', '/var/lib/ryder-site/site.sqlite3'))


def application(environ, start):
    status = '401 Unauthorized'
    if environ.get('PATH_INFO') != '/_intel_auth':
        status = '404 Not Found'
    elif any(cookie_token(environ, name) for name in (COOKIE, OWNER_COOKIE)):
        try:
            with closing(sqlite3.connect(f'{DB.as_uri()}?mode=ro', uri=True, timeout=.35)) as db:
                now = int(time())
                if any(active_session(db, environ, name, now) for name in (COOKIE, OWNER_COOKIE)):
                    status = '204 No Content'
        except sqlite3.Error:
            status = '503 Service Unavailable'
    start(status, [('Cache-Control', 'no-store')])
    return [b'']
