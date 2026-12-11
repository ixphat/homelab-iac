# ADR-013: Offline copy of the B2 backup on a USB drive

- Status: accepted 2026-11-27 (advisor decisions; LUKS2 + ext4 by owner decision the same day); first copy done and restore-tested 2026-11-27 (E-143)
- Date: 2026-11-27
- Related: ADR-012, R-054, R-009, CIS 11.3, 11.4, [backup-policy.md](../policies/backup-policy.md#usb-offline-copy-refresh-monthly-adr-013), `scripts/usb-offline-copy.sh`

## Context

- ADR-012 puts the data that can't be rebuilt (app backups, camellia originals and Immich DB dumps, about 5 GiB) in a restic repo on Backblaze B2, written daily by VM 120.
- Its known gap ([R-054](../risk-register.md#r-054)): root on VM 120 holds a B2 key with delete rights, so an attacker there can delete the B2 copy, prior versions included. The local copies (VM 120, Syncthing on the PCs) don't help if the same attacker also deletes or encrypts the source and Syncthing then carries bad versions.
- The owner has a 32 GB USB flash drive (a 256 GB one was the first plan; 32 GB chosen by the owner 2026-11-27 after the size estimate below).
- Update 2026-11-28 (B-66, A-14, E-155): the known gap above ("a B2 key with delete rights … prior versions included") was narrowed by B-56 (E-147): VM 120's key is files-only, without `deleteFiles` or bucket-write rights, so root there can only hide current files, recoverable for 30 days. The USB copy now covers a B2 account takeover or loss, and anything deleted for good after those 30 days.

## Decision

**A second restic repository on the USB drive, filled monthly from B2 by the owner on the ExpertBook with `restic copy`, then unplugged.** The server never sees the drive.

- **Pull, read-only**: the ExpertBook reads B2 with a **separate application key, restricted to the same bucket, "Read Only"** (no write or delete capability), and writes only to the USB repo. Nothing on VM 120 changes, and nothing on VM 120 can reach the drive or the ExpertBook's key.
- **Own password**: the USB repo has its own password (6-word passphrase generated in Vaultwarden, also on paper B). Created with `restic init --copy-chunker-params --from-repo <B2>`, so `restic copy` deduplicates: each month moves only new data.
- **All snapshots**: `restic copy` copies every B2 snapshot not yet on the USB. The USB keeps them: no `forget` on the drive, so a snapshot an attacker forgets on B2 stays offline. Size: about 5 GiB today (B2 stores 5.044 GiB, E-142); a 32 GB stick holds about 28 GiB after LUKS and ext4. Growth, estimated: Immich camellia DB dumps are about 18 MB each (12 = 218 MB, E-123) and gzip, so they don't deduplicate; kept forever on the USB that is about 0.5 GB a month, 6–7 GB a year; app backups add little; photos add whatever camellia grows, not yet measured. So roughly 2–3 years before the stick fills. The log line prints `used=`: at **70%** the owner decides between a `forget --keep-monthly` policy on the USB (drops old dumps, keeps monthly history) and a bigger drive.
- **Verified each run**: `restic check --read-data-subset 10%` on the USB repo after every copy.
- **Script**: `scripts/usb-offline-copy.sh`, run by the owner only. It refuses a path that is not on a LUKS volume on a removable/USB disk of ~32 GB (filesystem 25–34 GB), a folder without a restic `config` (unless `--init`, which needs an empty or missing folder), any restic other than 0.20.0, and a locked rbw. Secrets come from rbw at run time, live only in shell variables and per-command environment, and are never printed or written to disk.
- **Pinned restic** on the ExpertBook: the same release and SHA-256 as VM 120 (`offsite_backup_restic_version`, `offsite_backup_restic_sha256`), installed by the owner into `~/.local/bin` (no sudo).
- Update 2026-11-27 (audit part 12, F-07, E-144): the pinned SHA-256 is the release's `.bz2`, so it can't be checked on the installed binary. The unpacked restic 0.20.0 linux_amd64 binary is SHA-256 `c109579d3a1a4d26094bef5400ac5645fceb1043414c05f51b8fb48272001c72` (public release; `.bz2` checked against the pin first), kept as `offsite_backup_restic_binary_sha256` in the role defaults; the script refuses any `restic` on PATH with another hash.

### Research: can `restic copy` read B2 with a read-only key? (restic 0.20.0 source, 2026-11-27)

- `cmd/restic/cmd_copy.go`: the source is opened with `openWithReadLock(ctx, gopts, gopts.NoLock, …)`. With `--from-repo`, the source's options are a copy of the global ones (`dstGopts := gopts` in `internal/global/secondary_repo.go`), then swapped in, so the global `--no-lock` reaches the source. The destination always gets an append lock (USB, which is writable).
- `restic init --copy-chunker-params` reads the source's `config` with no lock.
- `internal/backend/s3/s3.go`: opening an existing repo makes no bucket call (`BucketExists` runs only on create). minio-go asks `GetBucketLocation` (B2 capability `readBuckets`) only when no region is set, so the script sets `AWS_DEFAULT_REGION` from the repo URL.
- What remains is `ListObjectsV2` (`listFiles`) and `GetObject`/`HeadObject` (`readFiles`), per Backblaze's S3 capability table. A bucket-restricted "Read Only" key covers them; it has no `writeFiles` or `deleteFiles`.
- Local proof: init, copy, a second copy and a restore all succeeded from a source repo made read-only on disk (`chmod -R a-w`), so they write nothing to the source.

### The drive: LUKS2 + ext4, attached to WSL with usbipd (owner decision 2026-11-27)

- The whole stick is one LUKS2 volume (cryptsetup defaults: AES-XTS, Argon2id) with ext4 inside, label without secrets. The LUKS passphrase is a 6-word passphrase in the **main** Vaultwarden account + paper B, typed at each open. It is **not** in `ops`, so a leaked rbw item alone can't open the drive.
- Windows can't read the stick; WSL gets it as a USB device through **usbipd-win** (`usbipd bind` once as admin, `usbipd attach --wsl` each time). The WSL kernel ships `dm-crypt`, `usb-storage` and `vhci-hcd` as modules (checked on 6.18.58.1, 2026-11-27). `wsl --mount` does not take USB flash drives.
- Restore needs any Linux: the ExpertBook's WSL, the Fedora PC, or a live USB. Not Windows.
- Why over exFAT on drvfs (the first plan): file names, sizes and dates of the repo are hidden too; a second, independent secret; the script can check the kernel's removable/USB flag and the dm-crypt layer, which drvfs hides (Windows interop is off); no exFAT unknowns. Cost: more monthly steps and Linux-only reads.
- restic on drvfs was also tested on `C:` (NTFS) on 2026-11-27 (init, copy, check, `forget --prune` all worked); not used.
- Formatting is the owner's step, never the agent's: the agent shows the device's size, model and USB flag first and the owner confirms it is the 32 GB stick.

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
  - Correction 2026-11-27 (audit part 12, F-08, E-144): rbw syncs the whole `ops` account, so the Fedora PC's rbw holds the three items too; the same limits apply there (R-028 update).
- **B2 download cap**: a full copy downloads the whole repo (~5 GB) and B2 gives 1 GB a day free; the cap is $0.10 a day (ADR-012 amendment). Check Caps & Alerts before every copy; a cut-off copy is resumed with `restic repair index`, then a normal copy (E-143, backup policy).
- **Recovery needs Linux**: restore needs a Linux machine or a Linux live USB with cryptsetup and restic 0.20.0 (LUKS2 on the stick).
- Flash drives fail silently when unpowered for long; the monthly 10% read-back and the quarterly restore test catch that.

## Consequences

- New Vaultwarden `ops` items `homelab-b2-readonly`, `homelab-restic-b2`, `homelab-restic-usb` ([rbw.md](../runbooks/rbw.md)); the USB password joins the secrets recovery test.
- Monthly checkup "USB offline copy refresh" and a quarterly restore test from the USB ([backup-policy.md](../policies/backup-policy.md#usb-offline-copy-refresh-monthly-adr-013)).

## Rollback

Delete the read-only key in B2 (App Keys), delete the three `ops` items and the LUKS passphrase item, wipe the drive by the owner's choice (ciphertext only).
