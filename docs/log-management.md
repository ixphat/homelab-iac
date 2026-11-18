# Log management

Covers CIS 8.1–8.3 (B-07). One page for where each log lives and how long it is kept. Logs stay on the host that writes them (no central log server, see Gaps). Target: enough history to investigate an incident found at the next quarterly review, i.e. about 90 days where it is cheap.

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

## Gaps

- No central log store: a compromised host can delete its own logs (accepted for a single-operator homelab; central logs planned in [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md), B-23, residual R-035)
- pveproxy access log only 7 days; changing it means editing a PVE-owned logrotate file
- Caddy access logs include query strings, e.g. Immich share-link keys; Caddy redacts the `Authorization` and `Cookie` headers
- Tailnet clients all show as 192.168.1.13 (R-006)
- PCs: Windows/Fedora defaults, not reviewed
