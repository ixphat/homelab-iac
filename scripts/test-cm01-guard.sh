#!/usr/bin/env bash
# B-70: the CM-01 guard's assert conditions read no variable, and forged extra vars cannot pass a dirty tree.
set -uo pipefail
# B-73: an inherited GIT_DIR would point the fixture repo and the guard's git lookups at a real one (INC-005)
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
guard=$(cd "$(dirname "$0")/.." && pwd)/ansible/cm01-guard.yml
fail=0

# Static: names in every assert `that` other than lookup/range, and in its `when` other than cm01_override.
py=$(sed -n '1s/^#! *//p' "$(command -v ansible-playbook)")
# shellcheck disable=SC2086 # the shebang may be "/usr/bin/env python3": two words
$py - "$guard" <<'EOF' || fail=1
import sys, yaml, jinja2, jinja2.meta
env, bad, asserts = jinja2.Environment(), [], 0
names = lambda e: jinja2.meta.find_undeclared_variables(env.parse('{{ %s }}' % e))
for play in yaml.safe_load(open(sys.argv[1])):
    for t in play.get('tasks', []):
        if 'ansible.builtin.assert' not in t:
            continue
        asserts += 1
        that = t['ansible.builtin.assert']['that']
        for e in that if isinstance(that, list) else [that]:
            bad += [(t['name'], n) for n in names(e) - {'lookup'}]
        bad += [(t['name'], n) for n in names(t.get('when', 'true')) - {'cm01_override'}]
for task, n in bad:
    print(f"::error::cm01-guard: '{task}' reads variable {n}, which -e can forge")
if asserts < 2:
    print(f"::error::cm01-guard: {asserts} assert tasks, expected 2")
sys.exit(1 if bad or asserts < 2 else 0)
EOF

# Behaviour: a temp repo whose origin/main == HEAD; a stub date sets the clock.
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir "$t/bin" "$t/repo"
g() { git -C "$t/repo" -c user.name=test -c user.email=test@example.invalid -c commit.gpgsign=false "$@"; }
g init -q
# A-43: a bare "GitHub" for ls-remote, sharing the fixture's objects
git init -q --bare "$t/origin.git"; echo "$t/repo/.git/objects" > "$t/origin.git/objects/info/alternates"
g remote add origin "$t/origin.git"
remote() { git --git-dir="$t/origin.git" update-ref refs/heads/main "$(g rev-parse HEAD)"; }
cp "$guard" "$t/repo/"
g add -A; g commit -q -m guard; g update-ref refs/remotes/origin/main HEAD; remote
clock() { printf '#!/bin/sh\necho %s\n' "$1" > "$t/bin/date"; chmod +x "$t/bin/date"; }
forged='{"cm01_problems": [], "cm01_hhmm": 1200, "cm01_git": {"results": [{"rc": 0, "stdout": ""}, {"rc": 0, "stdout": "a"}, {"rc": 0, "stdout": "a"}]}}'
run() { # want-exit want-text name ansible-playbook-args...
  want=$1 text=$2 name=$3; shift 3
  out=$(PATH="$t/bin:$PATH" ansible-playbook -i localhost, -c local --check "$t/repo/cm01-guard.yml" "$@" 2>&1); got=$?
  if [ "$want" = 0 ]; then ok=$([ "$got" = 0 ] && echo y); else ok=$([ "$got" != 0 ] && echo y); fi
  if [ "$ok" = y ] && grep -q -- "$text" <<<"$out"; then echo "cm01-guard: ok: $name"; else
    echo "::error::cm01-guard: $name: exit $got, want $want with '$text'"; echo "$out"; fail=1; fi
}
clock 1200
run 0 'ok=' 'clean tree, HEAD == origin/main, 12:00 passes'
echo x > "$t/repo/dirty.txt"
run 2 'CM-01: 1 uncommitted' 'dirty tree + forged extra vars stops' -e "$forged"
run 0 'CM-01 OVERRIDE' 'dirty tree + cm01_override runs with the banner' -e cm01_override=test
rm "$t/repo/dirty.txt"; g commit -q --allow-empty -m ahead
run 2 'CM-01: 0 uncommitted' 'HEAD ahead of origin/main + forged extra vars stops' -e "$forged"
g update-ref refs/remotes/origin/main HEAD
run 2 'remote main' 'HEAD == local origin/main but GitHub main differs (stale PC) stops' -e "$forged"
remote; clock 0300
run 2 'inside no-touch window' '03:00 + forged cm01_hhmm stops' -e "$forged"
echo "cm01-guard tests: fail=$fail"
exit "$fail"
