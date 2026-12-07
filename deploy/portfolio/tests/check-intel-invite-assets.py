"""Check the CSS and JavaScript shipped with both invitation entry points.

Run against a staged build with a file URL ending in /, or against the deployed
site with its HTTPS origin. A missing asset fails the check in either case.
"""

import sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen


class EntryAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and attrs.get('rel') == 'stylesheet':
            self.references[attrs['href']] = {'text/css'}
        elif tag == 'link' and attrs.get('rel') == 'modulepreload':
            self.references[attrs['href']] = {'text/javascript', 'application/javascript'}
        elif tag == 'script' and attrs.get('type') == 'module' and 'src' in attrs:
            self.references[attrs['src']] = {'text/javascript', 'application/javascript'}


def verify(page, local):
    with urlopen(page, timeout=10) as response:
        entry = EntryAssets()
        entry.feed(response.read().decode())
    if not any('text/css' in types for types in entry.references.values()):
        raise RuntimeError(f'{page}: no stylesheet links')
    for reference, types in entry.references.items():
        asset = urljoin(page, reference) if not local else urljoin(page, reference.lstrip('/'))
        with urlopen(asset, timeout=10) as response:
            if response.headers.get_content_type() not in types or not response.read(1):
                raise RuntimeError(f'{asset}: empty or invalid asset response')
    print(f'{page}: checked {len(entry.references)} assets')


if __name__ == '__main__':
    origin = sys.argv[1].rstrip('/') + '/'
    local = urlsplit(origin).scheme == 'file'
    for path in ('intel-access.html',) if local else ('intel-access', 'intel-invites'):
        verify(urljoin(origin, path), local)
