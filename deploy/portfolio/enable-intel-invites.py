from pathlib import Path
import sys

path = Path(sys.argv[1])
value = path.read_text()
root = 'location = /intel/ {\n'
catchall = 'location ^~ /api/ { return 404; }'
assert value.count(root) == 1 and value.count(catchall) == 1
assert 'intel-invite-routes.conf' not in value
value = value.replace(root, root + '    error_page 401 = @intel_login;\n')
value = value.replace(catchall, 'location /api/ { return 404; }')
path.write_text(value + '\ninclude /etc/nginx/ryder-site/intel-invite-routes.conf;\n')
