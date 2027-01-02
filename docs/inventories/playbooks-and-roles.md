# Playbooks and roles

All playbooks are in `ansible/` and start with the CM-01 guard ([cm01-guard.yml](../../ansible/cm01-guard.yml)). How to run them: [run a playbook](../runbooks/run-a-playbook.md).

## Playbooks

| Playbook | Hosts | Connection | What it does |
|---|---|---|---|
| [host.yml](../../ansible/host.yml) | pve | `phat`, sudo (`--become-password-file`) | Repos and upgrade (tag `upgrade`), data disk mount and storage, virtiofs mappings, vzdump job and hook, CT 121 `/dev/net/tun` (ADR-027 #9), disk health checks (smartd), `homelab-check`, notification targets, users and API tokens, node_exporter, Tailscale, pve firewall, SSH hardening |
| [services.yml](../../ansible/services.yml) | Every guest | CTs as `root`, VM 120 as `phat` with sudo | Guest baseline, then one play per service with its role and `firewall`, then Alloy |
| [update.yml](../../ansible/update.yml) | Every guest, `serial: 1` | Same; snapshots via pve | Snapshot, `apt full-upgrade`, role `update.yml`, restarts, role `health.yml`; deletes the snapshot when healthy, keeps it otherwise |
| [software-drift.yml](../../ansible/software-drift.yml) | Every host | Same | Read-only: manual apt packages, running services and containers compared with `software-baseline/<host>.txt` (CIS 2.3) |

### services.yml play order

| Play | Hosts | Roles |
|---|---|---|
| Guest baseline | `containers:vms` | `base` |
| AdGuard Home | adguard | `adguard`, `firewall` |
| Tailscale subnet router | tailscale | `tailscale`, `firewall` |
| SSO portal | authelia | `authelia`, `firewall` |
| Caddy reverse proxy | caddy | `caddy`, `firewall` |
| Monitoring | monitoring | `firewall`, `monitoring` (Prometheus does not start without the firewall, [ADR-015](../decisions/ADR-015-n8n-control-report.md)) |
| Status page | gatus | `gatus`, `firewall` |
| Web terminal | terminal | `terminal`, `tailscale`, `firewall`, then the admin ttyd (`terminal`, `tasks_from: admin`), which must not start before the firewall ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A7) |
| Hermes Agent VM, base; Hermes Agent | hermes | `docker`, `node_exporter`, `hermes` (folders only), `alloy`; then `firewall`, `hermes` (Alloy before the firewall: nft needs user `alloy`; the container starts only after egress is filtered, [ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md)) |
| Login server authentik, base; Login server authentik | authentik | `docker`, `node_exporter`, `alloy`; then `firewall`, `authentik` (both firewalls are loaded before the first container starts, [ADR-033](../decisions/ADR-033-authentik-trial.md)) |
| Control report n8n, base; Control report n8n | n8n | `docker`, `node_exporter`, `alloy`; then `firewall`, `n8n` (the container starts only after egress is filtered, [ADR-015](../decisions/ADR-015-n8n-control-report.md)) |
| Polka VM, firewall first; Polka VM, Docker and the bot | polka | `node_exporter`, `alloy`, `firewall`; then a check of the vault values, `docker`, `polka`, `offsite_backup` (nft needs user `alloy`, and no container may run before the LAN block, [ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md)) |
| Docker VM | docker | `docker`, `node_exporter`, `firewall`, `offsite_backup`, then each role in `docker_apps` |
| Log shipping | `alloy:!pve` | `alloy` (tag `alloy`) |

Authelia runs before Caddy because Caddy reads Authelia's certificate; Alloy runs last because it reads Loki's certificate from CT 116.

### update.yml per guest

```yaml
- name: Snapshot before update
  ansible.builtin.command: "{{ pve_cmd }} snapshot {{ vmid }} {{ snap }}"
  delegate_to: pve
```

`vmid` comes from the address (100 + last octet), `pve_cmd` is `pct` or `qm` by group. A role takes part in updates by having `tasks/update.yml` and `tasks/health.yml`; the playbook includes them when they exist.

## Roles

| Role | Applied to | Purpose |
|---|---|---|
| `base` | Every guest; parts on pve | Security updates and their verdict line, time zone, journald retention, idle shell timeout, sudo user, SSH keys |
| `firewall` | Every guest | nftables, default drop; SSH from CT 113 and CT 121, plus `firewall_rules`; trap ports on VM 120 and VM 122 ([ADR-031](../decisions/ADR-031-trap-ports.md)); LAN block for the containers of VM 124 ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md)) |
| `alloy` | Group `alloy` | Ships journald to Loki on CT 116, with redaction |
| `node_exporter` | pve, VM 120 | Host metrics on port 9100 |
| `tailscale` | CT 113, pve, CT 121 | Subnet router (CT 113, userspace); admin node with `tailscale serve` for the GUI (pve); way to pve for user `phat` (CT 121, joined by hand) |
| `adguard` | CT 119 | DNS filter, pinned release, config from `desired.yaml` ([ADR-017](../decisions/ADR-017-adguard-home-not-pihole.md)) |
| `caddy` | CT 115 | Pinned Caddy build, Caddyfile from `caddy_proxies` ([ADR-008](../decisions/ADR-008-pinned-caddy-build.md)) |
| `authelia` | CT 118 | SSO portal, users, OIDC clients ([ADR-010](../decisions/ADR-010-authelia-not-authentik.md)) |
| `monitoring` | CT 116 | Prometheus, Alertmanager, Grafana, Loki, blackbox and pve exporters, alert rules, dashboards |
| `gatus` | CT 117 | Status page, binary built from pinned source ([R-031](../risk-register.md#r-031)) |
| `terminal` | CT 121 | ttyd + tmux, binaries pinned by hash and fetched on the controller ([ADR-026](../decisions/ADR-026-web-terminal-claude-code.md)); Claude Code from Anthropic's signed apt repository, updated daily (ADR-027 A9); user `phat`, the admin ttyd and CI's tools ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md)) |
| `hermes` | VM 122 | Hermes Agent container pinned by digest, managed scope at `/etc/hermes` (read-only), Discord allow-list, secrets from the vault ([ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md)) |
| `n8n` | VM 125 | n8n container pinned by digest with five kinds of node; the weekly control report as a workflow from this repo, brought in and compared by `n8n-workflow` ([ADR-015](../decisions/ADR-015-n8n-control-report.md)) |
| `authentik` | VM 123 | authentik server and worker with PostgreSQL, pinned by digest; settings as a blueprint; `authentik-link`, `authentik-restore`, `authentik-settings` and the nightly job ([ADR-033](../decisions/ADR-033-authentik-trial.md)) |
| `docker` | VM 120 | Docker at exact versions, `DOCKER-USER` rules, `app-backup` script and timer helper |
| `offsite_backup` | VM 120, VM 124 | Daily restic backup to B2 and weekly check ([ADR-012](../decisions/ADR-012-offsite-backup-b2.md)); repository, key, paths and pings per host ([ADR-035](../decisions/ADR-035-polka-install-backup-watch.md) #6) |
| `polka` | VM 124 | The owner's Discord bot: compose file, settings from the vault, nightly dump, container check; starts only with `polka_start` ([ADR-035](../decisions/ADR-035-polka-install-backup-watch.md)) |
| `vaultwarden`, `immich`, `syncthing`, `ezbookkeeping`, `homepage`, `seafile` | VM 120 (`docker_apps`) | One compose app each, image pinned by digest; `seafile` also dumps its MariaDB nightly ([ADR-023](../decisions/ADR-023-seafile-file-sync.md)) |
| `fihnancee` | VM 120 (`docker_apps`, last) | The owner's finance app: checks secrets, image and database first, then the app's own `update.sh`; nightly dump ([ADR-036](../decisions/ADR-036-fihnancee-on-vm-120.md)) |

## Tests

| Test | Runs |
|---|---|
| `roles/*/tests/*.yml` | Render tests (`ansible-playbook` on `localhost`) and promtool rule tests (`*-test.yml`), in CI |
| `ansible/tests/render-scripts.yml` | Renders `homelab-check`, `app-backup`, the off-site script and `seafile-backup`, then `bash -n` and ShellCheck |
| `scripts/test-homelab-check.sh` | Runs the rendered `homelab-check` with stub commands: the result of a passed, failed, crashed, skipped or unreadable check, and the same Discord text and exit code as before B-76 |
| `scripts/test-homelab-access.py` | Part of the test above: the access comparison (B-52) on made-up machines, with new, missing and hostile entries |
| `scripts/test-seafile-scripts.sh` | `seafile-backup` refuses an empty or cut-off dump; `seafile-sign-out` deletes only after a good dump and a yes, and always starts Seafile again (stub commands) |
| `ansible/tests/update-unreachable.yml` | A link that stays down during `update.yml` ends in rescue (snapshot kept), not a silent stop |
| `scripts/test-cm01-guard.sh` | The CM-01 guard reads no variable, so forged extra vars cannot pass a dirty tree |
