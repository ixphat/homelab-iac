# Backup policy (homelab)

Owner: Phat. Review: quarterly, together with a restore test.

## Scope

| Data | Primary location | Backup | Notes |
|---|---|---|---|
| Immich **camellia** (phone photos, grows) | /mnt/data1tb/immich-camellia (sdb) | Syncthing to home PC(s), one-way | Originals (`library/`, `upload/`, `profile/`) + daily DB dumps (`backups/`). `thumbs/`, `encoded-video/` excluded (regenerated) |
| **Vaultwarden** (passwords) | /opt/vaultwarden/data (VM disk) | Nightly 02:30 to /opt/backups/vaultwarden, 14 days on the VM; Syncthing to home PC(s), one-way | SQLite `.backup` (online, consistent) + `PRAGMA integrity_check`, `rsa_key*`, attachments/sends/config.json if present. Also in vzdump |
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
| Vaultwarden DB corruption or bad update | 14 daily backups on the VM, older ones on the PC; vzdump |
| Stolen/lost PC | **Accepted risk**: no disk encryption; vault items stay encrypted with the master password |
| Fire/theft at home | **Not covered** (see accepted risks) |

## Vaultwarden backup design

- `roles/vaultwarden`: systemd timer runs `/usr/local/sbin/vaultwarden-backup` (the image has no sqlite3, so it runs on the VM). A failed step fails the unit
- Written to `<date>.tmp`, renamed only when complete; `/opt/backups` is root:1102 `0750`, so Syncthing (uid 1102) can read but not write
- Syncthing folder `backups` (marker `vaultwarden/`), send-only, mounted read-only; same hardening and PC settings as camellia. PC path: `C:\Users\Phat\Phat\Backups\homelab-backups`
- Vault items are end-to-end encrypted with the master password; `rsa_key.pem` (signs login tokens) is not (see accepted risks)

**Restore test method** (web vault refuses plain HTTP, even on localhost): copy the newest dated folder to `/tmp/vw-restore`, delete any `db.sqlite3-wal`, run the pinned image on a private network with `SIGNUPS_ALLOWED=false`, front it with a throwaway `caddy reverse-proxy --from localhost --to <container>:80 --internal-certs` on `127.0.0.1:18443`, SSH tunnel, log in, compare items, then remove containers, network and folder.

## Targets

- **RPO** (max data loss): camellia and Vaultwarden about 1 day while a PC is on; family 0 (static)
- **RTO** (time to restore): same day. Copy originals back, restore the DB dump per Immich's backup/restore docs

## Monitoring

- Discord alerts: PVE errors incl. backup job failures; daily check for disk >85% and any guest without a vzdump < 2 days
- `syncthing-check` in the Docker VM, daily 08:00 (`roles/syncthing`): Discord alert when a PC has not connected for >3 days, a shared folder is in error or has file errors, any systemd unit on the VM failed (e.g. `vaultwarden-backup`), or the Syncthing API can't be read. Runs in the VM because the API listens on 127.0.0.1 only. `--test` sends one message

## Accepted risks

- No offsite copy: fire/theft could destroy server and PCs together. Mitigation: refresh the offline hard copy and keep it elsewhere
- RPO depends on a PC being switched on; a PC off for >3 days is alerted, not prevented
- Old DB dumps accumulate on the PCs (ignoreDelete); prune by hand when space matters
- **No encryption at rest on the PCs** (owner decision 2026-11-14: no BitLocker on any PC; `manage-bde -status C:` on the ExpertBook showed Fully Decrypted, Protection Off). A stolen PC exposes camellia photos and the Vaultwarden backup's `rsa_key.pem` (it is the live server's key: a thief could forge login tokens for vault.ixphat.xyz and fetch or delete encrypted items, not read them; only from the LAN or tailnet, the server is not internet-facing). Vault items stay encrypted with the master password. Mitigation: physical security; **if a PC is lost, rotate the key**: stop vaultwarden, delete `/opt/vaultwarden/data/rsa_key*`, start it (new key, all sessions log out)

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
| 2026-11-14 | Vaultwarden: backup `2026-11-14` restored into a throwaway container (method above), logged in with my account | Login OK, items present. Test containers and copy removed |
| 2026-11-14 | Alert test: `syncthing-check --test`, then PC Syncthing stopped (API `connected: False`) with the limit set to 0 days | Both Discord messages received; limit reset to 3 days by Ansible |
