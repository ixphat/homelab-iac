#!/usr/bin/env bash
# Fixture tests for the scan-images.sh gate on docs/vuln-triage/ignore.md (decision 9.4); stub grype, no network.
set -uo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
printf '#!/bin/sh\necho "{\\"matches\\": []}"\n' > "$t/grype"; chmod +x "$t/grype"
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
run() { # want-exit file
  AS_OF=2026-11-28 IGNORE=$2 "$root/scripts/scan-images.sh" "$t/grype" --gate >/dev/null 2>&1
  got=$?
  [ "$got" = "$1" ] || { echo "::error::scan gate: $(basename "$2") exit $got, want $1"; fail=1; }
}
run 0 "$ok"
run 1 "$t/nolink.md"
run 1 "$t/badlink.md"
echo "scan gate fixtures: fail=$fail"
exit "$fail"
