#!/usr/bin/env bash
# Fixture test for check-md-links.py (E-167): good links pass, each kind of broken link fails.
set -uo pipefail
chk=$(cd "$(dirname "$0")" && pwd)/check-md-links.py
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir -p "$t/sub"
# shellcheck disable=SC2016 # literal backticks
printf '# Title\n\n## Two words\n\nline\n## The `foo` flag\n## my_var\n## Dup\n## Dup\n' > "$t/sub/b.md"
touch "$t/sub/c.txt"
fail=0
run() { # want-exit name body [message the report must contain]
  printf '%b' "$3" > "$t/a.md"
  python3 "$chk" "$t/a.md" > "$t/out" 2>&1; got=$?
  [ "$got" = "$1" ] || { echo "::error::md-links: $2 exit $got, want $1"; cat "$t/out"; fail=1; }
  [ -z "${4:-}" ] || grep -q "$4" "$t/out" || { echo "::error::md-links: $2 report lacks '$4'"; cat "$t/out"; fail=1; }
}
run 0 good "[f](sub/b.md) [a](sub/b.md#two-words) [l](sub/b.md?plain=1#L3) [s](#top) [x](https://example.invalid/none)\n# Top\n"
# shellcheck disable=SC2016 # literal backticks
run 0 code-ignored '`[x](nope.md)`\n```\n[y](nope.md)\n```\n'
run 0 slugs '[a](sub/b.md#the-foo-flag) [b](sub/b.md#my_var) [c](sub/b.md#dup) [d](sub/b.md#dup-1) [e](sub/c.txt#frag)\n'
run 0 tilde-fence '~~~\n[y](nope.md)\n~~~\n'
run 1 missing-file '[f](sub/none.md)\n' 'a.md:1: missing file'
run 1 missing-anchor '\n[a](sub/b.md#nope)\n' 'a.md:2: missing anchor'
run 1 missing-self-anchor '[a](#nope)\n' 'missing anchor'
run 1 wrong-slug '[a](sub/b.md#myvar)\n' 'missing anchor'
run 1 line-past-end '[l](sub/b.md#L99)\n' 'past end'
python3 -B -c 'import importlib, pathlib, sys
sys.path.insert(0, sys.argv[1])
a = importlib.import_module("check-md-links").anchors(pathlib.Path(sys.argv[2]))
sys.exit((a["dup"], a["dup-1"]) != (8, 9))' "$(dirname "$chk")" "$t/sub/b.md" || { echo "::error::md-links: line numbers of two headings with one name"; fail=1; }
echo "md-links fixtures: fail=$fail"
exit "$fail"
