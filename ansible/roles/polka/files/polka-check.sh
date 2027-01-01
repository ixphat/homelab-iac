#!/bin/bash
# Managed by Ansible (roles/polka, ADR-035 #7). Fails when a container of Polka does not run or is not healthy, four looks in a row
set -uo pipefail
want=$'/polka-db running healthy\n/polka running healthy\n/polka-tunnel running -'
for look in 1 2 3 4; do
  got=$(docker inspect -f '{{.Name}} {{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}-{{end}}' polka-db polka polka-tunnel 2>&1)
  [[ $got == "$want" ]] && exit 0
  ((look == 4)) || sleep "${POLKA_CHECK_WAIT:-30}"
done
printf 'Polka is not healthy:\n%s\n' "$got" >&2
exit 1
