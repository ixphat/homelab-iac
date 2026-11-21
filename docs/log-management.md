# Log management

Covers CIS 8.1–8.3 (B-07). One page for where each log lives and how long it is kept. Logs stay on the host that writes them: Loki runs on CT 116 (E-073), but no host ships to it yet (see Gaps). Target: enough history to investigate an incident found at the next quarterly review, i.e. about 90 days where it is cheap.

## Sources

| Source | Host | Where | Retention | Set by |
|---|---|---|---|---|
| System journal | pve, all CTs, VM 120 | `/var/log/journal` (persistent) | Size-capped: 10% of the filesystem, max 4 GB (journald default); no age limit. About 80 days on VM 120 at ~50 MB/day, longer elsewhere | journald defaults, not changed |
| Caddy access log (client IP, host, path, status) | CT 115 | journald (`journalctl -u caddy`) | As the journal (~390 MB cap on CT 115) | `roles/caddy` Caddyfile `log` |
| PVE task log (backups, start/stop, apt) | pve | `/var/log/pve/tasks` | Managed by PVE | Proxmox default |
| PVE web/API access log (GUI logins, API calls) | pve | `/var/log/pveproxy/access.log` | **7 days** (logrotate daily, `rotate 7`) | Proxmox package, not changed (Gaps) |
| PVE auth failures, SSH logins | pve | journald (`pvedaemon`, `sshd`) | As the journal | journald defaults |
| Pi-hole queries | CT 114 | `/etc/pihole/pihole-FTL.db` | 91 days (`database.maxDBdays`) | Pi-hole default |
| Pi-hole raw log | CT 114 | `/var/log/pihole/pihole.log` | 5 days (logrotate) | Pi-hole default |
| Docker container logs (Vaultwarden, Immich, Syncthing, ezBookkeeping) | VM 120 | `local` driver, `docker logs` | 20 MB × 5 files per container | `roles/docker` `daemon.json` (driver defaults) |
| Prometheus metrics | CT 116 | Prometheus TSDB | 90 days | `roles/monitoring` |
| Backups, checks, alerts | pve, VM 120 | journald + Discord + healthchecks.io | As the journal; Discord/healthchecks history in the SaaS | `homelab-check`, `syncthing-check` |

Logs are only readable by root or the service user (journal: root and `adm`; pveproxy: `www-data`, 0640).

## Process

- **Review** quarterly with the risk register: on each host `journalctl --list-boots | head -2` (oldest entry) and `journalctl --disk-usage`; the oldest entry should be at least 90 days old or the cap reached; check the sizes above still hold.
- **Incident**: copy the relevant logs off the host first (they rotate), then follow [incident-response.md](incident-response.md).
- **Change**: a new service writes to journald or Docker logs, so it is covered; anything with its own log file gets a row here.

## Central shipping (B-23 stage 2)

Planned per [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md); not deployed yet, so the table above still holds. Role `alloy` (services.yml, inventory group `alloy`; a host joins the group when the rollout reaches it):

- **Hosts, in order**: CT 117 (first, home visit 2026-11-23) → CTs 113–116, 118 → pve (needs its own play in host.yml with become, plus the pveproxy access-log ACL) → VM 120 (Docker log driver `local` → `journald` last, in `roles/docker`)
- **Source**: journald only (`loki.source.journal`, 12 h back-fill on first start). Container logs arrive through journald once VM 120's log driver changes; no docker.sock
- **Labels**: `host` (inventory name), `job="journal"`, `unit`, `identifier`, `level`. Never secrets, user names or IPs; those stay in the line
- **Redaction**: query values of `key|token|access_token|id_token|code|state|password|secret|api_key`, `Bearer`/`Basic` credentials and `PVEAPIToken=` become `REDACTED` on the host (`alloy_redact`; `roles/alloy/tests/render.yml` proves each regex captures exactly the secret, run in CI)
- **Transport**: `https://192.168.1.16:3100/loki/api/v1/push`, trusting only Loki's self-signed cert (copied from CT 116 to `/etc/alloy/loki.crt`, no skip-verify)
- **Least privilege**: package user `alloy`, groups reduced to `systemd-journal` on every run (the package also adds `adm`; `homelab-check` alerts if alloy on a CT or pve is in any other group); `/etc/alloy` root:alloy 0750, config 0640; systemd drop-in `ProtectSystem=strict`, `NoNewPrivileges`, writes only `/var/lib/alloy`; UI on 127.0.0.1:12345; `--disable-reporting` (no usage stats to Grafana Labs)
- **Firewall**: unchanged; CT 116 already accepts 3100 only from `loki_senders` (pve and every other guest, stage 1). Alloy opens no port
- **Pinning**: `alloy_version` 1.21.3-1 from apt.grafana.com (key pinned by sha256), via `/etc/apt/preferences.d/alloy`

## Alert rules (B-23 stage 3)

Stage 3 rules written and tested 2026-11-20, not deployed; deploy after senders exist (CT 117 first; PveSshNotFromTailnet and SudoUnexpected only fire once pve ships logs).

- **Where**: `roles/monitoring/templates/loki-rules.yml.j2` → `/etc/loki/rules/fake/homelab.yml` on CT 116 (root-owned, read-only for loki; `fake` is the tenant when auth is off). Loki's ruler (`loki.yml.j2`) sends to Alertmanager on 127.0.0.1:9093, existing route to Discord
- **Rules** (sketches in [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md#detections)):
  - AutheliaLoginFailures: ≥ `monitoring_loki_auth_failures` (5) failed or unknown-user logins per user and `remote_ip` in 10 min on host `authelia`
  - PveSshNotFromTailnet: any sshd `Accepted` on host `pve` from outside 100.64.0.0/10 or Tailscale IPv6 (fd7a:115c:a1e0::/48), 5 min
  - SudoUnexpected: any sudo `COMMAND=` by a host/user pair not in `monitoring_loki_sudo_allowed` (pve and docker: phat), or any failed sudo on any host, 5 min
- **Test**: `roles/monitoring/tests/loki-rules.yml` (CI) renders the rules and proves each regex against lines that must and must not fire. CI then runs `lokitool rules lint` (Loki 3.7.10, checksum pinned) on the rendered file, which parses the LogQL as Loki does; it does not query any logs, so after deploy still check `journalctl -u loki` on CT 116 for rule errors, then run each safe trigger from ADR-004 and confirm the line in Grafana Explore against a real one first
- **Known limits**: an unknown Authelia user may log two lines per attempt (counts double); no VM checks until VM 120 ships logs

- No host ships to the central store yet: a compromised host can delete its own logs (accepted for a single-operator homelab; central logs planned in [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md), B-23, residual R-035)
- pveproxy access log only 7 days; changing it means editing a PVE-owned logrotate file
- Caddy access logs include query strings, e.g. Immich share-link keys; Caddy redacts the `Authorization` and `Cookie` headers
- Tailnet clients all show as 192.168.1.13 (R-006)
- PCs: Windows/Fedora defaults, not reviewed
