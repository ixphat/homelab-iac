# Backup policy (homelab)

Owner: Phat. Review: quarterly, together with a restore test.

## Scope

| Data | Primary location | Backup | Notes |
|---|---|---|---|
| Immich **camellia** (phone photos, grows) | /mnt/data1tb/immich-camellia (sdb) | Syncthing to home PC(s), one-way | Originals (`library/`, `upload/`, `profile/`) + daily DB dumps (`backups/`). `thumbs/`, `encoded-video/` excluded (regenerated) |
| Immich **family** (static archive) | /mnt/data1tb/immich-family (sdb) | Offline hard copy | No new photos, so the copy stays complete |
| Guests (LXCs, Docker VM incl. Vaultwarden, Immich Postgres) | local-lvm (system disk) | Nightly vzdump 03:00 to sdb, keep 7 daily / 4 weekly / 3 monthly | Photos are not in vzdump (virtiofs is excluded) |
| Infrastructure config | This git repo | GitHub; OpenTofu state encrypted, secrets in ansible-vault | Passphrases in Vaultwarden and on paper |

## Camellia backup design

- Syncthing in the Docker VM, **send-only**, camellia mounted **read-only**; runs as the folder owner (uid 1102), nothing else
- PCs: **receive-only**, **staggered versioning** (up to 365 days), **ignoreDelete** (server deletions never remove the backup; deliberate, Syncthing docs discourage it for normal sync)
- LAN only: global/local discovery, relays and NAT traversal off; static address `tcp://192.168.1.20:22000`; devices authenticate with mutual TLS device IDs
- Admin GUI not on the network: SSH tunnel only, plus a bcrypt-hashed password
- Settings enforced by Ansible (`roles/syncthing`): drift such as switching the folder to send-receive is reverted on the next run

| Threat | Covered by |
|---|---|
| sdb disk failure | PC copy (camellia), hard copy (family) |
| Accidental delete in Immich | ignoreDelete + versioning on the PC |
| Ransomware/compromise in the VM | read-only mount; PC keeps old versions, server can't reach them |
| Compromise of pve | pve has no access to the PCs; bad versions it pushes via Syncthing are kept as old versions on the PC |
| Fire/theft at home | **Not covered** (see accepted risks) |

## Targets

- **RPO** (max data loss): camellia about 1 day while a PC is on; family 0 (static)
- **RTO** (time to restore): same day. Copy originals back, restore the DB dump per Immich's backup/restore docs

## Monitoring

- Discord alerts: PVE errors incl. backup job failures; daily check for disk >85% and any guest without a vzdump < 2 days
- Syncthing sync state: checked manually in the GUI (no automated "PC last seen" alert yet)

## Accepted risks

- No offsite copy: fire/theft could destroy server and PCs together. Mitigation: refresh the offline hard copy and keep it elsewhere
- RPO depends on a PC being switched on; a PC off for weeks widens the gap and isn't alerted yet
- Old DB dumps accumulate on the PCs (ignoreDelete); prune by hand when space matters
- No encryption at rest on the PC copy; relies on the PC's own disk encryption (BitLocker) if enabled

## Control mapping

| Framework | Control | Evidence here |
|---|---|---|
| CIS Controls v8 | 11.1 recovery process, 11.2 automated backups, 11.3 protect recovery data, 11.4 isolated recovery copy, 11.5 test recovery | this document; Syncthing + vzdump; ro mount, TLS in transit, secrets in vault; PC copy outside pve; restore log below |
| ISO/IEC 27001:2022 | A.8.13 Information backup | scope, retention, tests |
| NIST CSF 2.0 | PR.DS (data security), RC (recover) | design + restore log |

## Restore test log

| Date | What | Result |
|---|---|---|
| 2026-11-14 | Camellia: file count server vs PC (originals, profile, DB dumps) | 254 = 254 |
| 2026-11-14 | Copied newest DB dump (`immich-db-backup-20261114T020000…sql.gz`, 19.8 MB) and one photo out of the PC backup; SHA-256 vs server originals | Both match. Dump passes `gzip -t`, 85 `CREATE TABLE` |
