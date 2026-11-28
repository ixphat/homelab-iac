#!/usr/bin/env bash
# B-62: compliance policy as code (Conftest, Rego in policy/). Unit tests first, then the repo.
# Every step runs; any failure fails the script. Usage: scripts/policy-check.sh [path to conftest]
set -uo pipefail
conftest=${1:-conftest}
cd "$(git rev-parse --show-toplevel)" || exit 1
rc=0
ct() { "$conftest" test --no-color --data policy/exceptions.yaml -p policy "$@" || rc=1; }

"$conftest" fmt --check policy || rc=1
"$conftest" verify --no-color -p policy || rc=1
ct --namespace exceptions policy/exceptions.yaml
# Jinja templates are not YAML: the inventory script resolves them, Rego decides on its rows
rows=$(python3 scripts/software-inventory.py --json) || exit 1
ct --namespace pins --parser json - <<<"$rows"
ct --namespace guests --combine ansible/inventory.yml ansible/services.yml terraform/*.tf
ct --namespace secrets ansible/inventory.yml ansible/group_vars/all/main.yml ansible/roles/*/defaults/main.yml
exit "$rc"
