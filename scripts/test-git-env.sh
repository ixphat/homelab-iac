#!/usr/bin/env bash
# B-73: the fixture tests run with GIT_DIR exported (as in a hook from a linked worktree) leave that repo untouched (INC-005).
set -uo pipefail
# B-73: an inherited GIT_DIR would point the victim repo below at a real one (INC-005)
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
git init -q "$t/victim"
git -C "$t/victim" -c user.name=test -c user.email=test@example.invalid -c commit.gpgsign=false commit -q --allow-empty -m victim
git -C "$t/victim" worktree add -q "$t/w" -b w
snap() { (cd "$t/victim/.git" && find HEAD config config.worktree refs packed-refs worktrees/w/HEAD worktrees/w/config worktrees/w/config.worktree -type f 2>/dev/null | sort | xargs sha256sum); }
before=$(snap)
fail=0
for s in test-vault-encrypted-check.sh test-cm01-guard.sh test-comment-ratchet.sh; do
  GIT_DIR="$t/victim/.git/worktrees/w" "$here/$s" >/dev/null 2>&1 || { echo "::error::git-env: $s failed with GIT_DIR set"; fail=1; }
done
[ "$(snap)" = "$before" ] || { echo "::error::git-env: the fixture tests changed the repo GIT_DIR points at"; diff <(echo "$before") <(snap); fail=1; }
echo "git-env test: fail=$fail"
exit "$fail"
