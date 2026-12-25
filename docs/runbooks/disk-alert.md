# Disk alert

What to do when Discord says "A disk in your server is in trouble" (alert `DiskProblem`) or "Nobody is watching your disks" (`homelab-check`, smartd is not running) (B-128).

smartd on pve reads both disks every 30 minutes, runs a short self-test on Wednesday and a long one on the first Saturday of the month, both between 10:00 and 10:30. The tests only read. A lasting problem repeats in Discord every 12 hours; a one-time event is told once. Discord never says that a disk problem is over: Grafana's panel "DiskProblem now" shows when it cleared, 2 hours after smartd's last line. Cleared does not mean healed.

## First steps

1. **Is the backup good?** Check that last night's `vzdump` and `offsite-backup` are green on healthchecks.io. If not, or if the data disk is the bad one, copy off first whatever exists nowhere else.
2. **Which disk?** `sda` and `sdb` can swap at a boot, so go by the model. As root on pve: `lsblk -do NAME,MODEL,SIZE`. The 240 GB SSD is the system disk (pve and all guests), the 1 TB Toshiba is the data disk (`/mnt/data1tb`: photos, files, local backups).
3. **How bad?** `smartctl -q noserial -H -A -l error -l selftest /dev/sdX`, and `journalctl -u smartmontools -n 50`.

| Discord says | Do |
|---|---|
| The disk itself reports that it is failing; some sectors cannot be read; a self-test failed | Replace the disk soon, days and not weeks |
| Another part went bad and was replaced by a spare | One is no emergency. Write the number down; if it rises again within weeks, replace the disk |
| The disk is too hot (58 °C or more; the maker allows 60 °C) | Check the fan, dust and room, and what keeps the disk busy |
| The disk logged new errors | Check the cable first, then as for unreadable sectors |
| The disk is gone or does not answer | Shut down, check the cable. Until the next start of smartd the other disk is still checked |
| smartd stopped, so NO disk is checked | A listed disk was missing when smartd started, or its config is wrong; the healthy disk is not checked either. `systemctl status smartmontools` gives the reason |

## Read the SSD's numbers

This SSD is not in smartctl's database. The meaning below is the one of the Phison controller family, whose values it matches: **likely, not proven**.

- **170, bad blocks**: two numbers in one. Divide the raw value by 4294967296: the whole part is the blocks that went bad in use, the rest is the count from the factory. On 2026-12-24 it was 4294967546, so 1 in use and 250 from the factory. Only a change of this value alerts.
- **231, life left in percent**: 89 on 2026-12-24. It falls slowly with normal use and never alerts. Plan a new SSD below about 20.
- **194, temperature**: always 33, probably no real sensor, so this SSD's heat is not watched.

## Replace a disk

- **System disk**: new SSD, then a fresh PVE install on it with the data disk unplugged, then steps 3 and 4 of [pve compromise](../incident-response.md#pve-compromise-or-ransomware), except that `/mnt/data1tb` can be trusted here: guests come back from its [vzdumps](restore-a-backup.md#guest-from-vzdump).
- **Data disk**: never format the old one, keep it until everything is checked. Format only the new one, on another machine, as ext4 with the label `data1tb`; put its UUID in `data_disk_uuid` (`ansible/group_vars/all/main.yml`) and in CLAUDE.md's "never format" rule, then run `host.yml`. Photos and files come back as in [restore a backup](restore-a-backup.md#pick-the-copy).
- Afterwards change the numbers and the model on this page, and check that `/etc/smartd.conf` in `ansible/host.yml` fits: attribute 170 is this SSD's own, 58 °C is this Toshiba's.

## Undo the checks

The last run kept the old files on pve: `ls /etc/smartd.conf.*~ /etc/default/smartmontools.*~`. Copy them back and run `systemctl restart smartmontools`. Revert the commit too, or the next `host.yml` run puts the new files back.

Not covered: many disks die without any SMART warning. Then only the [backups](../concepts/backups.md) help.
