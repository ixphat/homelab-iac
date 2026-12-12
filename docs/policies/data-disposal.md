# Data disposal procedure (CIS 3.5, B-08)

How data is destroyed when a device or a disk leaves the owner's control, or when data is deleted on purpose. Owner: Phat. Written 2026-11-20; first used 2026-12-12 for CT 114 (B-85, E-196). Review with the [backup policy](backup-policy.md).

## Hard rule: the data disk

`/mnt/data1tb` (sdb1, UUID `7f4eeac8-b26a-46f5-9b6a-a0c350671b8e`) holds the photos and every backup. **Never** format, partition, wipe, `wipefs`, `blkdiscard`, `shred`, `dd` or `cryptsetup` it, or any device whose serial and UUID were not matched first (`sdX` names can change between boots).

The only exception is a planned decommission of that disk, approved by the owner separately and in writing (its own backlog item or ADR), and only after:

1. both Immich libraries and `pve-backup` are copied to the new disk and checked by SHA-256 against the source;
2. a restore test from the new disk passes ([backup-policy.md](backup-policy.md) restore log);
3. `pve_dir_mappings`, fstab and the vzdump storage point at the new disk, and the old one is unmounted.

The AI coding agent never runs any disposal command (R-028); it may only write the plan.

## Before any disposal

- Is this the last copy? The PCs hold the Syncthing backups (camellia, `backups`): retire a PC only after another PC or the off-site copy (B-09) holds the same folders, checked by file count.
- Identify the device by serial: `lsblk -o NAME,SIZE,MODEL,SERIAL,UUID` (Linux), `Get-PhysicalDisk` (Windows). Write the serial in the evidence entry.

## Methods

| What | When | Method | Check |
|---|---|---|---|
| Fedora PC disk (LUKS2 on / and /home, E-050, E-070) | PC sold, given away, sent for repair, scrapped | From a Fedora live USB: `cryptsetup erase /dev/<luks partition>` (crypto-erase: destroys every key slot; there is no header backup), then `blkdiscard -f /dev/<disk>` (SSD) | `cryptsetup luksDump` shows no key slots; then the passphrase items (Vaultwarden, key sheet C) are deleted |
| ExpertBook disk (BitLocker C:, E-071) | Same | Settings → System → Recovery → Reset this PC → Remove everything → Local reinstall → Clean data: on. The old volume key is gone with the reset | Fresh Windows setup screen; then the old recovery key is deleted from the Microsoft account, Vaultwarden and key sheet C |
| pve system disk (local-lvm, guests, not encrypted) | Disk replaced or the host retired | Guests are moved or their vzdump checked first. From a live USB: `blkdiscard -f /dev/<disk>` (SSD) or `shred -n 1 -z /dev/<disk>` (HDD). Serial matched, and **not** the data disk | Reading the first MiB returns zeros (`cmp -n 1048576 /dev/<disk> /dev/zero`) |
| A guest or app no longer needed | Normal life cycle | `pct destroy` / `qm destroy` (`protection` off first on VM 120), its vzdump archives pruned by retention or deleted from a checksummed keep list (E-029 pattern). Blocks stay on the pve disks until the disk is disposed of as above; accepted, the disks never leave the house | Evidence entry with the keep list hash |
| Files on servers or PCs | Normal deletes, retention prune | `rm` / retention. Not secure on its own; covered by encryption (PCs) or by the disk-level method above when the disk leaves | — |
| Paper key sheet | A new version is tested | Cross-cut shred the old version | Noted on the new sheet's test log (E) |

## Record

Each disposal gets an evidence entry: device and serial, method, the check's result, and who ran it.
