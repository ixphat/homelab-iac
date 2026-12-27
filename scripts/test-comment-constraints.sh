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
# pve resolves without AdGuard Home (ADR-017), which runs on it
ip=$(grep -A1 "^        adguard:\$" $a/inventory.yml | grep -oP 'ansible_host: \K\S+')
[ -n "$ip" ] || fail "adguard ansible_host not found in inventory.yml"
grep -E '^dns_servers:' $a/group_vars/all/main.yml | grep -qF "$ip" \
  && fail "dns_servers in group_vars/all/main.yml contains the adguard IP $ip"
# R-008: no partition, filesystem or wipe tool anywhere in Ansible
grep -rnE --include='*.yml' --exclude-dir=.ansible 'community\.general\.(parted|filesystem|lvg|lvol)\b|^\s*-?\s*(parted|filesystem|lvg|lvol):\s*$|\b(parted|mkfs(\.[a-z0-9]+)?|wipefs|sgdisk|fdisk)\b' $a \
  && fail "disk tool in ansible/ (R-008)"
# ADR-008: validate handler first, so a bad config stops the play before the restart
[ "$(grep -m1 -E '^- name:' $a/roles/caddy/handlers/main.yml)" = '- name: Validate caddy config' ] \
  || fail "caddy handlers: first handler is not 'Validate caddy config' (ADR-008)"
# SSH hardening is the last pve task: earlier tasks still run over the old sshd settings
[ "$(awk '/^  handlers:/{exit} /^    - name:/{n=$0} END{print n}' $a/host.yml)" = '    - name: SSH key-only, no root login' ] \
  || fail "host.yml: 'SSH key-only, no root login' is not the last task"
# ADR-009: the one shape renovate.json's regex reads; any other entry would silently get no updates
[ "$(grep -cE '^\s*- ' $a/requirements.yml)" = "$(grep -Pzo '\n  - name: https://github\.com/[\w-]+/[\w.-]+\.git\n    type: git\n    version: [a-f0-9]{40} # v\d+\.\d+\.\d+(?=\n)' $a/requirements.yml | tr -cd '\0' | wc -c)" ] \
  || fail "requirements.yml has a collection that is not GitHub URL as name, type git, commit # vX.Y.Z (ADR-009)"
# B-58: a ruleset flush would also drop Docker's tables on VM 120
grep -nE '^\s*flush\s+ruleset' $a/roles/firewall/templates/nftables.conf.j2 \
  && fail "nftables.conf.j2 flushes the whole ruleset (B-58)"
# E-065: HTTP/3 off, so nothing listens on or opens UDP 443
grep -qE '^\s*protocols h1 h2\s*$' $a/roles/caddy/templates/Caddyfile.j2 \
  || fail "Caddyfile lost 'protocols h1 h2' (HTTP/3 off, E-065)"
grep -nE '^\s*- .*\budp\b.*\b443\b' $a/inventory.yml && fail "inventory.yml opens UDP 443 (HTTP/3 off, E-065)"
# ADR-015 #7: Prometheus has no auth, so only VM 125 may ask it directly; Homepage reads it through Grafana's datasource proxy
[ "$(grep -oE '^\s*- .*\b9090\b.* accept' $a/inventory.yml | sed 's/^ *//')" = "- tcp dport 9090 ip saddr {{ hostvars['n8n']['ansible_host'] }} accept
- meta skuid 10125 tcp dport 9090 ip daddr {{ hostvars['monitoring']['ansible_host'] }} accept" ] \
  || fail "inventory.yml opens Prometheus (9090) to more than VM 125 (ADR-015)"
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
