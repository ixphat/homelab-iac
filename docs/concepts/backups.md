# Backups

Each kind of data has at least one copy off the pve host. Scope, retention and targets are set in the [backup policy](../policies/backup-policy.md); this page shows how the jobs fit together.

## Layers

| Layer | Source | Target | Protects against |
|---|---|---|---|
| App backup | Vaultwarden and ezBookkeeping SQLite databases, fihnancee's PostgreSQL dump, on VM 120 | `/opt/backups/<app>`, 14 days | Corruption, a bad update |
| Syncthing | `/opt/backups` and the camellia photo library | Both admin PCs, receive-only, versioned | Loss of VM 120 or the data disk |
| vzdump | Every guest's disk | `backup-hdd` on the data disk | Loss or corruption of a guest |
| Off-site (restic) | `/opt/backups` and camellia | Backblaze B2, encrypted on VM 120 ([ADR-012](../decisions/ADR-012-offsite-backup-b2.md)) | Loss of the site |
| Offline USB | The B2 repository | Encrypted USB drive, unplugged ([ADR-013](../decisions/ADR-013-usb-offline-copy.md)) | Deletion through B2 credentials |

Photos on the data disk are not in vzdump: virtiofs mappings are outside the guest disk. The static family archive has an offline hard copy instead.

## Nightly timeline

All times Asia/Bangkok. The [no-touch windows](../policies/backup-policy.md#no-touch-windows) cover these jobs; the CM-01 guard refuses a playbook run that starts inside them.

| Time | Job | Defined in |
|---|---|---|
| 02:00 | Immich database dumps, 14 kept, per instance | `roles/immich` (Immich's own backup job) |
| 02:30, 02:35, 02:37 | Vaultwarden, ezBookkeeping, fihnancee app backups | `roles/vaultwarden`, `roles/ezbookkeeping`, `roles/fihnancee` (timers from `roles/docker`) |
| 03:00 | vzdump of every guest | `backup_job_opts` in [group_vars/all/main.yml](../../ansible/group_vars/all/main.yml) |
| 04:30 | Off-site restic backup | `roles/offsite_backup` |
| 08:00 | Sync and disk check on VM 120 | `syncthing-check` (`roles/syncthing`) |
| Sun 10:00 | Off-site prune and 5 % read-back check | `roles/offsite_backup` |

```yaml
backup_job_opts: >-
  --schedule 03:00 --all 1 --storage backup-hdd
  --compress zstd --mode snapshot
  --prune-backups keep-daily=7,keep-weekly=4,keep-monthly=3
  --script /usr/local/sbin/vzdump-hook
```

`--all 1` includes every guest, so a new guest is backed up from its first night without a config change.

## App backups

`roles/docker` installs one script, `app-backup`, and each app role adds a timer for it. It uses SQLite's online backup, checks integrity, and writes to `<date>.tmp` before renaming, so a half-written backup never looks complete:

```bash
# Usage: app-backup <app> <data dir> <db file> [extra files/globs in the data dir...]
[ -s "$src/$db" ] || { echo "source DB missing or empty: $src/$db" >&2; exit 1; }
```

## Off-site

```yaml
offsite_backup_paths:
  - "{{ backup_dir }}"
  - /mnt/immich-camellia
offsite_backup_required_mounts:
  - /mnt/immich-camellia
offsite_backup_keep: --keep-daily 7 --keep-weekly 4 --keep-monthly 6
```

The job refuses to run when the camellia share is not mounted, so an empty folder can never produce a green backup. VM 120's B2 key cannot delete prior file versions; the monthly USB copy covers what the B2 account itself could delete.

## Monitoring

| Failure | Alert |
|---|---|
| A backup unit fails | `JobFailed` (Prometheus) and `syncthing-check` |
| vzdump misses a guest | vzdump hook pings healthchecks.io only when every guest succeeded; `homelab-check` flags any guest without a dump in 2 days |
| Off-site run missed or stale | healthchecks.io `offsite-backup`; `homelab-check` when the last good run is older than 48 h |
| An admin PC stops syncing | `syncthing-check` after 3 days without a connection |

## Restore

Restores are tested quarterly ([restore test](../runbooks/restore-test.md)); results go in the [restore test log](../policies/backup-policy.md#restore-test-log). Which copy to use for which failure: [restore a backup](../runbooks/restore-a-backup.md).
