from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()
old = 'curl -fsS --retry 1 --max-time 15 "${ECS_SITE_URL%/}/data/snapshot/manifest.json"'
new = ('curl --config "$HOME/.config/intelligence-external/receipt.curl" '
       '-fsS --retry 1 --max-time 15 "${ECS_SITE_URL%/}/_publish/intel-receipt"')
assert source.count(old) == 1
path.write_text(source.replace(old, new))
