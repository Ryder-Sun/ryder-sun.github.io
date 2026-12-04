from pathlib import Path
import sys

path = Path(sys.argv[1])
value = path.read_text()

def replace_once(old, new):
    global value
    assert value.count(old) == 1, old
    value = value.replace(old, new)

replace_once('index index.html;\nadd_header', 'index index.html;\ninclude /etc/nginx/ryder-site/website-hardening.conf;\nadd_header')
replace_once('    limit_req zone=ryder_intel_assets_ip burst=60 nodelay;\n    limit_req_status 429;',
             '    include /etc/nginx/ryder-site/intel-assets-limits.conf;')
start = value.index('location ~ "^/data/snapshot/')
end = value.index('\n}', start)
snapshot = value[start:end]
assert snapshot.count('    include /etc/nginx/ryder-site/intel-limits.conf;') == 1
snapshot = snapshot.replace('    include /etc/nginx/ryder-site/intel-limits.conf;',
                            '    include /etc/nginx/ryder-site/intel-data-limits.conf;')
snapshot = snapshot.replace('\n    gzip off;\n    gzip_static off;', '')
value = value[:start] + snapshot + value[end:]
replace_once('    limit_conn ryder_intel_connections 8;',
             '    limit_conn ryder_web_client 4;\n    limit_conn ryder_avatar_active 12;')
replace_once('    proxy_connect_timeout 4s;\n    proxy_read_timeout 8s;',
             '    proxy_connect_timeout 2s;\n    proxy_read_timeout 5s;')
path.write_text(value)
