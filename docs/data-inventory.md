# Data inventory (CIS 3.2)

Every place homelab data is stored, with its class from [data-management.md](data-management.md). Built from the repo on 2026-11-21; paths and settings are proven by `file:line`. **unverified** = not provable from the repo (host default, set by hand, or off-repo); it is checked at the next home visit or admin PC session, not assumed. Owner of every store: Phat. Review: quarterly, and in the same commit as any new volume, app or log file.

Encryption at rest on the servers: none. pve's system disk (local-lvm: every CT and VM 120's disk) and the data disk `/mnt/data1tb` (plain ext4, `ansible/host.yml:139-149`) are not encrypted ([data-disposal.md](data-disposal.md)). So "no" below means "plain on an unencrypted disk" unless the app encrypts itself. Both admin PCs are encrypted (BitLocker E-071, LUKS2 E-050/E-070).

Backup columns: **local** = on pve or an admin PC that can be at home (the ExpertBook travels with the owner, so it counts as local); **off-site** = outside the house. Off-site today: git, and the Syncthing copies of camellia and the app backups on the Fedora PC (E-120); no vzdump is off-site (R-009; restic to the Fedora PC is B-29, not built). Since 2026-11-27 the same camellia and app-backup data also goes daily to Backblaze B2 (ADR-012, restore proven E-142), independent of the Fedora PC.

## Application data

| Store | Class | Host and path (proof) | At rest | Backup local / off-site | Retention (proof) |
|---|---|---|---|---|---|
| Vaultwarden DB, attachments, `rsa_key*` | Secret | VM 120 `/opt/vaultwarden/data` (`ansible/roles/vaultwarden/defaults/main.yml:3`, `roles/vaultwarden/templates/compose.yml.j2:9`) | Vault items end-to-end encrypted with each master password; DB metadata and `rsa_key.pem` plain (R-017) | App backup 02:30 (`roles/vaultwarden/tasks/main.yml:42-43`) + vzdump; Syncthing `backups` → PCs / Fedora PC (E-120) | Live: kept. On the VM: 14 days (`ansible/inventory.yml:61`, `roles/docker/templates/app-backup.sh.j2:27`); PCs: all (ignoreDelete, R-016) |
| ezBookkeeping DB + `storage/` (transaction pictures) | Personal | VM 120 `/opt/ezbookkeeping/data`, `/storage` (`roles/ezbookkeeping/defaults/main.yml:3`, `templates/compose.yml.j2:10-11`) | no | App backup 02:35 (`roles/ezbookkeeping/tasks/main.yml:75`) + vzdump; Syncthing → PCs / none | Live: kept. VM 14 days, PCs all (as above) |
| Immich **family** library (static) | Personal | pve `/mnt/data1tb/immich-family` (`ansible/group_vars/all/main.yml:64`), in the VM at `/mnt/immich-family` (`roles/immich/templates/compose.yml.j2:10`) | no | Offline hard copy (**unverified**: [backup-policy.md](backup-policy.md) only); not in vzdump (virtiofs) / none | Kept, no end date |
| Immich **camellia** library (grows) | Personal | pve `/mnt/data1tb/immich-camellia` (`group_vars/all/main.yml:65`), same mount | no | Syncthing (`roles/syncthing/templates/compose.yml.j2:13`) → PCs; not in vzdump / Fedora PC (E-120) | Kept. PCs: ignoreDelete + staggered versioning up to 365 days (set by hand on the PCs, **unverified**) |
| Immich Postgres (×2: faces, places, metadata, accounts) | Personal | VM 120 `/opt/immich-<name>/postgres` (`roles/immich/templates/compose.yml.j2:50`) | no | vzdump; Immich DB dumps into `<library>/backups` (checked < 2 days by `ansible/host.yml:330-334`), camellia's go to the PCs / camellia's on the Fedora PC (E-120), family's none | Dumps: last 14, daily 02:00 = Immich v3.4.1's documented default; written out as `backup.database` (`roles/immich/templates/immich-config.json.j2:22`): **set in repo, not deployed** (B-33, flag `retention_enforce` off, `ansible/group_vars/all/main.yml:16`). **Deployed 2026-11-23** (E-113) |
| App backups (Vaultwarden + ezBookkeeping copies) | Secret | VM 120 `/opt/backups` (`ansible/inventory.yml:60`) | no | Syncthing → PCs (`roles/syncthing/templates/compose.yml.j2:14`) / Fedora PC (E-120) | 14 days on the VM (`inventory.yml:61`); PCs all |
| Syncthing config, index DB, device key, GUI hash | Secret | VM 120 `/opt/syncthing/data` (`roles/syncthing/defaults/main.yml:3`, `templates/compose.yml.j2:12`) | no | vzdump / none | n/a (state) |
| Homepage | — (no data) | VM 120 `/opt/homepage`: config from Ansible, no state (`roles/homepage/defaults/main.yml:3`) | — | — | — |
| Authelia DB (2FA registrations, bans, login history) | Secret | CT 118 `/var/lib/authelia/db.sqlite3` (`roles/authelia/templates/configuration.yml.j2:68`) | TOTP secrets encrypted with `storage_key`; login history plain | vzdump only / none | Login history: **no retention setting in Authelia 4.39.28** (its storage config has only the SQLite path, SQL options and `encryption_key`: `internal/configuration/schema/storage.go` and the storage docs at tag v4.39.28); not supported, kept until the DB is reset (**unverified** whether Authelia prunes it internally) |
| Authelia secrets, OIDC signing key, 2FA notification file | Secret | CT 118 `/etc/authelia/secrets` (`roles/authelia/tasks/main.yml:64-69`), `/etc/authelia/oidc.key`, `/var/lib/authelia/notification.txt` (`configuration.yml.j2:104`) | no (0440 root:authelia) | vzdump; secrets also in ansible-vault / none | Until rotated |
| Caddy ACME account and `*.ixphat.xyz` private key; Cloudflare token | Secret | CT 115, Caddy's default data dir (path not set in repo, **unverified**) | no | vzdump / none | Cert renewed by Caddy (ACME default) |
| Pi-hole query database (every name the owner's devices look up) | Personal | CT 114 `/etc/pihole/pihole-FTL.db` ([log-management.md](log-management.md)) | no | vzdump / none | 91 days today (Pi-hole default). Owner decision 2026-11-21: **30 days** (`database.maxDBdays`, `roles/pihole/defaults/main.yml:19`): **set in repo, not deployed** (B-33, flag `retention_enforce` off, `ansible/group_vars/all/main.yml:16`). **Deployed 2026-11-23** (E-106) |
| Gatus history | Internal | CT 117 `/var/lib/gatus/data.db` (`roles/gatus/templates/config.yaml.j2:4`) | no | vzdump / none | Gatus default, **not set in repo** |
| Grafana DB (users, service-account token hashes, OIDC link) | Secret | CT 116, package default `/var/lib/grafana` (**unverified**) | no | vzdump / none | n/a (state) |

## Logs and metrics

| Store | Class | Host and path (proof) | At rest | Backup | Retention (proof) |
|---|---|---|---|---|---|
| System journals (SSH logins with IPs, sudo, service output) | Personal | pve, every CT, VM 120: `/var/log/journal` | no | vzdump (guests) / none | Today: journald default size cap (10% of the fs, max 4 GB), no age limit, so low-volume CTs can keep far more than 90 days. Planned: `MaxRetentionSec=90day`, size cap unchanged (`roles/base/templates/journald-retention.conf.j2:3`, pve via `ansible/host.yml:84-87`): **set in repo, not deployed** (B-33, flag `retention_enforce` off, `ansible/group_vars/all/main.yml:16`). **Deployed 2026-11-23** on pve and CTs 113–118 (E-106); VM 120 still on the default. VM 120 too since 2026-11-23 (E-113) |
| Caddy access log (client IP, host, path, **query strings** incl. Immich share-link keys) | Personal | CT 115 journald (`roles/caddy/templates/Caddyfile.j2:24-31`) | no | vzdump / none | As the journal (90 days once B-33 is deployed); query values stripped by B-34 (deployed 2026-11-23 15:50, E-107; earlier lines keep full query strings until they age out) |
| Docker container logs | Personal | VM 120, `local` driver (`roles/docker/templates/daemon.json.j2:2`) | no | vzdump / none | 20 MB × 5 per container = the `local` driver's default today; written out as `log-opts` (`daemon.json.j2:4-5`): **set in repo, not deployed** (B-33, flag `retention_enforce` off, `ansible/group_vars/all/main.yml:16`). B-38(1), written 2026-11-23, not deployed: VM 120 in group `alloy` switches to the `journald` driver, so container logs follow the journal's 90 days and get a 30-day copy in Loki (redacted on the host). **Deployed 2026-11-23** (E-113): `journald` driver, container logs follow the journal (90 days) and ship to Loki (30 days) |
| pveproxy access log | Personal | pve `/var/log/pveproxy/access.log` | no | none (host, not in vzdump) | 7 days, Proxmox's logrotate, not changed ([log-management.md](log-management.md)) |
| Loki (central logs; senders pve and CTs 113–118, E-104, E-108) | Personal | CT 116 `/var/lib/loki` (`roles/monitoring/templates/loki.yml.j2:16`) | no; in transit pinned TLS | vzdump / none | 30 days (`loki.yml.j2:51`) |
| Caddy access log in Loki (client IP, host, path, query **names** with values `REDACTED`, `Referer` redacted the same way, request headers with `Cookie`/`Authorization` hidden) | Personal | CT 116 `/var/lib/loki`, stream `{host="caddy"}`, shipped by Alloy on CT 115 over pinned TLS (E-104) | no; in transit pinned TLS | vzdump / none | 30 days (`roles/monitoring/templates/loki.yml.j2:51`). Control: B-34 filter at the source (`roles/caddy/templates/Caddyfile.j2:26-31`, E-107), Alloy's redact stages as a second layer (`roles/alloy/templates/config.alloy.j2:32-41`). Lines shipped before 2026-11-23 15:50 keep full query strings until Loki drops them (by 2026-12-23) |
| Prometheus TSDB | Internal | CT 116, Debian default path (**unverified**) | no | vzdump (R-014) / none | 90 days (`roles/monitoring/tasks/main.yml:14`) |
| Alertmanager silences and notification log | Internal | CT 116, Debian default path (**unverified**) | no | vzdump / none | Alertmanager default, **not set in repo** |

## Infrastructure and backups

| Store | Class | Host and path (proof) | At rest | Backup | Retention (proof) |
|---|---|---|---|---|---|
| vzdump archives (every guest; contain all the VM 120 and CT stores above) | Secret | pve `/mnt/data1tb/pve-backup` (`ansible/group_vars/all/main.yml:17`, job at `:20-24`) | **no** (zstd only) | They are the backup; none off-site until B-29 | keep-daily 7, weekly 4, monthly 3 (`group_vars/all/main.yml:23`); 4 cold archives outside the prune (R-013) |
| Off-site restic repository | Secret (ciphertext) | Fedora PC rest-server (`admin-pc/fedora/rest-server`), push job `ansible/host.yml:464-551`, off by default (B-29) | restic AES-256 + LUKS2 | — | **Not built**; 4 weekly + 3 monthly, pruned by the owner on the Fedora PC (`restic forget --keep-weekly 4 --keep-monthly 3 --prune`, [ADR-006](decisions/ADR-006-offsite-backup.md) update 2026-11-21; runbook B29.11) |
| Off-site restic repository, Backblaze B2 (third-party processor, R-054) | Secret (ciphertext) | Private B2 bucket (name and region in vault: `vault_offsite_backup_repository`); written daily by VM 120 (`ansible/roles/offsite_backup`, [ADR-012](decisions/ADR-012-offsite-backup-b2.md)): `/opt/backups` + camellia without `thumbs/`, `encoded-video/` | restic AES-256 (password in Vaultwarden + paper) + SSE-B2 | — (it is the off-site copy; local copies on VM 120 and the PCs) | `forget --keep-daily 7 --keep-weekly 4 --keep-monthly 6`, pruned weekly (`roles/offsite_backup/defaults/main.yml`); B2 keeps prior versions 30 days (bucket lifecycle, set by hand by the owner, E-142). Deployed 2026-11-27, first restore proven (E-142). Since 2026-11-28 VM 120's key is files-only, without `deleteFiles`: it can hide files but not remove prior versions or change the lifecycle (B-56, E-147) |
| Offline restic repository, USB drive (ADR-013) | Secret (ciphertext) | `restic-homelab` on the owner's 32 GB USB flash drive, unplugged; filled monthly from B2 by `scripts/usb-offline-copy.sh` on the ExpertBook | LUKS2 (passphrase in main Vaultwarden + paper) + restic AES-256 (own password, Vaultwarden `ops` + paper) | — (it is the offline copy of the B2 repo) | Every snapshot copied from B2 is kept (no `forget`); first copy 2026-11-27, restore match (E-143) |
| OpenTofu state | Secret | `terraform/terraform.tfstate` in git | AES-GCM with the state passphrase (`terraform/versions.tf:12-24`) | GitHub + both PC clones (off-site) | Git history: forever |
| Ansible vault | Secret | `ansible/group_vars/all/vault.yml` in git | ansible-vault AES-256 (file starts with `$ANSIBLE_VAULT`, checked before each commit) | GitHub + both PCs (off-site) | Git history: forever (old values stay under the old password) |
| Repo, everything else (code, docs, evidence) | Internal | GitHub (private) + both PCs | PCs encrypted | GitHub (off-site) | Forever (evidence is append-only) |
| CI logs and artifacts | Internal | GitHub Actions; `caddy` build artifact (`.github/workflows/security.yml:127`) | GitHub | — | Artifact 30 days (`security.yml:127`); run logs: GitHub default (**unverified**) |
| Alert messages (Discord, healthchecks.io, ntfy) | Internal | SaaS | SaaS | — | Provider default (**unverified**); must not carry Secret or Personal content |

## Admin PCs (homelab data only)

The owner's other files on the PCs are outside the homelab scope. Homelab data on them:

| Store | Class | Where (proof) | At rest | Retention |
|---|---|---|---|---|
| Syncthing receive copies: camellia, `backups` (Vaultwarden + ezBookkeeping) | Secret | ExpertBook (path in [backup-policy.md](backup-policy.md)); Fedora PC `~/homelab-sync` (receiver since 2026-11-24, E-120; off-site) | BitLocker (E-071), LUKS2 (E-050, E-070) | All (ignoreDelete) + versions up to 365 days; Fedora PC: set by `scripts/syncthing-receiver.sh`, verified (E-120, E-124); ExpertBook: set by hand, **unverified**; R-016 |
| rbw local cache (`ops` account, ten `homelab-*` items) | Secret | Both PCs ([runbooks/rbw.md](runbooks/rbw.md)) | Encrypted with the `ops` master password + disk encryption | Until the items are rotated |
| SSH private keys (one per PC) | Secret | Both PCs, `~/.ssh` (not read by the agent) | Passphrase + disk encryption | Until rotated |
| Repo clones (with the encrypted vault and state) | Secret | Both PCs, `~/homelab-iac` | Disk encryption | Same as git |

## Paper

| Store | Class | Where | Retention |
|---|---|---|---|
| Key sheet (sections A–E) | Secret | Physical; location deliberately not recorded | Current version only; the old one is cross-cut shredded ([data-disposal.md](data-disposal.md)) |

## Findings

Opened 2026-11-21 after owner review: B-33, B-34, B-35, R-043, R-044.

1. **Server disks not encrypted at rest.** pve's system disk (VM 120: Vaultwarden, ezBookkeeping, Immich Postgres; every CT's secrets) and `/mnt/data1tb` (photos, every vzdump) are plain. A stolen pve or data disk exposes Secret and Personal data, incl. `rsa_key.pem` (R-017 covers this only for the PCs). Accepted as [R-043](risk-register.md#r-043).
2. **Log retention not set in the repo.** journald (every host) has no age limit, Pi-hole keeps 91 days by default, Docker and Alertmanager use defaults. Retention works, but by default, not as code. → B-33: repo part written 2026-11-21 behind `retention_enforce` (off); host part at the ADR-008/B-34 home visit. Alertmanager stays on its default (Internal data, not in B-33). CIS 3.4 is 🟡 until deployed. 2026-11-23: deployed on pve and CTs 113–118, Pi-hole 30 days (E-106); VM 120 left. VM 120 deployed 2026-11-23 and the flag set in group_vars (E-113): done.
3. **Secrets and browsing history in logs.** The Caddy access log keeps full query strings (Immich share-link keys); the Pi-hole DB is the owner's full browsing history for 91 days. → B-34 (Caddy log filter, same home visit as the ADR-008 rollout); the Pi-hole period is decided in B-33. 2026-11-23: B-34 deployed alone, before ADR-008 (E-107); Pi-hole at 30 days (E-106).
4. **App retention left to app defaults.** Immich DB dumps and Authelia login history are kept per the app's defaults, which the repo does not state. → B-33: Immich's default written out (no behaviour change); Authelia has no setting (not supported, see its row).
5. ~~**Off-site prune policy not defined** (ADR-006). Proposal: decide it inside B-29 (no new ID).~~ **Withdrawn 2026-11-21**: wrong, [ADR-006](decisions/ADR-006-offsite-backup.md) (update 2026-11-21) already sets 4 weekly + 3 monthly.
6. **PC-side Syncthing settings unverified** (receive-only, ignoreDelete, 365-day versioning). Proposal: record them as evidence at the admin PC session (B-02 run), no new ID.
