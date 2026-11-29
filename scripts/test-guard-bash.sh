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
echo "guard-bash: $n cases + unreadable input + 3 tool-shape checks + matcher, fail=$fail"
exit "$fail"
