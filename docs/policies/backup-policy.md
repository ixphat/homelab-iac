# Backup policy (homelab)

Owner: Phat. Review: quarterly, together with a restore test ([runbook](../runbooks/restore-test.md)) and the [secrets recovery test](#secrets-recovery-test).

## Scope

| Data | Primary location | Backup | Notes |
|---|---|---|---|
| Immich **camellia** (phone photos, grows) | /mnt/data1tb/immich-camellia (sdb) | Syncthing to both admin PCs, one-way (Syncthing's off-site copy: Fedora PC only, R-009); also off-site daily in B2 and offline monthly on USB (ADR-012, ADR-013) | Originals (`library/`, `upload/`, `profile/`) + daily DB dumps (`backups/`). `thumbs/`, `encoded-video/` excluded (regenerated): camellia's `.stignore` = `/thumbs`, `/encoded-video` on each PC; Fedora PC set by `scripts/syncthing-receiver.sh` (B-45, E-124), ExpertBook set by hand (E-123) |
| **Vaultwarden** (passwords) | /opt/vaultwarden/data (VM disk) | Nightly 02:30 to /opt/backups/vaultwarden, 14 days on the VM; Syncthing to both admin PCs, one-way | SQLite `.backup` (online, consistent) + `PRAGMA integrity_check`, `rsa_key*`, attachments/sends/config.json if present. Also in vzdump |
| **ezBookkeeping** (finances) | /opt/ezbookkeeping/data + storage (VM disk) | Nightly 02:35 to /opt/backups/ezbookkeeping, 14 days on the VM; same Syncthing folder | SQLite `.backup` + integrity check (shared `app-backup`), plus `storage/` (transaction pictures, avatars). Also in vzdump |
| **Seafile** (general files, parallel run, ADR-023) | /opt/seafile-data (libraries as Seafile objects) + MariaDB in /opt/seafile-mysql (VM disk) | Nightly 02:40 `mariadb-dump` of the three databases to /opt/backups/seafile, 14 days on the VM, same Syncthing folder; /opt/seafile-data off-site daily in B2 (04:30, after the dumps) | Vendor order: databases first, then data, no app stop. Files come back only through Seafile's `seaf-fsck` (same image tag); `seaf-fsck --export` needs no database ([restore](../runbooks/restore-a-backup.md#seafile)). Also in vzdump |
| **fihnancee** (finances, [ADR-036](../decisions/ADR-036-fihnancee-on-vm-120.md)) | Docker volume `fihnancee_db` (VM disk) | Nightly 02:37 `pg_dump` to /opt/backups/fihnancee, read back to the end, 14 days on the VM; same Syncthing folder; off-site daily in B2 | One more before every update. The dump does not hold the login secret: it is in Vaultwarden and `vault.yml`. [Restore](../runbooks/fihnancee.md#restore). Also in vzdump |
| Immich **family** (static archive) | /mnt/data1tb/immich-family (sdb) | Offline hard copy | No new photos, so the copy stays complete |
| Guests (LXCs, Docker VM incl. Vaultwarden, Immich Postgres) | local-lvm (system disk) | Nightly vzdump 03:00 to sdb, all but `backup_exclude` (CT 121: login token, rebuilt from code, ADR-026; VM 124: see the next row); VM 122, VM 123 and VM 125 included, with their secrets (ADR-028, ADR-033, ADR-015), keep 7 daily / 4 weekly / 3 monthly | Photos are not in vzdump (virtiofs is excluded). Hook pings healthchecks.io `vzdump` only when every guest succeeded (missed night alerts at ~05:00) |
| VM 124 (Polka, the Discord bot) | local-lvm (system disk) | **None, on purpose** ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md) #6): no nightly image. It would keep a Discord token and user IDs unencrypted for up to 3 months | No image, but a dump: see the next row. A lost VM is rebuilt from code plus the last dump |
| Polka's database (from the first start) | VM 124 `/opt/backups/polka` | Nightly 02:20 `pg_dump`, read back at once, 14 days on the VM; 04:30 the newest one, encrypted, to a B2 bucket of its own, 14 daily copies ([ADR-035](../decisions/ADR-035-polka-install-backup-watch.md) #5, #6) | Old data is gone after about 28 days. [Restore](../runbooks/polka.md#restore) |
| Authelia (2FA registrations, bans) | CT 118 /var/lib/authelia/db.sqlite3 | vzdump only (part of the guests row) | Users and config come from Ansible; the DB is encrypted with `storage_key` (secrets recovery test) |
| authentik (accounts, passkeys, history; trial) | VM 123 /opt/authentik | Nightly 02:45 `pg_dump` to /opt/authentik/backup, the newest 14 dumps on the VM; also in vzdump | Same server only: its loss is accepted until the trial ends; kept after that = an off-site copy first (ADR-033). [Restore](../runbooks/authentik.md#restore) |
| Infrastructure config | This git repo | GitHub; OpenTofu state encrypted, secrets in ansible-vault | Passphrases in Vaultwarden and on paper, proven quarterly ([secrets recovery test](#secrets-recovery-test)) |

## No-touch windows

Every host, Asia/Bangkok time (decision 2026-11-28, advisor part 24). No playbook or tofu runs, restarts, reboots or snapshots inside them, so a backup job never meets a change half done:

| Window | Jobs inside it |
|---|---|
| 02:00–03:30 | Immich DB dumps 02:00, Polka's dump 02:20, app backups 02:30/02:35/02:37, authentik 02:45, vzdump 03:00 (the off-site jobs refuse to start here too) |
| 04:15–04:50 | Off-site backup to B2 04:30, VM 120 and VM 124 ([ADR-012](../decisions/ADR-012-offsite-backup-b2.md)) |

Don't start a playbook after 01:45; the CM-01 guard (A-22, E-158) checks the start time only.

## Camellia backup design

- Syncthing in the Docker VM, **send-only**, camellia mounted **read-only**; runs as the folder owner (uid 1102), nothing else
- PCs: **receive-only**, **staggered versioning** (up to 365 days), **ignoreDelete** (server deletions never remove the backup; deliberate, Syncthing docs discourage it for normal sync)
- LAN or tailnet only: global/local discovery, relays and NAT traversal off; static address `tcp://192.168.1.20:22000`, which the Fedora PC (off-site) dials over Tailscale through the subnet router CT 113 (E-120); devices authenticate with mutual TLS device IDs
- Admin GUI not on the network: SSH tunnel only, plus a bcrypt-hashed password
- Settings enforced by Ansible (`roles/syncthing`): drift such as switching the folder to send-receive is reverted on the next run

| Threat | Covered by |
|---|---|
| sdb disk failure | PC copy (camellia), hard copy (family) |
| Accidental delete in Immich | ignoreDelete + versioning on the PC |
| Ransomware/compromise in the VM | read-only mount; PC keeps old versions, server can't reach them |
| Compromise of pve | pve has no access to the PCs; bad versions it pushes via Syncthing are kept as old versions on the PC |
| Vaultwarden DB corruption or bad update | 14 daily backups on the VM, older ones on the PC; vzdump |
| Stolen/lost PC | Disk encryption on both PCs: ExpertBook BitLocker (E-071), Fedora PC LUKS2 (E-050, E-070); vault items stay encrypted with the master password; rotate `rsa_key.pem` as in [R-017](../risk-register.md#r-017) (mitigated) |
| Root on VM 120 deletes the B2 copy, prior versions included (R-054) | Monthly offline USB copy, pulled with a read-only key (ADR-013); prior versions in the bucket, read back with the read-only key ([recovery](../runbooks/restore-a-backup.md#b2-repository-hidden-or-overwritten), ADR-025) |
| Fire/theft at home | Partly: Fedora PC copy while it is off-site; daily B2 copy (ADR-012, restore proven E-142). vzdumps not covered, accepted as [R-009](../risk-register.md#r-009) |

- Update 2026-11-28 (B-66, A-14, E-155): since B-56 (E-147) VM 120's B2 key is files-only (`listFiles`, `readFiles`, `writeFiles`, `readBuckets`; [ADR-012 amendment](../decisions/ADR-012-offsite-backup-b2.md#amendment-2026-11-28-b-56-files-only-key)). Root on VM 120 can hide or overwrite current files but can't delete prior versions or the 30-day lifecycle rule, so "prior versions included" in the row above is out of date; only the B2 account can delete for good. The USB copy still covers that case and anything older than 30 days.
- Update 2026-12-14 ([ADR-025](../decisions/ADR-025-delete-proof-offsite-backup.md), B-104): prior versions will be kept 60 days instead of 30 once the B2 lifecycle is changed (later round, after Part 65); until then 30 days. Done 2026-12-14 (E-206): 60 days. A hidden or overwritten B2 repo is recovered from those versions with the read-only key ([runbook](../runbooks/restore-a-backup.md#b2-repository-hidden-or-overwritten)), the damaged bucket left untouched.

## Off-site copy to Backblaze B2 (ADR-012)

- Daily 04:30 from VM 120, restic to a private B2 bucket: `/opt/backups` (app backups) and camellia without `thumbs/`, `encoded-video/`. Encrypted on VM 120 (password in Vaultwarden + paper B); keep 7 daily / 4 weekly / 6 monthly, pruned Sundays with a 5% read-back (`restic check --read-data-subset 5%`). Not the vzdumps, not Immich family ([ADR-012](../decisions/ADR-012-offsite-backup-b2.md))
- Alerts: failed unit (JobFailed, `syncthing-check`), missed run (healthchecks.io `offsite-backup`, `offsite-check`), last good run older than 48 h (`homelab-check`)
- **Off-site restore test, quarterly** with the restore test: restore the newest Vaultwarden app backup from B2 into a temp folder on VM 120 and compare it with the local copy by SHA-256; first by 2027-02-15 (the first single-file restore is E-142, at rollout)

## USB offline copy refresh (monthly, ADR-013)

- **Next USB copy by 2027-01-27** (last copy 2026-12-23, E-225). The roadmap lists it and the Monday CI job (B-53) fails once the date has passed
- Monthly, owner, on the ExpertBook: `restic copy` of every new B2 snapshot into the restic repo `restic-homelab` on the 32 GB USB drive, then `restic check --read-data-subset 10%` on it, then unplug. Read-only B2 key, no lock on B2; the USB repo has its own password (Vaultwarden + paper B). All snapshots are kept on the drive; at 70% `used=` in the log line the owner decides on a `forget` policy for the USB or a bigger drive ([ADR-013](../decisions/ADR-013-usb-offline-copy.md))
- The drive: unplugged except during the refresh; LUKS2 (passphrase in the main Vaultwarden account + paper B, typed) with ext4 inside, and restic (AES-256) inside that; no password is ever on the drive or its label; label says only what it is (no names, passwords or hostnames). The drive counts as off-site only while it is not on the server's site; B2 stays the off-site copy
- restic on the ExpertBook: the release and SHA-256 pinned for VM 120 (`offsite_backup_restic_version`, `offsite_backup_restic_sha256`), as `~/.local/bin/restic`; the unpacked binary's SHA-256 is `offsite_backup_restic_binary_sha256` (`c109579d3a1a4d26094bef5400ac5645fceb1043414c05f51b8fb48272001c72`, ADR-013), checked by the script on every run; bump all three with the role
- Before each copy: check B2 Caps & Alerts (https://secure.backblaze.com/b2_caps_alerts.htm): download cap $0.10 a day, storage $0, and today's download well under the cap. Copy outside 02:00–03:30 and 04:15–04:50 (VM 120 backups) and Sun 10:00–11:00 (weekly prune: a lock-free copy would fail on deleted packs); the B2 day is 07:00–07:00 Bangkok (UTC), shared with VM 120's 04:30 run
- Steps (agent idle): plug in; PowerShell `usbipd list`, read the stick's bus ID there each time (it can change), then `usbipd attach --wsl --busid <id>`; in WSL `sudo cryptsetup open /dev/disk/by-id/<usb id> usbcopy && sudo mount /dev/mapper/usbcopy /mnt/usbcopy` (LUKS passphrase typed); `cd ~/homelab-iac && rbw unlock && scripts/usb-offline-copy.sh /mnt/usbcopy/restic-homelab; rbw lock`; `sudo umount /mnt/usbcopy && sudo cryptsetup close usbcopy`; PowerShell `usbipd detach --busid <id>`; unplug. Paste the printed `usb-offline-copy copy:` line into the [restore test log](#restore-test-log), and move the *Next USB copy by* date above one month on, in the same commit
- If a copy is cut off (B2 cap, network): stop, don't rerun blindly. Next time, once the cause is fixed: open and mount as above, `restic -r /mnt/usbcopy/restic-homelab --password-command 'rbw get homelab-restic-usb' repair index`, then the script in copy mode (not `--init`), which copies only the missing packs (E-143)
- **Quarterly**, with the B2 restore test: `scripts/usb-offline-copy.sh --restore-test /mnt/usbcopy/restic-homelab` restores the newest Vaultwarden `db.sqlite3` from the USB and from B2 into a temp folder, prints only `match`/`mismatch` (SHA-256 equality) and deletes the folder

## App backup design (Vaultwarden, ezBookkeeping)

- `roles/docker` installs one script, `/usr/local/sbin/app-backup <app> <data dir> <db> [extra globs]`; each app role adds a `<app>-backup` timer (`tasks_from: timer`, shared with `syncthing-check`). Runs on the VM (images have no sqlite3). A failed step fails the unit, which `syncthing-check` alerts on
- Written to `<date>.tmp`, renamed only when complete; `/opt/backups` is root:1102 `0750`, so Syncthing (uid 1102) can read but not write
- Syncthing folder `backups` (marker `vaultwarden/`), send-only, mounted read-only; same hardening and PC settings as camellia. PC path: `C:\Users\Phat\Phat\Backups\homelab-backups`
- Vault items are end-to-end encrypted with the master password; `rsa_key.pem` (signs login tokens) is not ([R-017](../risk-register.md#r-017))

**Restore test method** (web vault refuses plain HTTP, even on localhost): copy the newest dated folder to `/tmp/vw-restore`, delete any `db.sqlite3-wal`, run the pinned image on a private network with `SIGNUPS_ALLOWED=false`, front it with a throwaway `caddy reverse-proxy --from localhost --to <container>:80 --internal-certs` on `127.0.0.1:18443`, SSH tunnel, log in, compare items, then remove containers, network and folder.

**Reading the vault with the lab down**: `bash scripts/vault-offline.sh` on the ExpertBook starts the pinned image in rootless Podman from a copy of the newest synced backup, reachable only from that PC, and removes both at Enter. Tested 2026-12-22 (E-220) with the lab up but not used and the image already pulled. Run it once after each image bump, so the image is there when it is needed; otherwise run `tailscale set --accept-dns=false` first, because the pull needs DNS that does not go through the lab. A passkey as second step does not work there, because it is bound to the real address. On another PC, give the backup folder as the argument (not tested on the Fedora PC, B-119).

**ezBookkeeping restore test method**: copy the newest `ezbookkeeping.db` into a temp `data/` and its `storage/` next to it (owner 1103), run the pinned image as 1103 with `EBK_LOG_MODE=console` on an `--internal` Docker network, check the schema update and an HTTP 200 from a curl container on that network, compare `transaction`/`account` row counts with live, then remove container, network and folder.

## Secrets recovery test

Quarterly, with the restore test (added after [INC-001](../incidents/INC-001-vault-password-loss.md): a copy that was never tested turned out wrong). For each secret: open the **Vaultwarden** item and find the **paper** copy; both must exist and match. Then test it where a safe test exists, typing the value by hand (no password files, nothing in shell history). Log only date, secret name and result, never the value.

The paper copy is the **key sheet** (version 2026-11-18): A root keys, B homelab secrets, C admin PCs, D recovery codes, E quarterly test log (date and OK per row, on paper too). The letter in the table below is the sheet section.

| Secret | Copies | Safe test (owner, Fedora WSL in `~/homelab-iac` unless noted) |
|---|---|---|
| Vaultwarden master password | Paper A only (can't live inside itself) | Log in to vault.ixphat.xyz in a private window |
| Vaultwarden `ops` master password (rbw on both admin PCs) | Paper B only: the main Vaultwarden account must not hold it, or one stolen master password would open every `ops` item (R-060). If it is lost, the items are created again. **Planned, not done** (B-123, owner's decision 2026-12-23): a second paper copy, kept off-site | Log in as `ops` in a private window; also `rbw unlock && rbw lock` on each admin PC (agent idle) |
| Vaultwarden `ops` 2FA recovery code | Paper D | None (using it turns 2FA off): check present |
| Fedora PC LUKS passphrase (key slot 1, the only slot, E-070) | Main Vaultwarden account + paper C | Unlock at boot, or `sudo cryptsetup open --test-passphrase /dev/nvme0n1p3` (opens nothing). Without it the Fedora PC's disk is lost |
| Ansible vault password | Vaultwarden (`ops`, `homelab-ansible-vault`) + paper B | Once per copy: `ansible-vault view ~/homelab-iac/ansible/group_vars/all/vault.yml --ask-vault-pass >/dev/null && echo OK` → `OK` |
| restic off-site repo password (`restic-offsite-password`, ADR-012) | Main Vaultwarden account + paper B; ansible-vault (`vault_offsite_backup_password`); `ops` item `homelab-restic-b2` (ADR-013) | Per copy: `(read -rs k && printf %s "$k" \| sha256sum)` and, in `ansible/`, `ansible localhost -m debug -a "msg={{ vault_offsite_backup_password \| hash('sha256') }}" -e @group_vars/all/vault.yml --ask-vault-pass` → same hash (value never shown). Without it the B2 copy can't be read |
| restic USB repo password (`homelab-restic-usb`, ADR-013) | Vaultwarden (`ops`) + paper B | `scripts/usb-offline-copy.sh --restore-test` with the drive plugged in (opens the repo with the `ops` copy); paper copy: `(read -rs k && printf %s "$k" \| sha256sum)` vs the same for the Vaultwarden copy → same hash. Without it the USB copy can't be read |
| USB drive LUKS passphrase (ADR-013) | Main Vaultwarden account + paper B (not `ops`) | Per copy, typed, drive attached: `sudo cryptsetup open --test-passphrase /dev/disk/by-id/<usb id> && echo OK` → `OK` (opens nothing). Without it the USB copy can't be read |
| OpenTofu state passphrase | Vaultwarden (`ops`, `homelab-tofu-state`) + paper B | `(read -rs TF_VAR_state_passphrase && export TF_VAR_state_passphrase && tofu -chdir=terraform show >/dev/null && echo OK)` → `OK` (subshell, so the passphrase doesn't stay set; reads the state only, no API call) |
| SSH key passphrases (ExpertBook, Fedora PC; one per PC, different since 2026-11-19) | Vaultwarden + paper C | Per key: `ssh-keygen -y -f <key> >/dev/null && echo OK` → `OK` (decrypts the key, connects nowhere) |
| Proxmox TOTP recovery keys (`phat@pam`, `root@pam`) | Vaultwarden + paper D | None (single use): check count matches what was issued |
| Proxmox `root@pam` password | Vaultwarden + paper B | Log in to the pve GUI as `root@pam` in a private window (TOTP from Ente Auth) |
| Proxmox `phat` password (sudo on pve) | Vaultwarden (`ops`, `homelab-pve-sudo`) + paper B | `ssh -t phat@pve.tail35e118.ts.net 'sudo -k true && echo OK'` → `OK` |
| Router admin password | Vaultwarden + paper B | At home only: log in to the router web UI |
| ExpertBook Windows sign-in = Microsoft account password (Windows Hello only at the lock screen, E-071) | Main Vaultwarden account + paper C | Sign in at account.microsoft.com in a private window (two-step verification) |
| ExpertBook WSL Fedora sudo password | Main Vaultwarden account + paper C | In WSL: `sudo -k true && echo OK` → `OK` |
| ExpertBook BitLocker recovery key (8×6 digits) | Microsoft account + main Vaultwarden account + paper C | None (would trigger recovery): elevated PowerShell `(Get-BitLockerVolume C:).KeyProtector \| ? KeyProtectorType -eq RecoveryPassword \| % KeyProtectorId` → same ID as on both copies (shows the ID, not the key). Without it a BitLocker recovery prompt (firmware update, TPM reset) locks the disk |
| Fedora PC login/sudo password | Main Vaultwarden account + paper C | `sudo -k true && echo OK` → `OK` |
| Vaultwarden 2FA recovery code | Paper A (a copy inside Vaultwarden can't be reached when locked out) | None (using it turns 2FA off): check present |
| Authelia storage encryption key (`vault_authelia_storage_key`) | Vaultwarden + paper B | Per copy: `(read -rs k && printf %s "$k" \| sha256sum)` and, in `ansible/`, `ansible localhost -m debug -a "msg={{ vault_authelia_storage_key \| hash('sha256') }}" -e @group_vars/all/vault.yml --ask-vault-pass` → same hash (value never shown). Without it a restored Authelia DB can't be read (2FA would need re-enrolling) |
| Authelia password of `phat` (`vault_authelia_phat_password_hash` holds only its hash) | Main Vaultwarden account + paper | Typed from paper at auth.ixphat.xyz in a private window: the passkey prompt appears. Without it a new passkey can't be registered ([passkeys lost](../incident-response.md#passkeys-lost)) |
| Grafana `admin` (break-glass after B-17b, E-061) | Vaultwarden + ansible-vault | `services.yml --limit monitoring -e monitoring_grafana_password_login=true`, log in to grafana.ixphat.xyz in a private window, rerun without the `-e` |
| Ente Auth password + recovery key | Vaultwarden + paper A | Password: log in on the web in a private window. Recovery key: none, check present |
| GitHub recovery codes | Vaultwarden + paper D | None (single use): check present, count matches |
| Cloudflare recovery codes | Vaultwarden + paper D | None (single use): check present, count matches |

Every admin or break-glass login also goes into Vaultwarden the day it is created (E-061): ansible-vault holds what the hosts need, Vaultwarden what the owner needs to log in.

A missing or failing copy is fixed the same day: re-save it from the working copy, or rotate the secret if no copy works.

## Targets

- **RPO** (max data loss): camellia, Vaultwarden and ezBookkeeping about 1 day while a PC is on; family 0 (static)
- **RTO** (time to restore): same day. Copy originals back, restore the DB dump per Immich's backup/restore docs

## Monitoring

- Discord alerts: PVE errors incl. backup job failures; daily check (`homelab-check` on pve) for data disk >85%, local-lvm thin pool data or metadata >85%, any guest without a vzdump < 2 days and any Immich instance that is on without a DB dump < 2 days (off on purpose: without any dump, B-132)
- Monitoring LXC (CT 116, `roles/monitoring`): Prometheus keeps 90 days of metrics (host and every guest via pve-exporter, pve + Docker VM via node_exporter); Grafana dashboards at grafana.ixphat.xyz. Alertmanager sends availability alerts to Discord: site behind Caddy down, scrape target down (each >5 min), guest stopped (>3 min), certificate <14 days. Disk, backup and sync alerts stay with the two daily checks, so nothing is reported twice
- `homelab-check` also alerts when the monitoring CT's Prometheus or Alertmanager is not healthy (otherwise a dead monitoring LXC would go unnoticed)
- `syncthing-check` in the Docker VM, daily 08:00 (`roles/syncthing`): Discord alert when a PC has not connected for >3 days or is connected but a shared folder is below 100% / paused on the PC (`/rest/db/completion`), a shared folder is in error or has file errors, the VM's / is >85% full, any systemd unit on the VM failed (e.g. `vaultwarden-backup`), or the Syncthing API can't be read. Runs in the VM because the API listens on 127.0.0.1 only. `--test` sends one message to each Discord channel
- Update 2026-11-28 (B-66, A-41, E-155): "nothing is reported twice" above no longer holds. Alertmanager's JobFailed (`roles/monitoring/files/rules.yml`, any failed systemd unit) also fires for a failed backup or check unit, so a unit failure on VM 120 can reach Discord twice: from JobFailed and from `syncthing-check`'s failed-unit test the next 08:00.

## Accepted risks

All in the [risk register](../risk-register.md): no offsite copy (R-009), B2 holds the encrypted off-site copy (R-054), RPO depends on a PC (R-010), concentration in VM 120 (R-011), no separation of duties (R-012), four cold archives of old CTs (R-013), monitoring history only in vzdump (R-014), monitoring on the same host (R-015), old dumps on the PCs (R-016), stolen PC incl. the `rsa_key.pem` rotation steps (R-017, mitigated by disk encryption on both PCs since 2026-11-18, E-071).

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
| 2026-11-14 | ezBookkeeping migration: DB extracted read-only from `vzdump-lxc-120-2026_11_12` (archive SHA-256 `ddcd55cb…` recorded), copied pve → VM (SHA-256 match), `integrity_check` ok, schema auto-updated to 2.1.1 | Login + 2FA OK, balances and transactions match |
| 2026-11-14 | ezBookkeeping: backup `2026-11-14` restored into a throwaway container (method above); Vaultwarden backup re-run with the shared `app-backup` | 352 transactions / 1 account = live; HTTP 200; Vaultwarden folder complete |
| 2026-11-14 | Cleanup after ezBookkeeping migration: archive `vzdump-lxc-120-2026_11_12` re-hashed, then temp extract on pve deleted; PC copies of both app backups checked | SHA-256 unchanged (`sha256sum -c` OK); sizes on PC = server |
| 2026-11-14 | Alert test: `syncthing-check` with PC connected and up to date, then `backups` paused on the PC | Silent when in sync; "remote state paused" alert received when paused |
| 2026-11-14 | Alert test: disk checks with the limit set to 0 (installed copies only, reset by Ansible) | Discord: "local-lvm thin pool (pve/data): data 14.22%, metadata 1.68%" (130 GB pool, 76 GB allocated, no overcommit) and "Disk on docker: / is 20% full" (= df) |
| 2026-11-14 | Monitoring: `pct stop 113` for ~6 min, then start | Dashboard showed tailscale DOWN; Discord GuestDown (lxc/113), then RESOLVED after start |
| 2026-11-16 | Old-install archive cleanup (E-029): 5 kept archives hashed into `/root/kept-archives.sha256` before and checked after deleting 77 GB | 5 × OK; `lxc-120` still `ddcd55cb…` |
| 2026-11-16 | Uptime Kuma archive `lxc-101` deleted (E-030): kept-archive hashes checked before, line removed, checked after | 5 × OK before, 4 × OK after |
| 2026-11-14 | Monitoring self-check: Alertmanager stopped in CT 116, `homelab-check` run by hand | Discord: "Monitoring CT 116: nothing healthy on 127.0.0.1:9093"; Alertmanager started again |
| 2026-11-27 | Off-site (B2, ADR-012): newest Vaultwarden app backup `2026-11-27/db.sqlite3` restored from snapshot `0feda9e6` into a temp folder on VM 120, SHA-256 vs the local copy (E-142) | Match; temp removed. Snapshot has no `thumbs/`, `encoded-video/` or `*.tmp` entries |
| 2026-11-27 | USB offline copy (ADR-013), first copy after a cut-off by the B2 download cap and `restic repair index`: `usb-offline-copy copy: 2026-11-27T21:16:55+07:00 snapshots=1 size=5.1G used=19% duration=229s check=ok restic=0.20.0` (E-143) | 10% read-back: no errors |
| 2026-11-27 | USB offline copy: `--restore-test`, newest Vaultwarden `2026-11-27/db.sqlite3` from the USB vs from B2 (E-143) | Match |
| 2026-12-14 | Off-site (B2): Seafile restored from snapshot `451b32e1` into a scratch stack on VM 120, checked with `seaf-fsck`, one file exported; 65 seconds from B2 to a running stack, without rebuilding VM 120 (E-202) | Pass: file SHA-256 equals the one recorded at upload; scratch stack removed |
| 2026-12-23 | USB offline copy (ADR-013): `usb-offline-copy copy: 2026-12-23T20:16:24+07:00 snapshots=11 size=5.2G used=19% duration=56s check=ok restic=0.20.0` (E-225) | 10% read-back: no errors |
| 2026-12-23 | USB offline copy: `--restore-test`, newest Vaultwarden `2026-12-23/db.sqlite3` from the USB vs from B2 (E-225) | Match |
| 2027-01-02 | Off-site (B2): fihnancee's dump of 21:12 restored from snapshot `d9438aab` (copy started by hand) into a separate install on VM 120, 7 s from B2 and 25 s to a running app (E-251) | Pass: SHA-256 equals the dump on the VM, three made-up entries there, login with password and authenticator code; test install removed |

## Secrets recovery test log

| Date | Secrets checked | Result |
|---|---|---|
| 2026-11-16 | Ansible vault password (baseline, ahead of the first quarterly run) | Vaultwarden copy OK, paper copy OK (each typed separately); a deliberately wrong password was rejected (`Decryption failed`) |
