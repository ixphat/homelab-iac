#!/usr/bin/env bash
# Fixture test for dashboards.py (E-169): the repo passes, each kind of tampering fails.
set -uo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
role=ansible/roles/monitoring
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
fail=0

fresh() { # copy of just what dashboards.py reads
  rm -rf "${t:?}/w"; mkdir -p "$t/w/scripts" "$t/w/$role/tasks" "$t/w/$role/files"
  cp "$root/scripts/dashboards.py" "$t/w/scripts/"
  cp "$root/$role/tasks/main.yml" "$t/w/$role/tasks/"
  cp -r "$root/$role/files/dashboards" "$root/$role/files/dashboards-upstream" "$t/w/$role/files/"
}
run() { # want-exit name [report text]
  python3 "$t/w/scripts/dashboards.py" --check > "$t/out" 2>&1; got=$?
  [ "$got" = "$1" ] || { echo "::error::dashboards: $2 exit $got, want $1"; cat "$t/out"; fail=1; }
  [ -z "${3:-}" ] || grep -q "$3" "$t/out" || { echo "::error::dashboards: $2 report lacks '$3'"; cat "$t/out"; fail=1; }
}
d="$role/files/dashboards"

fresh; run 0 repo
fresh; echo ' ' >> "$t/w/$d/Hosts/proxmox.json"; run 1 patched-copy-edited 'not the original plus the manifest patches'
fresh; echo ' ' >> "$t/w/$role/files/dashboards-upstream/1860-r46.json"; run 1 original-edited 'differs from the manifest hash'
fresh; sed -i 's/"uid": "prometheus"/"uid": "nope"/' "$t/w/$d/Sites/sites.json"; run 1 unknown-datasource 'not provisioned'
fresh; cp "$t/w/$d/Sites/sites.json" "$t/w/$d/Logs/dup.json"; run 1 duplicate-uid 'also in'
fresh; cp "$t/w/$d/Sites/sites.json" "$t/w/$d/sites.json"; run 1 file-outside-folder 'live only as'
fresh; sed -i 's/Sites and network/host 192.0.2.1/' "$t/w/$d/Sites/sites.json"; run 1 ip-address 'IP address'
fresh; sed -i 's/"count": 127/"count": 126/' "$t/w/$role/files/dashboards-upstream/manifest.json"; run 1 patch-count 'manifest says'
fresh; rm "$t/w/$d/Overview/homelab-overview.json"; run 1 home-missing 'homelab-overview'

echo "dashboards fixtures: fail=$fail"
exit "$fail"
