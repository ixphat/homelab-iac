# Restore a backup

Which copy to restore from, by what was lost. The jobs behind each copy are described in [backups](../concepts/backups.md); retention and targets (RPO about 1 day, RTO same day) in the [backup policy](../policies/backup-policy.md#targets).

## Pick the copy

| Lost or broken | Restore from | Procedure |
|---|---|---|
| A guest right after `update.yml` | Snapshot `preupdate`, kept when the health check failed | Rollback command printed by the failed run |
| A guest (config, disk, bad change) | Newest vzdump from before the problem, `backup-hdd` | [Guest from vzdump](#guest-from-vzdump) |
| A guest suspected compromised | Rebuild from code; restore only app data | [Incident response](../incident-response.md), playbook "Compromised or corrupted guest" |
| Vaultwarden or ezBookkeeping data | Newest dated folder in `/opt/backups/<app>/` on VM 120, or the admin PCs' synced copy | [App data](#app-data) |
| Phone photo library (camellia) | Admin PC Syncthing copy, or the off-site repository | Copy originals back, then restore the newest Immich DB dump per Immich's backup docs |
| Static photo archive (family) | Offline hard copy | Copy back to `/mnt/data1tb/immich-family` |
| VM 120 or the whole site | Off-site restic repository (B2) | [Off-site](#off-site) |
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

## Off-site

The off-site repository is encrypted on VM 120; its password is in Vaultwarden and on paper. On VM 120 as root, the environment file holds the repository and keys:

```bash
set -a; . /etc/offsite-backup.env; set +a
restic --no-cache snapshots --host docker
restic --no-cache restore latest --host docker --include /opt/backups/vaultwarden --target /tmp/restore
```

Check B2's daily download cap before a large restore. Single-file restores are tested quarterly ([restore test](restore-test.md#part-c-off-site-b2-and-offline-usb-copies-adr-012-adr-013)).

## Afterwards

- Record the restore: an incident report if it followed an incident ([incident response](../incident-response.md)), and an evidence entry with the restored copy's date and the measured restore time.
- A quarterly test goes in the [restore test log](../policies/backup-policy.md#restore-test-log).
