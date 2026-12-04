from pathlib import Path
import sys

config = Path(sys.argv[1])
value = config.read_text()
if 'include /etc/nginx/ryder-site/portfolio-routes.conf;' in value:
    raise SystemExit('portfolio routes already enabled')

headers = '    include /etc/nginx/ryder-site/intel-headers.conf;\n'
limits = '    include /etc/nginx/ryder-site/intel-limits.conf;\n'
privacy = '    add_header Cache-Control "private, no-store" always;\n'
intel = 'location = /intel/ {\n'
telemetry = '    sub_filter \'</head>\' \'<script defer src="/site-metrics.js"></script></head>\';\n'
assert value.count(intel) == 1
value = value.replace(intel, intel + headers + limits + privacy + telemetry)
intel_subpath = 'location /intel/ {\n'
assert value.count(intel_subpath) == 1
value = value.replace(intel_subpath, intel_subpath + headers + limits + privacy)

json_location = value.index('location ~ "^/data/snapshot/')
json_end = value.index('\n}', json_location)
section = value[json_location:json_end]
old_headers = '    add_header X-Content-Type-Options nosniff always;\n    expires -1;\n'
assert section.count(old_headers) == 1
section = section.replace(old_headers, headers + limits + privacy)
value = value[:json_location] + section + value[json_end:]

avatar = 'location /data/x-avatar/profile_images/ {\n'
assert value.count(avatar) == 1
value = value.replace(avatar, avatar + headers + '''    limit_req zone=ryder_avatar_ip burst=25 nodelay;
    limit_req zone=ryder_avatar_all burst=32 nodelay;
    limit_req_status 429;
    limit_conn ryder_intel_connections 8;
    limit_conn_status 429;
''')
avatar_start = value.index(avatar)
avatar_end = value.index('\n}', avatar_start)
section = value[avatar_start:avatar_end]
section = section.replace('    add_header X-Content-Type-Options nosniff always;\n', '')
value = value[:avatar_start] + section + value[avatar_end:]

api = 'location ^~ /api/ { return 404; }\n'
assert value.count(api) == 1
value = value.replace(api, 'include /etc/nginx/ryder-site/portfolio-routes.conf;\n' + api)
config.write_text(value)
