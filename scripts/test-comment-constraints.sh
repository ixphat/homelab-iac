#!/usr/bin/env bash
# Checks the constraints that code comments only point to by ID. Usage: scripts/test-comment-constraints.sh [repo root]
set -uo pipefail
cd "${1:-$(dirname "$0")/..}" || exit 1
a=ansible
fails=0
fail() { echo "comment-constraints: $*" >&2; fails=1; }

# #clear is apt syntax that drops Debian's default origins (security updates only)
grep -qx '#clear Unattended-Upgrade::Origins-Pattern;' $a/roles/base/files/52homelab-security \
  || fail "52homelab-security lost its #clear line"
# A-01, R-035: Loki has no auth, so no delete API
grep -qE '^\s*deletion_mode: disabled\s*$' $a/roles/monitoring/templates/loki.yml.j2 \
  || fail "loki deletion_mode is not disabled"
grep -qE '^\s*- /mnt/immich-camellia:/var/syncthing/camellia:ro\b' $a/roles/syncthing/templates/compose.yml.j2 \
  || fail "syncthing camellia mount is not :ro"
grep -rqi 'insecure_skip_verify' $a/roles/caddy \
  && fail "caddy role uses insecure_skip_verify (backends trust only their own cert)"
# pve resolves without Pi-hole or AdGuard Home (ADR-017), which run on it
for h in pihole adguard; do
  ip=$(grep -A1 "^        $h:\$" $a/inventory.yml | grep -oP 'ansible_host: \K\S+')
  [ -n "$ip" ] || fail "$h ansible_host not found in inventory.yml"
  grep -E '^dns_servers:' $a/group_vars/all/main.yml | grep -qF "$ip" \
    && fail "dns_servers in group_vars/all/main.yml contains the $h IP $ip"
done
# R-008: no partition, filesystem or wipe tool anywhere in Ansible
grep -rnE --include='*.yml' 'community\.general\.(parted|filesystem|lvg|lvol)\b|^\s*-?\s*(parted|filesystem|lvg|lvol):\s*$|\b(parted|mkfs(\.[a-z0-9]+)?|wipefs|sgdisk|fdisk)\b' $a \
  && fail "disk tool in ansible/ (R-008)"
# ADR-008: validate handler first, so a bad config stops the play before the restart
[ "$(grep -m1 -E '^- name:' $a/roles/caddy/handlers/main.yml)" = '- name: Validate caddy config' ] \
  || fail "caddy handlers: first handler is not 'Validate caddy config' (ADR-008)"
# SSH hardening is the last pve task: earlier tasks still run over the old sshd settings
[ "$(awk '/^  handlers:/{exit} /^    - name:/{n=$0} END{print n}' $a/host.yml)" = '    - name: SSH key-only, no root login' ] \
  || fail "host.yml: 'SSH key-only, no root login' is not the last task"
# Renovate's ansible-galaxy manager reads an inline comment as part of the collection name
grep -nE '^\s*- name: .*#' $a/requirements.yml && fail "inline comment on a requirements.yml collection-name line"
# B-58: a ruleset flush would also drop Docker's tables on VM 120
grep -nE '^\s*flush\s+ruleset' $a/roles/firewall/templates/nftables.conf.j2 \
  && fail "nftables.conf.j2 flushes the whole ruleset (B-58)"
# E-065: HTTP/3 off, so nothing listens on or opens UDP 443
grep -qE '^\s*protocols h1 h2\s*$' $a/roles/caddy/templates/Caddyfile.j2 \
  || fail "Caddyfile lost 'protocols h1 h2' (HTTP/3 off, E-065)"
grep -nE '^\s*- .*\budp\b.*\b443\b' $a/inventory.yml && fail "inventory.yml opens UDP 443 (HTTP/3 off, E-065)"
# Prometheus has no auth: Homepage reads it through Grafana's datasource proxy
[ "$(awk '/dest: \/etc\/default\/prometheus$/{p=1} /^- name:/{p=0} p' $a/roles/monitoring/tasks/main.yml | grep -oE -- '--web\.listen-address[= ][^ "]+')" = '--web.listen-address=127.0.0.1:9090' ] \
  || fail "Prometheus --web.listen-address is not only 127.0.0.1:9090"
# Gatus is a status page only: alerts stay in Alertmanager
grep -nE '^\s*alerting:' $a/roles/gatus/templates/config.yaml.j2 && fail "gatus config.yaml.j2 has an alerting: block"
# A-22: no-touch window, also for a Persistent catch-up
grep -qx 'ExecCondition=/usr/local/sbin/offsite-backup window' $a/roles/offsite_backup/templates/offsite.service.j2 \
  || fail "offsite.service.j2 lost its window ExecCondition (A-22)"
# E-168: render-diagram.sh and the CI install step pin the same d2 version
v=$(grep -oP "^want=\K\S+" scripts/render-diagram.sh)
grep -qF "releases/download/$v/d2-$v-linux-amd64.tar.gz" .github/workflows/security.yml \
  || fail "d2 version in render-diagram.sh ($v) differs from security.yml (E-168)"

exit $fails
