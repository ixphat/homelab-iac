#!/usr/bin/env bash
# Runs .claude/hooks/guard-bash.py on each case in .claude/hooks/guard-bash.cases (R-028); no network.
set -uo pipefail
root=$(dirname "$0")/..
hook=$root/.claude/hooks/guard-bash.py
fail=0 n=0
while IFS=$'\t' read -r want cmd; do
  [[ $want = [ADQ] ]] || continue
  n=$((n + 1))
  cmd=${cmd//\\n/$'\n'}
  out=$(jq -nc --arg c "$cmd" '{tool_name: "Bash", tool_input: {command: $c}}' | python3 -I "$hook")
  got=A
  case $out in *'"deny"'*) got=D ;; *'"ask"'*) got=Q ;; esac
  [ "$got" = "$want" ] || { echo "::error::guard-bash: want $want, got $got: $cmd"; fail=1; }
done < "$root/.claude/hooks/guard-bash.cases"
# Fail closed on input it cannot read
echo 'not json' | python3 -I "$hook" | grep -q '"deny"' || { echo "::error::guard-bash: unreadable input allowed"; fail=1; }
# A-05: the Monitor tool runs shell commands too; a ws-only Monitor has no command
echo '{"tool_name":"Monitor","tool_input":{"command":"ssh -V","description":"x"}}' | python3 -I "$hook" | grep -q '"deny"' || { echo "::error::guard-bash: Monitor ssh allowed"; fail=1; }
echo '{"tool_name":"Monitor","tool_input":{"ws":{"url":"wss://example.invalid"},"description":"x"}}' | python3 -I "$hook" | grep -q . && { echo "::error::guard-bash: Monitor ws not allowed"; fail=1; }
echo '{"tool_name":"Bash","tool_input":{"description":"x"}}' | python3 -I "$hook" | grep -q '"deny"' || { echo "::error::guard-bash: Bash without command allowed"; fail=1; }
jq -e '.hooks.PreToolUse[] | select(any(.hooks[]; .command | test("guard-bash"))) | .matcher | split("|") | index("Monitor")' \
  "$root/.claude/settings.json" >/dev/null || { echo "::error::guard-bash: settings.json matcher misses Monitor"; fail=1; }
# R-028: Write and Edit do not pass the hook, an Edit deny rule covers both
jq -e '.permissions.deny | index("Edit(//**/.git/hooks/**)")' "$root/.claude/settings.json" >/dev/null || { echo "::error::guard-bash: settings.json lets Write/Edit into .git/hooks"; fail=1; }
# R-064: the push question names .github/ changes, committed or not, and stays quiet without them
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR # INC-005
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
g() { git -C "$tmp" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false "$@"; }
note() {
  local out got=no
  out=$(jq -nc --arg d "${4-$tmp}" --arg c "${3-git push}" '{tool_name: "Bash", cwd: $d, tool_input: {command: $c}}' | python3 -I "$hook")
  case $out in *'.github/workflows/x.yml'*) got=yes ;; *'COULD NOT CHECK'*) got=unchecked ;; esac
  [[ $got = "$1" && $out = *'"ask"'* ]] || { echo "::error::guard-bash: .github note, $2: want $1, got $got"; fail=1; }
}
note unchecked "no git repo"
g init -q -b main && touch "$tmp/a" && g add a && g commit -qm a
note unchecked "no origin/main"
g update-ref refs/remotes/origin/main HEAD
g commit -q --allow-empty -m b
note no "no .github change"
mkdir -p "$tmp/.github/workflows" && touch "$tmp/.github/workflows/x.yml" && g add .github
note yes "staged"
g checkout -q -b side && g commit -qm c && g update-ref refs/remotes/origin/side HEAD
note yes "committed, side branch already on GitHub"
g checkout -q main && g commit -q --allow-empty -m d && g merge -q --no-edit side && g branch -q -D side
note yes "merged from a branch on GitHub"
note yes "cd into the repo" "cd $tmp && git push" /
note yes "git -C" "git -C $tmp push" /
note unchecked "cd to another folder" "cd / && git push"
note unchecked "--git-dir" "git --git-dir=$tmp/.git push"
g update-ref refs/remotes/origin/main HEAD
note no "already on main"
echo "guard-bash: $n cases + unreadable input + 3 tool-shape checks + 11 .github notes + matcher, fail=$fail"
exit "$fail"
