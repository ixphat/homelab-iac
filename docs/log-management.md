# Log management

Covers CIS 8.1–8.3 (B-07). One page for where each log lives and how long it is kept. Logs stay on the host that writes them: Loki runs on CT 116 (E-073), but no host ships to it yet (see Gaps). Target: enough history to investigate an incident found at the next quarterly review, i.e. about 90 days where it is cheap.

## Sources

| Source | Host | Where | Retention | Set by |
|---|---|---|---|---|
| System journal | pve, all CTs, VM 120 | `/var/log/journal` (persistent) | At most 90 days, and size-capped: 10% of the filesystem, max 4 GB (journald default). On a small disk the cap comes first: on 2026-12-27 CT 115 and CT 116 held about a week | `roles/base` (`MaxRetentionSec`); size cap: journald default |
| Caddy access log (client IP, host, path, status) | CT 115 | journald (`journalctl -u caddy`) | As the journal (~390 MB cap on CT 115): about a week on 2026-12-27. The copy in Loki is kept 30 days | `roles/caddy` Caddyfile `log` |
| PVE task log (backups, start/stop, apt) | pve | `/var/log/pve/tasks` | Managed by PVE | Proxmox default |
| PVE web/API access log (GUI logins, API calls) | pve | `/var/log/pveproxy/access.log` | **7 days** (logrotate daily, `rotate 7`) | Proxmox package, not changed (Gaps) |
| PVE auth failures, SSH logins | pve | journald (`pvedaemon`, `sshd`) | As the journal | journald defaults |
| AdGuard Home query log and statistics | CT 119 | `/var/lib/adguardhome/data` | Query log 1 day, statistics 30 days | `roles/adguard` (ADR-017); Pi-hole's logs left with CT 114 (B-85) |
| Docker container logs (Vaultwarden, Immich, Syncthing, ezBookkeeping) | VM 120 | `local` driver, `docker logs` | 20 MB × 5 files per container | `roles/docker` `daemon.json` (driver defaults) |
| Prometheus metrics | CT 116 | Prometheus TSDB | 90 days, or less if the TSDB reaches 8 GB (oldest blocks dropped first; A-10, CT 116 root is 24 GB) | `roles/monitoring` |
| Backups, checks, alerts | pve, VM 120 | journald + Discord + healthchecks.io | As the journal; Discord/healthchecks history in the SaaS | `homelab-check`, `syncthing-check` |

Logs are only readable by root or the service user (journal: root and `adm`; pveproxy: `www-data`, 0640).

Update 2026-11-28 (B-66, A-41, E-155): three statements above are out of date. Line 3 "no host ships to it yet": every CT, pve and VM 120 ship to Loki since 2026-11-23/24 (see Central shipping below). "System journal … no age limit, journald defaults, not changed": `roles/base` sets `MaxRetentionSec=90day` (`journald-retention.conf.j2`, size cap stays the default) on pve, the CTs and VM 120 (E-106, E-113). "Docker container logs … `local` driver": VM 120 uses the `journald` log driver since B-38 (`roles/docker/templates/daemon.json.j2`), so container logs live in its journal and in Loki (E-113).

Update 2026-12-27 (ITGC audit, OP-04-X2): the journal and Caddy rows above now state what the hosts keep. The target of about 90 days is not met on CT 115 and CT 116. No setting changed. The journal text that the 2026-11-28 update quotes is no longer in the table.

## Process

- **Review** quarterly with the risk register: on each host `journalctl --list-boots | head -2` (oldest entry) and `journalctl --disk-usage`; the oldest entry should be at least 90 days old or the cap reached; check the sizes above still hold.
- **Incident**: copy the relevant logs off the host first (they rotate), then follow [incident-response.md](incident-response.md).
- **Change**: a new service writes to journald or Docker logs, so it is covered; anything with its own log file gets a row here.

## Central shipping (B-23 stage 2)

Per [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md). **Deployed 2026-11-23** on CTs 113–118 (E-093, E-104) and pve (E-108); VM 120 and the pveproxy access log too (B-38, E-113). The table above still holds on each host; Loki keeps a 30-day copy. Role `alloy` (services.yml, inventory group `alloy`; a host joins the group when the rollout reaches it):

- **Hosts, in order**: CT 117 (first, on-site session 2026-11-23) → CTs 113–116, 118 → pve (needs its own play in host.yml with become, plus the pveproxy access-log ACL) → VM 120 (Docker log driver `local` → `journald` last, in `roles/docker`)
- **Source**: journald only (`loki.source.journal`, 12 h back-fill on first start). Container logs arrive through journald (VM 120's `journald` log driver since E-113); no docker.sock
- **Labels**: `host` (inventory name), `job="journal"`, `unit`, `identifier`, `level`; `job="relay-test"` holds one test line per real monitoring run (R-035). Never secrets, user names or IPs; those stay in the line
- **Redaction**: query values of `key|token|access_token|id_token|code|state|password|secret|api_key`, `Bearer`/`Basic` credentials and `PVEAPIToken=` become `REDACTED` on the host (`alloy_redact`; `roles/alloy/tests/render.yml` proves each regex captures exactly the secret, run in CI)
- **Transport**: `https://192.168.1.16:3100/loki/api/v1/push`, trusting only Loki's self-signed cert (copied from CT 116 to `/etc/alloy/loki.crt`, no skip-verify). Since R-035's fix (E-170) that address is Alloy's push-only relay on CT 116 (`loki.source.api`, `use_incoming_timestamp = true`, `alloy_push_relay`); Loki itself listens on 127.0.0.1:3100 only, so senders cannot query or delete. Grafana, the blackbox probe and the health check use loopback. Reading logs from a PC: Grafana Explore, or an SSH tunnel to 127.0.0.1:3100 on CT 116
- **Least privilege**: package user `alloy`, groups reduced to `systemd-journal` on every run (the package also adds `adm`; `homelab-check` alerts if alloy on a CT or pve is in any other group); `/etc/alloy` root:alloy 0750, config 0640; systemd drop-in `ProtectSystem=strict`, `NoNewPrivileges`, writes only `/var/lib/alloy`; UI on 127.0.0.1:12345; `--disable-reporting` (no usage stats to Grafana Labs)
- **Firewall**: unchanged; CT 116 already accepts 3100 only from `loki_senders` (pve and every other guest, stage 1). Alloy opens no port, except the relay on CT 116 (3100, the same rule)
- **Pinning**: `alloy_version` 1.21.3-1 from apt.grafana.com (key pinned by sha256), via `/etc/apt/preferences.d/alloy`

## Alert rules (B-23 stage 3)

Stage 3 rules written and tested 2026-11-20, deployed 2026-11-22 (E-094, E-096); PveSshNotFromTailnet and SudoUnexpected have pve input since 2026-11-23 (E-108).

- **Where**: `roles/monitoring/templates/loki-rules.yml.j2` → `/etc/loki/rules/fake/homelab.yml` on CT 116 (root-owned, read-only for loki; `fake` is the tenant when auth is off). Loki's ruler (`loki.yml.j2`) sends to Alertmanager on 127.0.0.1:9093, existing route to Discord
- **Rules** (sketches in [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md#detections)):
  - AutheliaLogin (info, 2026-12-14): any successful login, per user, factor and `remote_ip`, 2 min. Authelia 4.39 logs success only at debug, so CT 118 runs `log.level: debug` and its Alloy drops every other debug line (`alloy_drop` in the inventory); the full debug output stays only in CT 118's journal, where the size cap (10% of its 4 GB disk) may now come before the 90 days; Loki still holds every non-debug line for 30 days. Discord channel Read later, no "is back" message
  - AutheliaLoginFailed (critical since B-134, 2026-12-14): any failed 1FA or 2FA attempt, or an unknown username, per user, factor and `remote_ip`, 2 min; no "is back" message
  - AutheliaLoginFailures (critical): ≥ `monitoring_loki_auth_failures` (5) failed or unknown-user logins in 10 min on host `authelia`, per user or per `remote_ip` (each its own threshold; per user and `remote_ip` together until 2026-12-14)
  - PveSshNotFromTailnet: any sshd `Accepted` on host `pve` from outside 100.64.0.0/10 or Tailscale IPv6 (fd7a:115c:a1e0::/48), 5 min
  - SudoUnexpected: any sudo `COMMAND=` by a host/user pair not in `monitoring_loki_sudo_allowed` (pve and docker: phat), or any failed sudo on any host, 5 min
  - PolkaLanDrop (ADR-034): a container on VM 124 tried a private address or IPv6, per target, 5 min. Kernel lines only. Discord without an "is back" message; [what to do](runbooks/alert-help.md#polka-tried-to-get-into-your-home-network)
  - HermesRestarting (ADR-028 A19): 5 or more `Starting Hermes Gateway` lines in VM 122's `agent.log`, 10 min
  - DiskProblem (B-128): smartd on pve logged a critical line, or an info line that a disk is gone or does not answer, 2 h. `monitoring_loki_smartd` maps smartd's lines to plain words; what smartd checks is `/etc/smartd.conf` in `host.yml`. A line from a boot at which Loki was not ready can get lost; `homelab-check` still reports a stopped smartd at 08:00. Discord without an "is back" message; [runbook](runbooks/disk-alert.md)
  - TrapTouched (ADR-031): a new connection to a trap port on VM 120 or VM 122, per source address and port, 25 min. nftables writes one line per address and port in 10 min. The line holds the visitor's IP and MAC address, never a password. Discord without an "is back" message; [what to do](incident-response.md#trap-port-touched)
  - SecurityUpdateFailed (B-77): a `security update run FAILED` line from `upgrade-result` (roles/base, after every `apt-daily-upgrade` run) on any host, 1 h
  - SecurityUpdateMissing (B-77): no `security update run ok` line from an Alloy host for 26 h, held 24 h (one missed day stays quiet); `tests/security-update-test.yml` (promtool, CI) proves the timing
  - AuthentikLogin (info), AuthentikLoginFailed (critical), AuthentikAccountChanged (info), AuthentikSettingsChanged (warning), ADR-033: from the events that authentik writes in its container log, per person and address, 2 to 5 min. An unknown passkey writes no line. The log holds what was typed in the name field. The secret part of a one-time link is cut out before the line leaves the machine. No "is back" message; [what to do](runbooks/authentik.md#a-login-or-change-that-was-not-you)
  - AuthentikNightMissing (ADR-033): no `night ok` line of `authentik-nightly` for 26 h, held 24 h
- **Test**: `roles/monitoring/tests/loki-rules.yml` (CI) renders the rules and proves each regex against lines that must and must not fire. CI then runs `lokitool rules lint` (Loki 3.7.10, checksum pinned) on the rendered file, which parses the LogQL as Loki does; it does not query any logs, so after deploy still check `journalctl -u loki` on CT 116 for rule errors, then run each safe trigger from ADR-004 and confirm the line in Grafana Explore against a real one first
- **Known limits**: an unknown Authelia user logs two lines per attempt; since 2026-12-14 the rules drop the one with an empty user (`user != ""`), so it counts once. AutheliaLoginFailures per IP mostly means 192.168.1.13 (every tailnet client, R-006), so with one user it usually fires together with per user (one message, two lines); per IP matters for unknown-username spraying from the LAN. Rule time is the evaluation time: the three Authelia rules run in their own group every 15 s (the others every 1 min), so Discord gets a login or a failure about 30–50 s after the line, repeated failures (critical, default route) about 35–50 s (about 1–2 min before 2026-12-14 evening, E-207); the exact time is in Loki. VM 120 has input since 2026-11-23 (E-113)
- **Rate limit**: journald's default (10,000 lines per 30 s per unit) also applies to `docker.service`, so a burst from one container (Immich imports) can drop lines in the journal and in Loki; journald logs `Suppressed N messages` when it does. Accepted as R-048 (E-113), not tuned. Hermes's two streams have their own limit in Alloy (`alloy_limit`, ADR-028 A28)

- Every server ships to the central store since 2026-11-23 (VM 120 last, B-38, E-113), but Loki and its vzdump copy sit on the same pve host (residual R-035)
- pveproxy access log only 7 days on pve, shipped to Loki (30 days) since 2026-11-23 (B-38, E-113; Alloy file source `alloy_files`, read by ACL); changing its 7 days means editing a PVE-owned logrotate file
- Caddy access logs keep query names but hide their values, also in `Referer` (B-34, since 2026-11-23, E-107); Caddy redacts the `Authorization` and `Cookie` headers
- Tailnet clients all show as 192.168.1.13 (R-006)
- PCs: Windows/Fedora defaults, not reviewed
