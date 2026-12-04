#!/usr/bin/env bash
# Fixture test for gen-repo-tree.py (E-167): render, stale check, unlisted entry, missing path, missing markers.
set -uo pipefail
# B-73: an inherited GIT_DIR would point the fixture repo at a real one (INC-005)
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
gen=$(cd "$(dirname "$0")" && pwd)/gen-repo-tree.py
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir -p "$t/scripts" "$t/docs/sub"
git -C "$t" init -q
touch "$t/docs/sub/x.md"
printf 'docs/ | the docs\ndocs/sub/ | a subdir\nscripts/ | s\nREADME.md | readme\n' > "$t/scripts/repo-tree.map"
printf 'intro\n<!-- tree:start -->\nold\n<!-- tree:end -->\noutro\n' > "$t/README.md"
git -C "$t" add -A
fail=0
want() { # want-exit name args...
  w=$1; n=$2; shift 2
  python3 "$gen" --root "$t" "$@" > "$t/out" 2>&1; g=$?
  [ "$g" = "$w" ] || { echo "::error::repo-tree: $n exit $g, want $w"; cat "$t/out"; fail=1; }
}
want 1 stale-check --check
want 0 write
want 0 current-check --check
grep -q '^  sub/ *a subdir' "$t/README.md" || { echo "::error::repo-tree: nested line not rendered"; fail=1; }
grep -q '^outro' "$t/README.md" || { echo "::error::repo-tree: text after the block lost"; fail=1; }
touch "$t/new.txt"; git -C "$t" add new.txt
want 1 unlisted-top-level --check
git -C "$t" rm -qf new.txt
printf 'ghost/ | not tracked\n' >> "$t/scripts/repo-tree.map"
want 1 map-path-missing --check
printf 'no markers\n' > "$t/README.md"
want 1 no-markers
echo "repo-tree fixtures: fail=$fail"
exit "$fail"
