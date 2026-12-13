# ADR-022: OpenCloud as a new general file sync and share service beside Syncthing

- Status: superseded by [ADR-023](ADR-023-seafile-file-sync.md) (owner, 2026-12-13); never accepted, nothing installed. Was: proposed (round part 60, 2026-12-12), blocked on the image channel question ([below](#blocker-image-channel))
- Date: 2026-12-12
- Related: `roles/syncthing`, `roles/docker`, `roles/offsite_backup`, Authelia (ADR-010), ADR-009, ADR-012, R-008, R-009, CIS 3.3, 4.1, 11.2

## Context

- Syncthing on VM 120 has two folders today, both send-only backup copies to the two PCs: `camellia` (Immich library) and `backups` (app backups); the Fedora PC copy is the off-site copy beside B2 (R-009, ADR-012). There is no general file sync or share service in the lab. So OpenCloud would be a new service, not a replacement: nothing moves off Syncthing.
- The owner wants one place for everyday files, reachable from the PCs, phone and iPad, with a web UI, version history and the same login as the other apps. Syncthing has no web file view, no sharing and no central login; it stays good at offline, peer-to-peer folders.
- Single user, tailnet only (CLAUDE.md, R-032): "share" means between the owner's own devices, not links for other people.

## Decision (proposed)

Run OpenCloud as one more compose app on VM 120, beside Syncthing, then use it for general files. Syncthing keeps its two backup folders (they are backup copies, not general sync) and any offline multi-device folder such as a notes vault.

### Facts checked 2026-12-12

| Topic | Finding | Source |
|---|---|---|
| Release channels | Rolling every 3 weeks, Production about every 6 months, LTS for support customers only | [lifecycle](https://docs.opencloud.eu/docs/admin/resources/lifecycle) |
| Production now | 9.1.1 "production release" 2026-11-17; image `opencloudeu/opencloud` tags `9.1.2` and `7.2.7` pushed 2026-12-08 (the GitHub "Latest" badge, 9.3.0, is rolling: `opencloudeu/opencloud-rolling`) | [v9.1.1](https://github.com/opencloud-eu/opencloud/releases/tag/v9.1.1), Docker Hub tags of [opencloud](https://hub.docker.com/r/opencloudeu/opencloud) and [opencloud-rolling](https://hub.docker.com/r/opencloudeu/opencloud-rolling) |
| Production after April 2027 | v9.1.1's notes: Production releases only with a subscription from April 2027; the Rolling channel stays public and free | [v9.1.1](https://github.com/opencloud-eu/opencloud/releases/tag/v9.1.1) |
| Licence | Server Apache-2.0; web client AGPL-3.0 (used unmodified, nothing redistributed from this repo) | [opencloud](https://github.com/opencloud-eu/opencloud), [web](https://github.com/opencloud-eu/web) |
| Resources | Up to 10 users: 1 core, 512 MB RAM; no database, data in the filesystem | [requirements](https://docs.opencloud.eu/docs/admin/getting-started/requirements) |
| Storage | `posix` and `decomposed` drivers need a fully POSIX filesystem (ext4, XFS, ZFS; NFS 4.2 with `noac`); `posix` needs extended attributes | [requirements](https://docs.opencloud.eu/docs/admin/getting-started/requirements) |
| External OIDC | `OC_OIDC_ISSUER`, built-in IdP off (`OC_EXCLUDE_RUN_SERVICES=idp`), `PROXY_AUTOPROVISION_ACCOUNTS` needs a writable LDAP (the built-in `idm` is enough for small setups); every client (web, desktop, Android, iOS) is a public client with auth code + PKCE; roles from a claim (`PROXY_ROLE_ASSIGNMENT_DRIVER=oidc`), a user matching no role cannot log in | [external IdP](https://docs.opencloud.eu/docs/admin/configuration/authentication-and-user-management/external-idp/) |
| Authelia | Community guide: four public clients with `require_pkce`, S256, `two_factor`, roles from `groups`; tested with Authelia 4.39.28 and OpenCloud 7.2.4 (older than 9.1) | [Authelia: OpenCloud](https://www.authelia.com/integration/openid-connect/clients/opencloud/) |
| Reverse proxy | External-proxy example: OpenCloud on `127.0.0.1:9200`, `X-Forwarded-Proto`, request and response buffering off | [external proxy](https://docs.opencloud.eu/docs/admin/getting-started/container/docker-compose/external-proxy) |
| Backup | "the OpenCloud instance must be stopped" for a consistent backup; back up config, system data, metadata and blobs; the search index can be rebuilt | [backup](https://docs.opencloud.eu/docs/admin/maintenance/backup) |
| Clients | Desktop (Windows, macOS, Linux), Android, iOS/iPadOS | [requirements](https://docs.opencloud.eu/docs/admin/getting-started/requirements) |

### Design

- **Where**: VM 120, own role `roles/opencloud` in `docker_apps`, like Vaultwarden or ezBookkeeping. VM 120 used at most 8.1 GiB of its 12 GiB RAM over the last 7 days (Prometheus, 2026-12-12); the container gets a 1 GB memory cap. Own CT rejected: an unprivileged LXC needs Docker inside it or a hand-built binary install, and loses the compose role, DOCKER-USER, digest pins, Renovate, the image scan gate and the restic job that VM 120 already has. Cost of the choice: a file service on the same VM as Vaultwarden (one more app in that blast radius).
- **Image**: tag + digest pinned, ADR-009: 3-day release age, Renovate PR, grype scan of the digest before deploy, software inventory row. Which image (channel) is open: see the blocker below.
- **Login**: Authelia OIDC only, four public clients with PKCE S256 and `two_factor`, scopes as in the Authelia guide; roles from `groups` (owner's `admins` group → `opencloudAdmin`); users auto-provisioned into the built-in `idm` LDAP. Not behind forward_auth: the desktop and mobile apps call the API with their own tokens (same reason as Immich). Break-glass login path checked in the implementation round.
- **Proxy and exposure**: Caddy `cloud.ixphat.xyz` (new name; wildcard cert, no new cert) → `.20:9200`, buffering off, added to `caddy_proxies`, so AdGuard Home answers the name, Gatus and blackbox probe it and Homepage lists it. DOCKER-USER lets only Caddy reach 9200. Tailnet and LAN only, no router port, no public share links. Phone and iPad already reach Caddy 443 (tailnet policy, B-57), so no grant change.
- **Storage**: start on VM 120's own disk (`/opt/opencloud`, ext4, 47 GB free on 2026-12-12), covered by vzdump and restic. A virtiofs folder on the data disk (`/mnt/data1tb/opencloud`, one subfolder through `pve_dir_mappings`, never the whole disk, never format or wipe it, R-008) only if the files outgrow that; it needs a full VM stop/start and a test that xattrs work through virtiofs.
- **Backup**: `/opt/opencloud` added to `offsite_backup_paths`; `offsite-backup` (04:30) stops the OpenCloud container before restic and starts it again afterwards (also on failure), per the vendor's stop rule; restic dedups, so the nightly cost is the day's changes. The service runs as user `offsite-backup` with only CAP_DAC_READ_SEARCH, which cannot use Docker, so the stop and start are root-only `ExecStartPre=+` / `ExecStopPost=+` lines: two fixed `docker` commands with full privileges, the restic run itself stays unprivileged. The restart normally falls inside the 04:15–04:50 no-touch window, which exists for this backup job, and is part of the job, not a separate change; a `Persistent=true` catch-up after a boot or a long restic run (`TimeoutStartSec=20h`) stops OpenCloud outside it, so B-102 caps how long it may stay stopped. vzdump (03:00) stays crash-consistent only. A restore test from B2 to a scratch folder before the switch.
- **Logs and alerts**: container logs reach Loki through the journald driver and Alloy like every app; SiteDown from the Caddy probe.

### Blocker: image channel

Owner, 2026-12-12: resolve this before any build; ADR-022 stays proposed until then.

- **Production** (`opencloudeu/opencloud`, about every 6 months): fits ADR-009's pin, age and scan pipeline, but becomes subscription-only from April 2027 (v9.1.1 notes), so a free lab install would lose its update path within months.
- **Rolling** (`opencloudeu/opencloud-rolling`, free, about every 3 weeks): conflicts with ADR-009's image-age rule: each release is replaced roughly every 3 weeks, so staying on a supported release means deploying close to every release as soon as it clears the 3-day age, far more churn than the monthly owner-run deploy cycle (CIS 7.4), with no older release left to wait on.
- Ways out to weigh in that decision: pay for Production, accept Rolling with an ADR-009 exception for this image, or drop OpenCloud.

### Parallel run

1. **Alongside**: deploy (B-102), nothing moved, Syncthing untouched.
2. **Trial**, at least 2 weeks: desktop client on both PCs, the phone and iPad apps, Authelia 2FA login on each, an offline edit and its conflict handling, version restore, a B2 restore test.
3. **Switch**: general files move to OpenCloud folder by folder; each device keeps its local copy until the folder is confirmed in OpenCloud.
4. **Retire**: per folder, any general Syncthing folder between the owner's devices is removed after its switch. Syncthing itself stays: `camellia` and `backups` (R-009) and offline folders such as the notes vault.

### Rollback

- Before the switch: revert the B-102 commits, `services.yml` removes the container; nothing else depends on it.
- After the switch: the desktop clients hold full local copies; download any web-only files, revert as above, then delete `/opt/opencloud` (CIS 3.5 disposal) once the files are back on Syncthing or the PCs.

## Consequences

- One more app that accepts file uploads on VM 120, reachable only from the tailnet and LAN through Caddy; a new image to patch every Production release (about 6 months) or every 3 weeks on Rolling.
- No build until the image channel blocker is resolved (B-102 waits on it).
- Not decided here: Collaboration/office editing (Collabora, not part of this proposal), public share links (out of scope: single user, tailnet only).

## Superseded 2026-12-13

Owner decision 2026-12-13 (round part 62): the image channel blocker is resolved by dropping OpenCloud, the third way out above. [ADR-023](ADR-023-seafile-file-sync.md) proposes Seafile Community Edition instead, whose stable 13.0 line ships patches about monthly (2 days to 10 weeks apart), which fits ADR-009 far better than Rolling. The text above is kept as the record of the OpenCloud proposal; B-102 now implements ADR-023.
