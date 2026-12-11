#!/usr/bin/env bash
# Scan every image in the software inventory with Grype; print a Markdown table of counts by severity.
# Report-only (CIS 7.1, docs/policies/vulnerability-management.md): exits 0, a failed scan shows as ERROR.
# --gate (Monday CI, ADR-014 C3): exit 1 on a fixable Critical without a row in docs/vuln-triage/ignore.md,
# an expired row, an N/A row without a link to its triage note, or a failed scan.
# Fails closed (F-02): unreadable grype output, no images from the inventory, an empty or missing ignore.md.
# A-12: fixable Highs whose fix is older than 30 days (High SLA, clock = grype's fix first-observed date) only warn,
# one ::warning:: per image, in every mode; they never fail the gate.
# A-38: an R-nnn basis must exist in docs/risk-register.md (error); a row expiring within 14 days warns.
# AS_OF=YYYY-MM-DD sets "today", IGNORE=<file> the accept list, RISKS=<file> the risk register and INVENTORY=<script> the image lister, for tests.
# Usage: scripts/scan-images.sh <path to grype> [--gate]
set -uo pipefail
grype=${1:?path to grype}
gate=${2:-}
root=$(dirname "$0")/..
today=${AS_OF:-$(date +%F)}
ignore=${IGNORE:-$root/docs/vuln-triage/ignore.md}
inventory=${INVENTORY:-$root/scripts/software-inventory.py}
risks=${RISKS:-$root/docs/risk-register.md}
found=$(mktemp); trap 'rm -f "$found"' EXIT
sev='Critical High Medium Low Negligible Unknown'
pre=() # problems found before the gate
late=() # A-12 warnings
cutoff=$(date -d "$today -30 days" +%F)
soon=$(date -d "$today +14 days" +%F)
risk_ids=" $(grep -oE '^### R-[0-9]+' "$risks" 2>/dev/null | cut -c5- | tr '\n' ' ')"
[ "$risk_ids" != " " ] || pre+=("::error::no risk IDs read from $risks (gate fails closed)")

echo "| Image | ${sev// / | } | Fix available |"
echo "|---|---|---|---|---|---|---|---|"
images=$(python3 "$inventory" --images) || pre+=("::error::software inventory failed to list images (gate fails closed)")
[ -n "$images" ] || pre+=("::error::no images scanned (gate fails closed)")
[ -s "$ignore" ] || pre+=("::error::$ignore is missing or empty (gate fails closed)")
while read -r ref; do
  [ -n "$ref" ] || continue
  name=${ref%@*}
  if ! out=$("$grype" "registry:$ref" -o json -q 2>/dev/null) || ! jq -e '.matches | type == "array"' >/dev/null 2>&1 <<<"$out"; then
    echo "| $name | ERROR |  |  |  |  |  |  |"
    echo "::warning::grype failed on $name" >&2
    echo "$name	SCAN-FAILED" >> "$found"
    continue
  fi
  jq -r --arg img "$name" '[.matches[].vulnerability | select(.severity == "Critical" and .fix.state == "fixed") | .id]
    | unique[] | "\($img)\t\(.)"' <<<"$out" >> "$found"
  row=$(jq -r --arg sev "$sev" '[.matches[].vulnerability] as $v
    | ($sev | split(" ") | map(. as $s | [$v[] | select(.severity == $s)] | length))
      + [[$v[] | select(.fix.state == "fixed")] | length] | map(tostring) | join(" | ")' <<<"$out")
  echo "| $name | $row |"
  # no fix date = can't tell its age: not counted
  highs=$(jq -r --arg cut "$cutoff" '[.matches[].vulnerability | select(.severity == "High" and .fix.state == "fixed")
    | select(([.fix.available[]?.date] | min // "9999") < $cut) | .id] | unique | "\(length) \(.[0:5] | join(" "))"' <<<"$out")
  [ "${highs%% *}" = 0 ] || late+=("::warning::$name: ${highs%% *} fixable High(s) with a fix older than 30 days, past the High SLA (not a gate failure): ${highs#* } …")
done <<<"$images"
[ ${#late[@]} -eq 0 ] || printf '%s\n' "${late[@]}" >&2

# Gate: ignore.md rows are "| id | image | basis | expires | note |"; every problem is one ::error:: line
# FILENAME == ARGV[1], not FNR == NR: that is also true for $found when ignore.md is empty
problems=$([ ${#pre[@]} -eq 0 ] || printf '%s\n' "${pre[@]}"; awk -F'\t' -v today="$today" -v soon="$soon" -v risks="$risk_ids" -v dir="$(dirname "$ignore")" '
  FILENAME == ARGV[1] { if ($0 ~ /^\| [A-Z]/ && $0 !~ /^\| Vulnerability /) { split($0, c, / *\| */)
      ok[c[3] "\t" c[2]] = c[5]
      if (c[4] !~ /^(R-[0-9][0-9][0-9]|N\/A|SLA)$/ || c[5] !~ /^20[0-9][0-9]-[01][0-9]-[0-3][0-9]$/)
        print "::error::bad basis or date in docs/vuln-triage/ignore.md: " $0
      if (c[4] ~ /^R-/ && !index(risks, " " c[4] " "))
        print "::error::" c[4] " in docs/vuln-triage/ignore.md is not in the risk register: " c[2] " on " c[3]
      if (c[5] >= today && c[5] <= soon) print "::warning::" c[4] " row in docs/vuln-triage/ignore.md expires " c[5] " (within 14 days): " c[2] " on " c[3]
      # N/A needs its proof: a link to an existing triage note in the same folder
      if (c[4] == "N/A" && !(match(c[6], /\]\(20[0-9][0-9]-[01][0-9]-[0-3][0-9]\.md\)/) \
          && (getline line < (dir "/" substr(c[6], RSTART + 2, RLENGTH - 3))) >= 0))
        print "::error::N/A row without a link to its triage note in docs/vuln-triage/ignore.md: " c[2] " on " c[3]
      if (c[5] < today) print "::error::expired " c[4] " row in docs/vuln-triage/ignore.md (" c[5] "): " c[2] " on " c[3] }
    next }
  $2 == "SCAN-FAILED" { print "::error::scan failed on " $1 " (gate fails closed)"; next }
  !(($1 "\t" $2) in ok) { print "::error::fixable Critical " $2 " on " $1 " has no row in docs/vuln-triage/ignore.md" }
' "$ignore" "$found")
soon_rows=$(grep '^::warning::' <<<"$problems")
problems=$(grep -v '^::warning::' <<<"$problems")
[ -z "$soon_rows" ] || echo "$soon_rows" >&2 # A-38: a warning in every mode, never a failure
echo
if [ -n "$problems" ]; then
  echo "Gate (as of $today): $(grep -c . <<<"$problems") problem(s)"
  [ "$gate" = --gate ] && { echo "$problems" >&2; exit 1; }
  echo "${problems//::error::/::warning::}" >&2 # push/PR: report only
else
  echo "Gate (as of $today): every fixable Critical has an unexpired row in docs/vuln-triage/ignore.md"
fi
exit 0
