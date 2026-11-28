#!/usr/bin/env bash
# Fixture tests for the scan-images.sh gate on docs/vuln-triage/ignore.md (decision 9.4); stub grype, no network.
set -uo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
printf '#!/bin/sh\necho "{\\"matches\\": []}"\n' > "$t/grype"; chmod +x "$t/grype"
# F-02 stubs: grype output without a matches array; one fixable Critical; inventories that fail or list nothing
printf '#!/bin/sh\necho "{}"\n' > "$t/grype-bad"
printf '#!/bin/sh\necho "{\\"matches\\": [{\\"vulnerability\\": {\\"id\\": \\"CVE-0000-1\\", \\"severity\\": \\"Critical\\", \\"fix\\": {\\"state\\": \\"fixed\\"}}}]}"\n' > "$t/grype-crit"
chmod +x "$t/grype-bad" "$t/grype-crit"
printf 'print("x/y:1@sha256:0")\nraise SystemExit(1)\n' > "$t/inv-fail.py"
printf '' > "$t/inv-empty.py"
printf 'print("x/y:1@sha256:0")\n' > "$t/inv-one.py"
: > "$t/empty.md"
cp "$root"/docs/vuln-triage/20*.md "$t/"
ok=$root/docs/vuln-triage/ignore.md
link='([2026-11-21](2026-11-21.md))'
# One N/A row loses its link; every link points to a missing note; an SLA row has no link (allowed)
python3 - "$ok" "$t" "$link" <<'PY'
import sys
s = open(sys.argv[1]).read(); t = sys.argv[2]; link = sys.argv[3]
row = next(l for l in s.splitlines() if "| N/A |" in l and link in l)
open(f"{t}/nolink.md", "w").write(s.replace(row, row.replace(" " + link, ""), 1))
open(f"{t}/badlink.md", "w").write(s.replace("(2026-11-21.md)", "(2026-01-01.md)"))
assert any("| SLA |" in l and "](" not in l for l in s.splitlines()), "no unlinked SLA row left to test"
PY
fail=0
run() { # want-exit ignore-file [grype] [inventory] [text the gate must print]
  err=$(AS_OF=2026-11-28 IGNORE=$2 INVENTORY=${4:-} "$root/scripts/scan-images.sh" "${3:-$t/grype}" --gate 2>&1 >/dev/null)
  got=$?
  [ "$got" = "$1" ] || { echo "::error::scan gate: $(basename "$2") ${3##*/} ${4##*/} exit $got, want $1"; fail=1; }
  [ -z "${5:-}" ] || grep -qF "$5" <<<"$err" || { echo "::error::scan gate: no \"$5\" in: $err"; fail=1; }
}
run 0 "$ok"
run 1 "$t/nolink.md"
run 1 "$t/badlink.md"
run 1 "$ok" "$t/grype-bad" "$t/inv-one.py" "scan failed on x/y:1"
run 1 "$ok" "$t/grype" "$t/inv-fail.py" "inventory failed to list images"
run 1 "$ok" "$t/grype" "$t/inv-empty.py" "no images scanned"
run 1 "$t/empty.md" "$t/grype" "$t/inv-one.py" "missing or empty"
run 1 "$t/empty.md" "$t/grype-crit" "$t/inv-one.py" "fixable Critical CVE-0000-1 on x/y:1 has no row" # FNR == NR trap
run 0 "$ok" "$t/grype" "$t/inv-one.py" # stubs alone pass
echo "scan gate fixtures: fail=$fail"
exit "$fail"
