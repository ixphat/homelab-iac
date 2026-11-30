#!/usr/bin/env bash
# Fixture test for vault-encrypted-check.sh (A-06): a temp git repo whose middle commit has a plaintext vault.yml.
set -uo pipefail
# B-73: an inherited GIT_DIR would point the fixture repo at a real one (INC-005)
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
check=$(cd "$(dirname "$0")" && pwd)/vault-encrypted-check.sh
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
g() { git -C "$t" -c user.name=test -c user.email=test@example.invalid -c commit.gpgsign=false "$@"; }
g init -q
mkdir -p "$t/group_vars/all"
# shellcheck disable=SC2016 # the literal header text, not a variable
enc='$ANSIBLE_VAULT;1.1;AES256'
commit() { printf '%s\n' "$1" > "$t/group_vars/all/vault.yml"; g add -A; g commit -q -m "$2"; }
commit "$enc" enc1
commit 'fixture_plain_marker: x' plain # the leak a tip-only check misses
commit "$enc" enc2
echo other > "$t/other.txt"; g add -A; g commit -q -m other
g rm -q group_vars/all/vault.yml; g commit -q -m delete # a deleted vault file has no blob: not a failure
fail=0
run() { # want-exit range...
  want=$1; shift
  out=$(cd "$t" && "$check" "$@" 2>&1); got=$?
  [ "$got" = "$want" ] || { echo "::error::vault-check: range $* exit $got, want $want"; fail=1; }
  ! grep -q fixture_plain_marker <<<"$out" || { echo "::error::vault-check printed file contents"; fail=1; }
}
run 1 HEAD                  # full history includes the plaintext commit
run 1 HEAD~4..HEAD          # range starting after enc1: plain is inside
run 0 HEAD~2..HEAD          # other + delete only
run 0 HEAD~3..HEAD          # enc2 fixed the file, plain is outside the range
run 0 HEAD~4                # enc1 only (the root commit)
run 128 no-such-ref         # a bad range fails closed (git's exit code)
echo "vault-check fixtures: fail=$fail"
exit "$fail"
