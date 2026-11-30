#!/usr/bin/env bash
# B-71: the reviewer subagent's Bash hook allows only its read-only commands; the agent file uses the hook.
set -uo pipefail
root=$(dirname "$0")/..
hook=$root/.claude/hooks/reviewer-bash.py
fail=0 n=0
while IFS=$'\t' read -r want cmd; do
  n=$((n + 1))
  out=$(jq -nc --arg c "$cmd" '{tool_name: "Bash", tool_input: {command: $c}}' | python3 -I "$hook")
  got=A; case $out in *'"deny"'*) got=D ;; esac
  [ "$got" = "$want" ] || { echo "::error::reviewer-bash: want $want, got $got: $cmd"; fail=1; }
done <<'EOF'
A	git diff --cached
A	git diff --cached --stat -- ansible/cm01-guard.yml
A	git log --oneline -5 origin/main..HEAD
A	git show HEAD:CLAUDE.md
A	git status --porcelain
A	scripts/test-cm01-guard.sh
A	scripts/context-size-check.sh
A	python3 scripts/roadmap.py --check
A	git rev-parse --short HEAD
A	git ls-files .claude
D	git diff --output x
D	git log --textconv
D	git show --ext-diff=x
D	git log -c core.pager=x
D	git diff -c
D	git -c core.pager=x log
D	git log --exec=x
D	git rebase --exec x HEAD~1
D	git grep x
D	git checkout -- x
D	git commit -m x
D	git add -A
D	git -C /tmp diff
D	git diff --output=/tmp/x
D	git diff --no-index /etc/passwd x
D	git diff --ext-diff
D	git diff; rm -rf x
D	git diff && touch x
D	git log | tee x
D	git diff > x
D	git show $(touch x)
D	cat CLAUDE.md
D	scripts/test-cm01-guard.sh extra
D	bash scripts/test-cm01-guard.sh
D	scripts/rbw-tofu plan
D	python3 scripts/roadmap.py
D	python3 -c 'print(1)'
D	ssh -V
D	git diff "unterminated
EOF
echo 'not json' | python3 -I "$hook" | grep -q '"deny"' || { echo "::error::reviewer-bash: unreadable input allowed"; fail=1; }
grep -q 'reviewer-bash.py' "$root/.claude/agents/reviewer.md" || { echo "::error::reviewer-bash: reviewer.md does not use the hook"; fail=1; }
grep -qx 'tools: Read, Grep, Glob, Bash' "$root/.claude/agents/reviewer.md" || { echo "::error::reviewer-bash: reviewer.md tools are not exactly Read, Grep, Glob, Bash"; fail=1; } # no tools line = every tool
echo "reviewer-bash: $n cases + unreadable input + agent file, fail=$fail"
exit "$fail"
