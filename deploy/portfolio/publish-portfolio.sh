#!/bin/bash
set -euo pipefail

if [[ $# != 1 || ! -d "$1" ]]; then
    echo 'Usage: ryder-publish-portfolio /path/to/uploaded/dist' >&2
    exit 2
fi

base=/srv/ryder-portfolio
checker=/opt/ryder-site/check-intel-invite-assets.py
exec 9>"$base/.deploy.lock"
flock 9
previous=$(readlink -e "$base/site")
[[ -L "$base/site" && "$previous" == "$base/releases/"* ]]

release=$(mktemp -d "$base/releases/portfolio.XXXXXXXX")
pending="$release.site"
cleanup() {
    rm -f -- "$pending"
    if [[ $(readlink "$base/site") != "$release" ]]; then
        rm -rf -- "$release"
    fi
}
trap cleanup EXIT

chmod 755 "$release"
cp -R --no-preserve=ownership -- "$1/." "$release/"
if [[ -n $(find "$release" ! -type f ! -type d -print -quit) ]]; then
    echo 'Build must contain only regular files and directories.' >&2
    exit 1
fi
runuser -u www-data -- test -s "$release/index.html"
# Both production invitation routes use this same HTML entry point.
runuser -u www-data -- python3 "$checker" "file://$release/"

ln -s "$release" "$pending"
mv -Tf -- "$pending" "$base/site"
if ! runuser -u www-data -- python3 "$checker" https://ryder-sun-ai.com ||
   { [[ -f /etc/nginx/ryder-site/intel-canonical.conf ]] &&
     ! runuser -u www-data -- python3 "$checker" https://intel.ryder-sun-ai.com; }; then
    ln -s "$previous" "$pending"
    mv -Tf -- "$pending" "$base/site"
    echo "Live check failed. Restored $previous." >&2
    exit 1
fi
echo "Published $release (previous: $previous)"
