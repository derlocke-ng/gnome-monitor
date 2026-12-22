#!/usr/bin/env bash
# Release gate: the newest CHANGELOG.md section is the manifest's version, and
# the scripts are executable in git. CI, kiwi-release and the release workflow
# run this.
set -euo pipefail
cd "$(dirname "$0")/.."
rc=0
bad() { echo "check-version: $*" >&2; rc=1; }
m="$(sed -n 's/^VERSION=//p' kiwi.manifest | head -1)"
c="$(grep -m1 -oE '^## [0-9]+(\.[0-9]+)*' CHANGELOG.md | cut -c4-)"
[[ $c == "$m" ]] || bad "the newest CHANGELOG.md section is $c, kiwi.manifest says $m"
for f in bin/gnome-monitor gui/gnome-monitor-panel install.sh tests/check-version.sh; do
    [[ "$(git ls-files -s -- "$f" | cut -d' ' -f1)" == 100755 ]] || bad "$f is not executable in git"
done
(( rc )) || echo "check-version: ok ($m)"
exit $rc
