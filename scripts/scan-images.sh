#!/usr/bin/env bash
# Scan every image in the software inventory with Grype; print a Markdown table of counts by severity.
# Report-only (CIS 7.1, docs/vulnerability-management.md): always exits 0, a failed scan shows as ERROR.
# Usage: scripts/scan-images.sh <path to grype>
set -uo pipefail
grype=${1:?path to grype}
root=$(dirname "$0")/..
sev='Critical High Medium Low Negligible Unknown'

echo "| Image | ${sev// / | } | Fix available |"
echo "|---|---|---|---|---|---|---|---|"
python3 "$root/scripts/software-inventory.py" --images | while read -r ref; do
  name=${ref%@*}
  if ! out=$("$grype" "registry:$ref" -o json -q 2>/dev/null); then
    echo "| $name | ERROR |  |  |  |  |  |  |"
    echo "::warning::grype failed on $name" >&2
    continue
  fi
  row=$(jq -r --arg sev "$sev" '[.matches[].vulnerability] as $v
    | ($sev | split(" ") | map(. as $s | [$v[] | select(.severity == $s)] | length))
      + [[$v[] | select(.fix.state == "fixed")] | length] | map(tostring) | join(" | ")' <<<"$out")
  echo "| $name | $row |"
done
exit 0
