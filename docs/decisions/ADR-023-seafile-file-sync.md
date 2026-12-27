# ADR-023: Seafile Community Edition as the general file sync and share service beside Syncthing

- Status: accepted (owner, 2026-12-13, round part 62); built and deployed 2026-12-13, parallel run. Implementation is B-102
- Update 2026-12-13 (round part 64): built in B-102 ([E-201](../evidence-log.md)); `NON_ROOT=false`, because `NON_ROOT=true` crash-looped on the fresh install (owner's fallback decided in advance)
- Update 2026-12-27 (B-140): the desktop client is not a backup, because a file deleted on the server is also deleted on the PC; the one-way copies of Syncthing stay. Before `roles/syncthing` is ever removed, move what else lives in it: the failed-job message, the daily disk check of VM 120 and the Discord sender
- Date: 2026-12-13
- Supersedes: [ADR-022](ADR-022-opencloud-file-sync.md) (OpenCloud, blocked on its image channel)
- Related: `roles/syncthing`, `roles/docker`, `roles/offsite_backup`, Authelia (ADR-010), ADR-009, ADR-012, R-008, R-009, CIS 3.3, 4.1, 11.2

## Context

- Same need as ADR-022: one place for everyday files, reachable from the PCs, phone and iPad, with a web UI, version history and the same login as the other apps. Syncthing on VM 120 keeps its two send-only backup folders, `camellia` and `backups` (R-009, ADR-012); it has no web view, no sharing and no central login.
- ADR-022 (OpenCloud) is blocked: its Production images need a subscription from April 2027, and the free Rolling channel ships about every 3 weeks, against ADR-009's image-age rule and the monthly owner-run deploy cycle.
- Owner decision 2026-12-13: Seafile Community Edition (CE) instead. Nextcloud is ruled out by the owner.
- Single user, tailnet only (CLAUDE.md, R-032): "share" means between the owner's own devices, not links for other people.

## Decision

Run Seafile CE as one more compose app on VM 120, beside Syncthing, then use it for general files. Syncthing keeps `camellia`, `backups` and any offline multi-device folder such as a notes vault.

### Facts checked 2026-12-13

| Topic | Finding | Source |
|---|---|---|
| Stable release | 13.0 is the stable CE line: 13.0.32 (2026-12-04); 14.0 is beta (14.0.12 beta, 2026-12-10) | [CE changelog](https://plus.seafile.com/wiki/publish/seafile-wiki/5L80/), Docker Hub [seafileltd/seafile-mc](https://hub.docker.com/r/seafileltd/seafile-mc/tags) (tags `13.0.32`, `13.0-latest`, `14.0.12`) |
| Cadence | One major a year (12.0 stable 2025-01, 13.0 stable 2025-10, 14.0 beta since 2026-10); 13.0 patch releases about monthly (7 listed in the changelog from 13.0.24 on 2026-06-09 to 13.0.32 on 2026-12-04; 13.0.26 and 13.0.27 not listed; gaps of 2 days to 10 weeks); release lifetimes in Seafile's release table (linked from the changelog, not read) | [CE changelog](https://plus.seafile.com/wiki/publish/seafile-wiki/5L80/) |
| Licences | Server core (`seafile-server`, C and Go) AGPL-3.0 with an OpenSSL exception; web UI (`seahub`, Python/Django) Apache-2.0; sync daemon (`seafile`) GPL-2.0 with an OpenSSL exception; desktop GUI (`seafile-client`) and iOS app Apache-2.0; Android app licence not checked. Used unmodified, nothing redistributed from this repo | `LICENSE` files of [seafile-server](https://github.com/haiwen/seafile-server), [seahub](https://github.com/haiwen/seahub), [seafile](https://github.com/haiwen/seafile), [seafile-client](https://github.com/haiwen/seafile-client), [seafile-iOS](https://github.com/haiwen/seafile-iOS) |
| Components | `seaf-server` (C), Go file server (`seafile-server/fileserver`, `ENABLE_GO_FILESERVER=true` by default), Seahub web UI (Python), all in the one image `seafileltd/seafile-mc` behind its own nginx on port 80 | [compose 13.0](https://manual.seafile.com/13.0/repo/docker/ce/seafile-server.yml), [fileserver go.mod](https://github.com/haiwen/seafile-server/blob/master/fileserver/go.mod) |
| Official compose | `seafile-server.yml` (services `db` MariaDB 10.11, `redis`, `seafile`) plus optional `caddy.yml` and `seadoc.yml`; `CACHE_PROVIDER=redis` (or memcached); `JWT_PRIVATE_KEY` required; `INIT_SEAFILE_ADMIN_EMAIL`/`_PASSWORD` create the first admin; `NON_ROOT` runs Seafile as a non-root user in the container | [setup CE by Docker](https://manual.seafile.com/13.0/setup/setup_ce_by_docker/), [env 13.0](https://manual.seafile.com/13.0/repo/docker/ce/env) |
| Resources | CE minimum 2 GB RAM, 2 cores, 10 GB disk (50 GB recommended), counted for the whole bundle (Seafile, Redis, MariaDB, SeaDoc, Caddy) | [system requirements](https://manual.seafile.com/13.0/setup/system_requirements/) |
| OIDC | Seahub's OAuth login (`ENABLE_OAUTH`, authorization/token/userinfo URLs, `OAUTH_ATTRIBUTE_MAP` with `sub` → `uid`); Authelia's guide: one confidential client, `client_secret_basic`, `two_factor`, scopes `openid profile email`, no PKCE (tested with Authelia 4.38.0 and Seafile 10.0.1, older than 13.0) | [Seafile OAuth](https://manual.seafile.com/13.0/config/oauth/), [Authelia: Seafile](https://www.authelia.com/integration/openid-connect/clients/seafile/) |
| WebDAV | SeafDAV, off by default (`ENABLE_SEAFDAV=false` in the 14.0 compose, `seafdav.conf` in 13.0); per Authelia's guide it does not accept OAuth tokens | [WebDAV](https://manual.seafile.com/13.0/extension/webdav/), [Authelia: Seafile](https://www.authelia.com/integration/openid-connect/clients/seafile/) |
| Backup | Three databases (`ccnet_db`, `seafile_db`, `seahub_db`) and the data directory; dump the databases first, then the data (avoids corrupt libraries, may lose the newest changes); `mysqldump`/`mariadb-dump` needs no Seafile stop; after a restore run `seaf-fsck` | [backup and recovery](https://manual.seafile.com/13.0/administration/backup_recovery/) |
| Storage format | Files are kept as Seafile's own objects (Git-like commits, directories, blocks) on the server filesystem, not as plain files; `seaf-fsck --export` writes all libraries back out as plain files from the data directory alone, without the database, but skips encrypted libraries | [seaf-fsck](https://manual.seafile.com/13.0/administration/seafile_fsck/) |
| Security fixes | Vendor list: 13.0.29–13.0.31 (2026-11 to 2026-12) fixed High issues (privilege escalation through SeaDoc share, SQL injection, share-link file exposure, upload-link writes outside the shared folder); NVD: CVE-2026-150206 (SQL injection in Seafevents through 13.0.32, authenticated, needs a legacy wiki; no fixed 13.0 release listed on 2026-12-13), CVE-2026-142272 (unauthenticated OCM share SSRF, fixed 13.0.31), CVE-2026-129167 (SeaDoc converter path traversal to code execution with a public share token) | [security fixes](https://plus.seafile.com/wiki/publish/seafile-wiki/O50D/), [NVD search "seafile"](https://nvd.nist.gov/vuln/search/results?query=seafile) |
| Encrypted libraries | Hofmann and Truong (ETH Zurich, ACM CCS 2024): against a malicious server, Seafile's encrypted libraries use unauthenticated AES-CBC with a fixed IV and unauthenticated chunking, leave file names and metadata unencrypted and unauthenticated, and allowed a protocol downgrade that speeds up password brute force (downgrade patched in client 9.0.6); CVE-2013-7469 and CVE-2019-8919 (fixed IV) | [paper](https://eprint.iacr.org/2024/1616), [brokencloudstorage.info](https://brokencloudstorage.info/), NVD |

All other sources read 2026-12-13.

### Alternatives

- **OpenCloud** (ADR-022): blocked, see Context.
- **ownCloud Infinite Scale**: same codebase family as OpenCloud and, per the owner, the same channel issue.
- **Nextcloud**: ruled out by the owner.
- **SFTPGo**: web, WebDAV and SFTP server, but no sync client of its own (desktop sync would need a third-party WebDAV tool).
- **copyparty**: web and WebDAV file server, no sync client of its own.
- Seafile wins on: own desktop sync clients and phone apps, version history, one stable line with patches about monthly (2 days to 10 weeks apart), which fits ADR-009 far better than OpenCloud Rolling, and a consistent backup without stopping the app.

### Design

- **Where**: VM 120, own role `roles/seafile` in `docker_apps`, like Vaultwarden or ezBookkeeping. Own CT rejected: pve has about 7 GB of its 23 GB RAM available (owner, 2026-12-13) and an unprivileged LXC would need Docker inside it; VM 120 (12 GB, at most 8.1 GiB used over 7 days, measured for ADR-022 on 2026-12-12) has room for the ~2 GB bundle and already has DOCKER-USER, digest pins, Renovate, the image scan gate and restic. Memory caps per container (Seafile, MariaDB, Redis) set in B-102 within that 2 GB. Cost: a file service in the same VM as Vaultwarden.
- **Compose**: the official 13.0 `seafile-server.yml` services only (`seafile`, MariaDB, Redis); not the bundled Caddy (CT 115 is the proxy), not SeaDoc, notification server, metadata server, Seafile AI or face recognition (fewer services, and SeaDoc had the CVE-2026-129167 path); WebDAV off; `NON_ROOT=true` if the image's non-root mode works with the bind mounts. Legacy wiki and OCM off where Seahub settings allow (CVE-2026-150206, CVE-2026-142272).
- **Image**: `seafileltd/seafile-mc` on the stable 13.0 line, tag + digest; MariaDB and Redis (the official compose leaves `redis` unversioned) also tag + digest. ADR-009: 3-day release age, Renovate PR, grype scan of the digest before deploy, software inventory rows. A 13.0 patch usually stays current for weeks, so the monthly owner-run deploy cycle (CIS 7.4) can follow it; a patch replaced within 3 days is skipped for the next one, and a High security fix may need a deploy outside the monthly cycle. The move to 14.0 waits until 14.0 leaves beta, and is its own round with a fresh backup first.
- **Login**: Authelia OIDC, one confidential client with `two_factor`, as in Authelia's guide; client secret in `vault.yml`. The first admin's email and password are `vault.yml` values too (no account email in the repo); that local admin is the break-glass login, its password in Vaultwarden. Not behind forward_auth: the desktop and phone apps call the API with their own per-device tokens (same reason as Immich). B-102 checks that the desktop and phone apps can log in through the browser (SSO) flow, and that a device token can be revoked in the web UI.
- **Proxy and exposure**: Caddy `cloud.ixphat.xyz` (new name; wildcard cert, no new cert) → Seafile's port on `.20`, added to `caddy_proxies`, so AdGuard Home answers the name, Gatus and blackbox probe it and Homepage lists it. DOCKER-USER lets only Caddy reach the port. Tailnet and LAN only, no router port, no public share or upload links. Phone and iPad already reach Caddy 443 (tailnet policy, B-57), so no grant change.
- **Storage**: start on VM 120's own disk (`/opt/seafile-data`, `/opt/seafile-mysql`, ext4, 47 GB free on 2026-12-12), covered by vzdump; restic gets `/opt/seafile-data` and the database dumps (not `/opt/seafile-mysql`). A virtiofs folder on the data disk (`/mnt/data1tb/seafile`, one subfolder through `pve_dir_mappings`, never the whole disk, never format or wipe it, R-008) only if the files outgrow that.
- **Backup**: a nightly root timer on VM 120 (beside the 02:30/02:35 app backups, done before vzdump at 03:00) dumps the three databases with `mariadb-dump --single-transaction` into `backup_dir/seafile/<date>`, written to `.tmp` and renamed only when complete, group `backup_gid`, keeping `backup_keep` days, like `app-backup`; `offsite-backup` (04:30) then backs up `backup_dir` as today plus `/opt/seafile-data`, added to `offsite_backup_paths`. That is the vendor's order (database first, then data), with no app stop. The dumps also reach both PCs through the Syncthing `backups` folder; the data directory reaches only B2 and vzdump. A restore test before the switch: restic restore from B2 to a scratch folder, import the dumps into a scratch Seafile of the same image version, `seaf-fsck`, then `seaf-fsck --export` of one library.
- **Restore dependency**: the backup holds Seafile objects, not readable files. Getting files back needs the same Seafile image (or at least its `seaf-fsck`), so the deployed tag is recorded in the evidence of each deploy and the restore runbook names `seaf-fsck --export` as the last resort that needs no database.
- **Encryption**: no Seafile encrypted libraries. The research above shows they do not protect against a malicious server, and `seaf-fsck --export` skips them. Confidentiality relies on the tailnet, TLS at Caddy, the restic encryption to B2 and the trust in VM 120, as for every other app; Seafile's encryption is not treated as end-to-end encryption.
- **Logs and alerts**: container logs reach Loki through the journald driver and Alloy like every app; SiteDown from the Caddy probe; the dump timer pings Healthchecks after success like the other `docker` role timers, with its own healthchecks.io check of the same slug.

### Parallel run

1. **Alongside**: deploy (B-102), nothing moved, Syncthing untouched.
2. **Trial**, at least 2 weeks: desktop client on both PCs, the phone and iPad apps, Authelia 2FA login on each, an offline edit and its conflict handling, version restore, the restore test above.
3. **Switch**: general files move to Seafile folder by folder; each device keeps its local copy until the folder is confirmed in Seafile.
4. **Retire**: per folder, any general Syncthing folder between the owner's devices is removed after its switch. Syncthing itself stays: `camellia` and `backups` (R-009) and offline folders such as the notes vault.

### Rollback

- Before the switch: revert the B-102 commits, `services.yml` removes the containers; nothing else depends on them.
- After the switch: the desktop clients hold full local copies; `seaf-fsck --export` gets any web-only files out; revert as above, then delete `/opt/seafile-data`, `/opt/seafile-mysql` and the dumps (CIS 3.5 disposal) once the files are back on Syncthing or the PCs. B2 snapshots age out under ADR-012's retention. The PC copies do not (the PCs keep deleted files and versions, R-016): the owner deletes `seafile/` in each PC's backups folder and its Syncthing versions as part of the disposal.

## Consequences

- One more app that accepts file uploads on VM 120, reachable only from the tailnet and LAN through Caddy, with a steady stream of security fixes (three High batches in Nov–Dec 2026), so its 13.0 patches go into every monthly deploy.
- Three containers instead of one, and a MariaDB to dump; the files live in Seafile's object format, so restores depend on Seafile tools.
- Not decided here: online office editing, SeaDoc, public share links (out of scope: single user, tailnet only).
