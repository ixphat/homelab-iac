#!/usr/bin/env bash
# ADR-027 #6, A5: the check before `rbw unlock` and a host run: clean clone, HEAD = GitHub's main, only approved commits since.
# ADR-027 A5: a tripwire, not proof. Usage: scripts/host-run-check.sh <last approved SHA>   (on CT 121: host-run-check <SHA>, root-owned copy)
set -euo pipefail
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR GIT_CONFIG_PARAMETERS GIT_CONFIG_COUNT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
url=https://github.com/ixphat/homelab-iac.git
g() { git --no-replace-objects -c core.hooksPath=/dev/null -c core.fsmonitor=false "$@"; }
stop() { echo "host-run-check: STOP, do not unlock rbw: $*" >&2; exit 1; }

approved=${1:?usage: host-run-check <last approved commit SHA>}
[[ $approved =~ ^[0-9a-f]{7,40}$ ]] || stop "give the approved commit's SHA, not a name like HEAD or main"
cd "$(g rev-parse --show-toplevel)"
[ -z "$(g status --porcelain --untracked-files=all)" ] || stop "the clone is not clean (git status)"
flags=$(g ls-files -v)
if grep -q '^[a-zS]' <<<"$flags"; then stop "a file is marked assume-unchanged or skip-worktree (git ls-files -v)"; fi
remote=$(g ls-remote "$url" refs/heads/main | cut -f1)
[ -n "$remote" ] || stop "GitHub's main cannot be read"
[ "$(g rev-parse HEAD)" = "$remote" ] || stop "HEAD is not GitHub's main ($remote): git pull --ff-only, then check again"
g merge-base --is-ancestor "$approved" HEAD || stop "$approved is not an ancestor of main: history was rewritten, or the SHA is wrong"
echo "host-run-check: clean, HEAD = GitHub's main. $(g rev-list --count "$approved..HEAD") commits since $approved, compare every SHA with the ones you approved in chat:"
g log --format='%H %ad %s' --date=iso "$approved..HEAD" | cat -v # ADR-027 A5: an escape code in a subject cannot hide a line
