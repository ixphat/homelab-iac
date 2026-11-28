#!/usr/bin/env bash
# Runs .claude/hooks/guard-bash.py on each case in .claude/hooks/guard-bash.cases (R-028); no network.
set -uo pipefail
root=$(dirname "$0")/..
hook=$root/.claude/hooks/guard-bash.py
fail=0 n=0
while IFS=$'\t' read -r want cmd; do
  [[ $want = [AD] ]] || continue
  n=$((n + 1))
  got=A
  jq -nc --arg c "$cmd" '{tool_name: "Bash", tool_input: {command: $c}}' | python3 -I "$hook" | grep -q '"deny"' && got=D
  [ "$got" = "$want" ] || { echo "::error::guard-bash: want $want, got $got: $cmd"; fail=1; }
done < "$root/.claude/hooks/guard-bash.cases"
# Fail closed on input it cannot read
echo 'not json' | python3 -I "$hook" | grep -q '"deny"' || { echo "::error::guard-bash: unreadable input allowed"; fail=1; }
echo "guard-bash: $n cases + unreadable input, fail=$fail"
exit "$fail"
