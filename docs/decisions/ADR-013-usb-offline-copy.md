# ADR-013: Offline copy of the B2 backup on a USB drive

- Status: accepted 2026-11-27 (advisor decisions); first copy pending (E-143)
- Date: 2026-11-27
- Related: ADR-012, R-054, R-009, CIS 11.3, 11.4, [backup-policy.md](../backup-policy.md#usb-offline-copy-refresh-monthly-adr-013), `scripts/usb-offline-copy.sh`

## Context

- ADR-012 puts the data that can't be rebuilt (app backups, camellia originals and Immich DB dumps, about 5 GiB) in a restic repo on Backblaze B2, written daily by VM 120.
- Its known gap ([R-054](../risk-register.md#r-054)): root on VM 120 holds a B2 key with delete rights, so an attacker there can delete the B2 copy, prior versions included. The local copies (VM 120, Syncthing on the PCs) don't help if the same attacker also deletes or encrypts the source and Syncthing then carries bad versions.
- The owner has a 256 GB USB flash drive.

## Decision

**A second restic repository on the USB drive, filled monthly from B2 by the owner on the ExpertBook with `restic copy`, then unplugged.** The server never sees the drive.

- **Pull, read-only**: the ExpertBook reads B2 with a **separate application key, restricted to the same bucket, "Read Only"** (no write or delete capability), and writes only to the USB repo. Nothing on VM 120 changes, and nothing on VM 120 can reach the drive or the ExpertBook's key.
- **Own password**: the USB repo has its own password (6-word passphrase generated in Vaultwarden, also on paper B). Created with `restic init --copy-chunker-params --from-repo <B2>`, so `restic copy` deduplicates: each month moves only new data.
- **All snapshots**: `restic copy` copies every B2 snapshot not yet on the USB. The USB keeps them: no `forget` on the drive, so a snapshot an attacker forgets on B2 stays offline. About 5 GiB today; 256 GB lasts years at camellia's growth. Revisit when the drive is half full.
- **Verified each run**: `restic check --read-data-subset 10%` on the USB repo after every copy.
- **Script**: `scripts/usb-offline-copy.sh`, run by the owner only. It refuses a path that is not on a removable ~256 GB drive (drvfs letter D: or later, or a removable/USB block device; filesystem 230–260 GB), a folder without a restic `config` (unless `--init`, which needs an empty or missing folder), any restic other than 0.20.0, and a locked rbw. Secrets come from rbw at run time, live only in shell variables and per-command environment, and are never printed or written to disk.
- **Pinned restic** on the ExpertBook: the same release and SHA-256 as VM 120 (`offsite_backup_restic_version`, `offsite_backup_restic_sha256`), installed by the owner into `~/.local/bin` (no sudo).

### Research: can `restic copy` read B2 with a read-only key? (restic 0.20.0 source, 2026-11-27)

- `cmd/restic/cmd_copy.go`: the source is opened with `openWithReadLock(ctx, gopts, gopts.NoLock, …)`. With `--from-repo`, the source's options are a copy of the global ones (`dstGopts := gopts` in `internal/global/secondary_repo.go`), then swapped in, so the global `--no-lock` reaches the source. The destination always gets an append lock (USB, which is writable).
- `restic init --copy-chunker-params` reads the source's `config` with no lock.
- `internal/backend/s3/s3.go`: opening an existing repo makes no bucket call (`BucketExists` runs only on create). minio-go asks `GetBucketLocation` (B2 capability `readBuckets`) only when no region is set, so the script sets `AWS_DEFAULT_REGION` from the repo URL.
- What remains is `ListObjectsV2` (`listFiles`) and `GetObject`/`HeadObject` (`readFiles`), per Backblaze's S3 capability table. A bucket-restricted "Read Only" key covers them; it has no `writeFiles` or `deleteFiles`.
- Local proof: init, copy, a second copy and a restore all succeeded from a source repo made read-only on disk (`chmod -R a-w`), so they write nothing to the source.

### Where the drive appears

WSL mounts Windows drives as drvfs (9p) under `/mnt/<letter>`. A drive plugged in after WSL started needs `sudo mkdir -p /mnt/<x> && sudo mount -t drvfs <X>: /mnt/<x>` (owner). restic on drvfs was tested on `C:` (NTFS) on 2026-11-27: init, copy, check, `forget --prune` and deleting restic's read-only files all worked. The drive's own filesystem (exFAT as shipped, most likely) is proven only by the first real run (E-143). If exFAT fails, the fallback is usbipd-win + ext4 (the script's block-device branch); formatting is the owner's step, never the agent's.

## Threat covered

| Threat | Covered |
|---|---|
| Root on VM 120 deletes the B2 copy and its prior versions (R-054) | Yes: the USB copy is offline and its password and key are not on VM 120 |
| Ransomware encrypts VM 120 and the bad state reaches B2 | Yes, back to the last monthly copy |
| B2 account lost or closed | Yes |
| Fire or theft at home | **Only while the drive is away from home.** It is stored with the owner when the owner is away; when the owner is home, it is on the same site as the server (B2 stays the off-site copy) |
| Loss of the drive | Ciphertext only; the password is in Vaultwarden + paper, not on the drive |

## Limits

- **Manual and monthly**: up to a month of data loss in the B2-deleted case; a missed month is caught only by the roadmap's recurring item.
- **Same site when the owner is home** (above).
- **Same data as B2**: vzdumps and Immich family are not in it (R-009).
- **The ExpertBook's rbw holds a B2 read key and both restic passwords** (`ops` account, three new items). An attacker with the owner's user while rbw is unlocked could read the backup, as with every other `ops` item (R-028, R-038); they can't delete it (read-only key, drive unplugged).
- Flash drives fail silently when unpowered for long; the monthly 10% read-back and the quarterly restore test catch that.

## Consequences

- New Vaultwarden `ops` items `homelab-b2-readonly`, `homelab-restic-b2`, `homelab-restic-usb` ([rbw.md](../runbooks/rbw.md)); the USB password joins the secrets recovery test.
- Monthly checkup "USB offline copy refresh" and a quarterly restore test from the USB ([backup-policy.md](../backup-policy.md#usb-offline-copy-refresh-monthly-adr-013)).

## Rollback

Delete the read-only key in B2 (App Keys), delete the three `ops` items, wipe the drive by the owner's choice (ciphertext only).
