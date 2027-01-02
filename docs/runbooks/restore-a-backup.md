# Restore a backup

Which copy to restore from, by what was lost. The jobs behind each copy are described in [backups](../concepts/backups.md); retention and targets (RPO about 1 day, RTO same day) in the [backup policy](../policies/backup-policy.md#targets).

## Pick the copy

| Lost or broken | Restore from | Procedure |
|---|---|---|
| A guest right after `update.yml` | Snapshot `preupdate`, kept when the health check failed | Rollback command printed by the failed run |
| A guest (config, disk, bad change) | Newest vzdump from before the problem, `backup-hdd` | [Guest from vzdump](#guest-from-vzdump) |
| A guest suspected compromised | Rebuild from code; restore only app data | [Incident response](../incident-response.md), playbook "Compromised or corrupted guest" |
| Vaultwarden or ezBookkeeping data | Newest dated folder in `/opt/backups/<app>/` on VM 120, or the admin PCs' synced copy | [App data](#app-data) |
| Seafile files or databases | Dumps in `/opt/backups/seafile/<date>` (or the PCs' copy) plus `/opt/seafile-data` from B2 or vzdump | [Seafile](#seafile) |
| fihnancee | Dumps in `/opt/backups/fihnancee` on VM 120, the admin PCs' copy, or B2 | [fihnancee](fihnancee.md#restore) |
| Phone photo library (camellia) | Admin PC Syncthing copy, or the off-site repository | Copy originals back, then restore the newest Immich DB dump per Immich's backup docs |
| Static photo archive (family) | Offline hard copy | Copy back to `/mnt/data1tb/immich-family` |
| VM 120 or the whole site | Off-site restic repository (B2) | [Off-site](#off-site) |
| The off-site repository, hidden or overwritten (VM 120 compromised) | Prior versions in the same bucket | [B2 repository hidden or overwritten](#b2-repository-hidden-or-overwritten) |
| The off-site repository | Offline USB copy | [ADR-013](../decisions/ADR-013-usb-offline-copy.md), `scripts/usb-offline-copy.sh` |
| A secret | Vaultwarden, then the paper key sheet | [Secrets recovery test](../policies/backup-policy.md#secrets-recovery-test) |

Never write to `/mnt/data1tb` beyond the restored folder, and never format, partition or wipe it.

## Guest from vzdump

In a root shell on pve, outside the no-touch windows:

```bash
ls -1 /mnt/data1tb/pve-backup/dump/vzdump-lxc-<id>-*.tar.zst | tail -3
pct restore <id> <dump file> --force    # LXC
qmrestore <dump file> 120 --force       # VM 120: unset protection first; virtiofs data is not in the dump
```

Then bring the guest back in line with the code: `services.yml --limit <host>`, check run first, then the real run ([run a playbook](run-a-playbook.md)).

## App data

Each dated folder is a complete copy, made with SQLite's online backup and checked with `PRAGMA integrity_check`; it replaces the app's data in `/opt/vaultwarden/data` or `/opt/ezbookkeeping/data` (with `storage/`). Prove the copy first in a throwaway container with the tested [restore test method](../policies/backup-policy.md#app-backup-design-vaultwarden-ezbookkeeping) for that app.

## Seafile

Seafile keeps files as its own objects, not as plain files: getting them back needs `seaf-fsck` from the same `seafile_image` tag that wrote them (each deploy's evidence names the tag, ADR-023). Sources: the dated dumps in `/opt/backups/seafile/<date>` (`ccnet_db.sql`, `seafile_db.sql`, `seahub_db.sql`, also on both PCs) and `/opt/seafile-data` (B2 and vzdump only).

1. **Restore from B2** into a scratch folder on disk, never over the live one and never under `/tmp` (tmpfs, RAM). Check free space with `df -h /var/tmp` and B2's daily download cap first (see [Off-site](#off-site) for the environment):

   ```bash
   restic --no-cache restore latest --host docker --include /opt/seafile-data --include /opt/backups/seafile --target /var/tmp/restore-seafile
   ```

2. **Scratch Seafile, same version**: a separate compose project from `roles/seafile/templates/compose.yml.j2` with the same three images, its own project name, network and folders, no published port, the restored `seafile-data` as `/shared`. Start only `db` and import each dump with `mariadb -uroot -p < <db>.sql` (the dumps carry `CREATE DATABASE`). The dumps hold no database users: in an interactive `mariadb -uroot -p`, create user `seafile`@`%` with the password from `vault_seafile_db_password` (typed at the prompt, never as an argument) and `GRANT ALL` on `ccnet_db`, `seafile_db` and `seahub_db`. Then start `seafile`.
3. **Check the libraries**: in the scratch `seafile` container: `/opt/seafile/seafile-server-latest/seaf-fsck.sh`. It reports damaged libraries; add `--repair` only on the scratch copy.
4. **Last resort, no database**: `/opt/seafile/seafile-server-latest/seaf-fsck.sh --export /shared/export` writes every library out as plain files from the data folder alone. Encrypted libraries are skipped; this lab has none (ADR-023).

To prove a backup without touching the live stack, [`scripts/seafile-restore-test.sh`](../../scripts/seafile-restore-test.sh) runs steps 1–4 on VM 120 as root (copied there by the owner with `scp`, not deployed by Ansible; B2's download cap is still the owner's check): the latest snapshot into `/var/tmp/restore-seafile`, a scratch stack `seafile-rt` on an internal network with the live images and the live `.env` (passwords read, never printed), the dumps and the `seafile` user imported, `seaf-fsck`, then `--export` and the SHA-256 of the `b102-restore-test*` file (uploaded to a library before that night's backups, its hash noted at upload). It logs to the journal (identifier `seafile-restore-test`, so Loki keeps the times) and prints the restore time; `seafile-restore-test.sh down` removes the scratch containers, network and folder.

## Off-site

The off-site repository is encrypted on VM 120; its password is in Vaultwarden and on paper. On VM 120 as root, the environment file holds the repository and keys:

```bash
set -a; . /etc/offsite-backup.env; set +a
restic --no-cache snapshots --host docker
restic --no-cache restore latest --host docker --include /opt/backups/vaultwarden --target /tmp/restore
```

Check B2's daily download cap before a large restore. Single-file restores are tested quarterly ([restore test](restore-test.md#part-c-off-site-b2-and-offline-usb-copies-adr-012-adr-013)).

## B2 repository hidden or overwritten

Use this when restic on B2 reports a missing config, missing packs or unreadable data and VM 120 may be compromised ([ADR-025](../decisions/ADR-025-delete-proof-offsite-backup.md)). VM 120's key can hide or overwrite files but can't delete a version. B2 keeps each hidden or replaced version for 30 days, 60 after ADR-025's switch round, so the repo as it was before the attack is still in the bucket. Work from an admin PC, never from VM 120, and leave the damaged bucket untouched until the incident is closed: it is evidence.

1. Contain (`scripts/b2-keys.sh` asks for a master key: generate a fresh one in the B2 web console, use it, don't store it; same in step 8):
   - revoke VM 120's key, so nothing on VM 120 can hide or overwrite more files: `scripts/b2-keys.sh delete vm120-offsite-backup-files` ([ADR-012 amendment 2026-11-28](../decisions/ADR-012-offsite-backup-b2.md#amendment-2026-11-28-b-56-files-only-key));
   - then shut down or isolate VM 120 per [incident response](../incident-response.md). Stopping its timers from inside the guest is not containment: root there controls the guest.
2. Pick a time from before the damage: the last good USB copy line in the [restore test log](../policies/backup-policy.md#restore-test-log), or the last trusted backup run in Loki. Write it as RFC 3339 with its offset, for example `2026-12-01T04:00:00+07:00`.
3. Check B2 Caps & Alerts: the copy downloads the whole repo, so raise the daily download cap for that day if needed.
4. Install rclone: a pinned release, checked against its release's SHA-256 sums.
5. Copy the bucket as it was at that time to a local disk with room for the repo. Use the read-only key (`homelab-b2-readonly`, ADR-013) and the bucket name from the vault's repository URL. With `--b2-version-at`, rclone refuses every write to B2. Run it in bash (on the Fedora PC, start `bash` first); the subshell drops the key when it ends, Ctrl-C included:

   ```bash
   ( read -rp 'B2 key ID: ' RCLONE_B2_ACCOUNT && read -rsp 'B2 key: ' RCLONE_B2_KEY && echo && export RCLONE_B2_ACCOUNT RCLONE_B2_KEY && rclone copy --b2-version-at '<time>' :b2:<bucket> <local dir> --progress )
   ```

6. Check the copy: `restic -r <local dir> check --read-data`, then `restic -r <local dir> snapshots`. The password is the B2 repo's (`homelab-restic-b2`); the newest snapshot should be from before the chosen time.
7. Restore from the local copy as in [Off-site](#off-site), with `-r <local dir>`.
8. To rebuild the off-site leg:
   - create a new private bucket with SSE-B2 and the lifecycle "keep prior versions" at the current 30 or 60 days (B2's default keeps every version). Before the first upload, decide again on Object Lock (ADR-025, *Consequences*);
   - create a new files-only key for it with `scripts/b2-keys.sh create` (the old key is already deleted in step 1, so the name is free), and a new "Read Only" key for the USB copy (ADR-013); the old read-only key only reads the old bucket;
   - give restic the new key as `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_DEFAULT_REGION`, read in as in step 5, never on the command line;
   - `restic -r <new repo> init --from-repo <local dir> --copy-chunker-params` with the same password as the old repo (`homelab-restic-b2`), so the vault, the rbw item and paper B stay valid;
   - `restic -r <new repo> copy --from-repo <local dir>`;
   - put the new repository URL and key in the vault and the Vaultwarden items (`homelab-b2-readonly` too), then run `services.yml --limit docker` from a clean, pushed main.
9. Open an INC record.

## Afterwards

- Record the restore: an incident report if it followed an incident ([incident response](../incident-response.md)), and an evidence entry with the restored copy's date and the measured restore time.
- A quarterly test goes in the [restore test log](../policies/backup-policy.md#restore-test-log).
