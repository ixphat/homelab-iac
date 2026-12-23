#!/usr/bin/env bash
# ADR-027 A5: host-run-check.sh passes a clean clone at GitHub's main and stops on each way it can differ. Offline, local fixture.
set -uo pipefail
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
check=$(cd "$(dirname "$0")" && pwd)/host-run-check.sh
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
fail=0
commit() { git -C "$1" -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m "$2"; }
git init -q -b main "$t/origin"
echo a > "$t/origin/f"; git -C "$t/origin" add f; commit "$t/origin" one
approved=$(git -C "$t/origin" rev-parse HEAD)
commit "$t/origin" two
git clone -q "$t/origin" "$t/clone"; cd "$t/clone" || exit 1
git config "url.$t/origin.insteadOf" https://github.com/ixphat/homelab-iac.git
expect() {
  local want=$1 text=$2 name=$3 sha=$4 out rc=pass
  out=$("$check" "$sha" 2>&1) || rc=stop
  if [ "$rc" != "$want" ] || ! grep -q "$text" <<<"$out"; then echo "::error::host-run-check: $name: expected $want, got $rc: $out"; fail=1; fi
}
expect pass ' two$' "clean clone" "$approved"
expect pass '1 commits since' "commit count" "$approved"
expect stop 'not a name' "HEAD as the approved commit" HEAD
expect stop 'not a name' "main as the approved commit" main
echo b >> f; expect stop 'not clean' "changed file" "$approved"; git checkout -q f
touch new; expect stop 'not clean' "untracked file" "$approved"; rm new
git update-index --skip-worktree f; echo b >> f; expect stop 'skip-worktree' "hidden change" "$approved"
git update-index --no-skip-worktree f; git checkout -q f
git update-index --assume-unchanged f; expect stop 'assume-unchanged' "assume-unchanged flag" "$approved"; git update-index --no-assume-unchanged f
commit . local; expect stop "not GitHub's main" "unpushed commit" "$approved"
other=$(git rev-parse HEAD); git reset -q --hard origin/main
expect stop 'not an ancestor' "SHA outside main" "$other"
commit "$t/origin" three; expect stop "not GitHub's main" "clone behind" "$approved"
echo "host-run-check test: fail=$fail"
"$(dirname "$check")/test-play.sh" || fail=1 # ADR-027 A10: the same check, as scripts/play calls it
exit "$fail"
