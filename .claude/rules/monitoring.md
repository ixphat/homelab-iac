---
paths:
  - "ansible/roles/monitoring/**"
  - "ansible/roles/alloy/**"
  - "ansible/roles/node_exporter/**"
  - "ansible/roles/gatus/**"
  - "scripts/build-gatus.sh"
  - "terraform/{monitoring,gatus}.tf"
---

# Monitoring CT 116, logs, status page CT 117

Human doc: [log-management](../../docs/log-management.md), [ADR-004](../../docs/decisions/ADR-004-central-logs-loki-alloy.md), [inventory](../../docs/inventories/asset-inventory.md)

- Prometheus (Debian pkg, 127.0.0.1:9090, 90 days or 8 GB), pve-exporter (pip venv, pinned, 127.0.0.1:9221), blackbox + Alertmanager (Debian, localhost only, cluster port off), Grafana (apt.grafana.com, pinned via /etc/apt/preferences.d, grafana.ixphat.xyz). UIs other than Grafana only via SSH tunnel.
- pve-exporter: token prometheus@pve!exporter (PVEAuditor on /, privsep; host.yml creates it, secret in vault), TLS verified against pve-root-ca.pem in roles/monitoring/files.
- node_exporter (Debian pkg) only on pve, VM 120 and VM 122; systemd IPAddressAllow limits it to .16. Debian's build hides /mnt and /media, so the role sets the exclude list without mnt.
- IPAddressAllow does nothing in an unprivileged LXC: CT 116 uses roles/firewall (default drop, 3000 only from Caddy).
- Uptime: every `caddy_proxies` site over HTTPS (optional `probe:` path) and AdGuard DNS (blackbox `dns_local`: first proxy name must resolve to Caddy, job `blackbox-dns`, label `host`; ADR-017). Prometheus alerts (files/rules.yml, Alertmanager → Discord): SiteDown, DnsDown, GuestDown, TargetDown (5 min), LokiNotReady (20 min), CertExpiringSoon (<14 days), JobFailed, AuthFailures, AuthBanned, RootDiskFull (CT and pve root >85%, 15 min; VM 120 `/` is syncthing-check's); Watchdog goes to healthchecks.io only, DiscordNotifyFailing to the Watchdog check's /fail (A-08). Unit tests: tests/rules-test.yml (promtool, CI). Data disk/backup/sync alerts stay in homelab-check/syncthing-check.
- Loki 3.7.10 (apt, pinned, ADR-004, B-23): plain HTTP on 127.0.0.1:3100 only (R-035); senders push to Alloy's push-only relay on .16:3100 (`alloy_push_relay`, TLS with a pinned self-signed cert made on CT 116, no query API); reference copy `roles/monitoring/files/loki-tls.crt` (not deployed): `curl --cacert` it, never `-k`. Reading logs: Grafana, or an SSH tunnel to CT 116. 30 days, push only from pve and guests; Grafana datasource provisioned. Ruler alerts (templates/loki-rules.yml.j2, tested in CI incl. `lokitool rules lint`): AutheliaLogin (info), AutheliaLoginFailed (warning), AutheliaLoginFailures (critical; info/warning go to receiver `discord-events`, no "Back to normal"; success lines need CT 118's debug level + `alloy_drop`), PveSshNotFromTailnet, LogsMissing (no logs from an `alloy` host for 1 h; each sends a `log-heartbeat` line every 15 min, roles/alloy), SudoUnexpected, HermesUnauthorizedUser, HermesLanDrop and HermesRestarting (ADR-028, VM 122), GithubSetRefreshFailed (R-065, CT 121 has no node_exporter), DiskProblem (B-128, smartd on pve, words in `monitoring_loki_smartd`, receiver `discord-events`), SecurityUpdateFailed and SecurityUpdateMissing (B-77, `upgrade-result` verdict lines; timing in tests/security-update-test.yml).
- Alloy (group `alloy`, all 10 servers; pve via host.yml): journald → Loki with redaction; user alloy only in systemd-journal (homelab-check flags drift).
- Dashboards and datasource provisioned from roles/monitoring/files/dashboards, one directory per Grafana folder (Overview = home, Hosts, Sites, Logs, Monitoring; UI edits can't be saved). Community JSON (Hosts/) is pinned in files/dashboards-upstream/manifest.json (revision, sha256, exact patches); `scripts/dashboards.py --check` (CI) verifies, `--fetch` re-downloads (E-169). Grafana admin password from vault applies only on first start; later `grafana cli admin reset-admin-password`.
- Grafana login via Authelia OIDC (generic_oauth, client secret in vault), role Editor for group admins (Explore needs Editor in OSS), strict: no admins group = no login; local `admin` is break-glass only (Vaultwarden), its login off unless `-e monitoring_grafana_password_login=true` (R-023).
- Discord alerts use the owner-approved v3 look; preview in Discord before changing it.
- Gatus (CT 117, status.ixphat.xyz, LAN/tailnet only): built from source on the controller (R-031), no package or release binary. Update: bump tag in roles/gatus/defaults + commit, `scripts/build-gatus.sh` twice (hashes must match), hash into `gatus_sha256`, update.yml; Ansible refuses any other binary. Config from `caddy_proxies` + inventory (sites, AdGuard DNS, pings incl. pve LAN IP), SQLite, no alerts (Alertmanager only); branding: logo and favicon are Authelia's `asset_path` files (Gatus serves only built-in files; broken images when auth.* is down or the client is not in `caddy_auth_sources`, accepted as cosmetic), dark and light CSS in templates/custom.css; user gatus, ping only for its group (sysctl), 8080 only from Caddy.
