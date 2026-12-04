from pathlib import Path
import sys

path = Path(sys.argv[1])
routes = path.read_text()
private = '    include /etc/nginx/ryder-site/intel-private.conf;\n'
headers = '    include /etc/nginx/ryder-site/intel-headers.conf;\n'
for marker in ('location = /intel/ {\n', 'location /intel/ {\n',
               'location /data/x-avatar/profile_images/ {\n'):
    assert routes.count(marker) == 1, marker
    routes = routes.replace(marker, marker + private)
snapshot = routes.index('location ~ "^/data/snapshot/')
snapshot_body = routes.index('{\n', snapshot) + 2
routes = routes[:snapshot_body] + private + routes[snapshot_body:]
old_assets = '''location ^~ /_next/static/ {
    root /srv/intelligence-external/site;
    try_files $uri =404;
    expires 30d;
}
'''
assert routes.count(old_assets) == 1
routes = routes.replace(old_assets, 'location ^~ /_next/ {\n' + private + headers + '''
    root /srv/intelligence-external/site;
    try_files $uri =404;
    limit_req zone=ryder_intel_assets_ip burst=60 nodelay;
    limit_req_status 429;
    add_header Cache-Control "private, no-store" always;
}
''')
path.write_text(routes)
