#!/usr/bin/env bash
# B-62: compliance policy as code (Conftest, Rego in policy/). Format, unit tests, then one combined run
# over the repo, so policy/exceptions.rego sees every rule's findings (unused rows).
# Every step runs; any failure fails the script. Usage: [EXCEPTIONS=<file>] scripts/policy-check.sh [path to conftest]
set -uo pipefail
conftest=${1:-conftest}
exc=${EXCEPTIONS:-policy/exceptions.yaml} # EXCEPTIONS=<file>: fixture runs
cd "$(git rev-parse --show-toplevel)" || exit 1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rc=0

"$conftest" fmt --check policy || rc=1
"$conftest" verify --no-color -p policy || rc=1
# Jinja templates are not YAML: the inventory script resolves them, Rego decides on its rows
python3 scripts/software-inventory.py --json > "$tmp/software-inventory.json" || exit 1
# WARN/FAIL lines become GitHub annotations (-o github breaks on a % in a message, e.g. a URL's %20)
"$conftest" test --no-color --all-namespaces --combine --data "$exc" -p policy \
  "$tmp/software-inventory.json" ansible/*.yml ansible/group_vars/all/main.yml \
  ansible/roles/*/defaults/main.yml ansible/roles/*/{tasks,handlers}/*.yml terraform/*.tf |
  sed -E 's/^WARN - [^ ]+ - [a-z_]+ - /::warning::/; s/^FAIL - [^ ]+ - [a-z_]+ - /::error::/' || rc=1
exit "$rc"
