# Quarterly restore test (one CT + Vaultwarden)

Proves that a guest and the most critical app data come back from backup, and measures the real restore time (RTO) against the "same day" target in [backup-policy.md](../policies/backup-policy.md#targets). Quarterly, with the secrets recovery test; next due 2027-02-15.

**First run: the first on-site session after B-09/B-29** (ADR-006), so part A can restore from the off-site copy and a monitor and keyboard are at pve if a step goes wrong. Until then the method in backup-policy.md (Vaultwarden in a throwaway container) stays the tested path.

Rules:
- Run between 08:00 and 22:00; finish cleanup the same day. Never during 02:00–03:30 (Immich dumps, app backups, vzdump): the nightly job backs up **all** guests, so a forgotten scratch guest would be backed up and reported by `homelab-check`.
- Scratch ID **999** only. It is outside the 100 + last-octet scheme, so it can't clash with a real guest or an IP. Check it is free first.
- The scratch guest never gets a network: a restored CT keeps its original IP and MAC, which would clash with the live one.
- Nothing is written to /mnt/data1tb except a temporary folder `restore-test/` under `backup-hdd`'s path; never format, partition or wipe that disk.
- Part A runs in one interactive root shell on pve (many steps, nested quotes): from the repo root `rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@pve.tail35e118.ts.net sudo -i'; rbw lock`, sudo password typed (works in fish too).

## Part A: one CT (CT 117, Gatus)

CT 117 is small, holds a SQLite DB and a config Ansible renders, and is not on the admin path (unlike CT 113/114/118).

1. **Pre-check** (expect: no output from `pct status 999`, i.e. "does not exist"; newest dump listed):
   `pct status 999 2>&1; ls -1 /mnt/data1tb/pve-backup/dump/vzdump-lxc-117-*.tar.zst | tail -1; df -h /mnt/data1tb; lvs pve/data`
   Stop if 999 exists or the thin pool is above 70%.
2. **Source**: before B-29, the newest local dump. After B-29, the off-site copy:
   `set -a; . /etc/offsite-copy.env; set +a; mkdir -p /mnt/data1tb/pve-backup/restore-test && restic restore latest --tag vzdump --include '*-117-*' --target /mnt/data1tb/pve-backup/restore-test`
   Then compare: `sha256sum` of the restored file and of the same file in `dump/` must be equal.
3. **Restore, timed** (start of the clock):
   `date -Is; pct restore 999 <dump file> --storage local-lvm && pct set 999 --delete net0 --onboot 0 --hostname restore-test && pct start 999 && sleep 20 && pct exec 999 -- systemctl is-active gatus; date -Is`
4. **Checks**:
   - Service: `is-active` prints `active`
   - Config is the live one: `pct exec 999 -- sha256sum /etc/gatus/config.yaml` equals `pct exec 117 -- sha256sum /etc/gatus/config.yaml`
   - Data: `pct exec 999 -- sqlite3 -readonly /var/lib/gatus/data.db 'PRAGMA integrity_check;'` prints `ok` (if `sqlite3` is missing in the CT, copy the DB out with `pct pull 999 /var/lib/gatus/data.db /root/rt-gatus.db` and check it on pve)
   - RTO = second `date` minus first
5. **Cleanup**: `pct config 999 | grep hostname` must show `restore-test`, then `pct stop 999; pct destroy 999 --purge; rm -rf /mnt/data1tb/pve-backup/restore-test /root/rt-gatus.db; pct status 999 2>&1`

## Part B: Vaultwarden (VM 120's critical data)

Not a full VM 120 restore: its 64 GB disk would fill most of the thin pool for little gain. Vaultwarden's data is restored from the app backup, which is what a real recovery would use.

1. Follow the **Restore test method** in [backup-policy.md](../policies/backup-policy.md#app-backup-design-vaultwarden-ezbookkeeping) with the newest dated folder under /opt/backups/vaultwarden; note the start time.
2. **Checks**:
   - Container starts and the web vault loads over the tunnel
   - Integrity: `sqlite3 -readonly db.sqlite3 'PRAGMA integrity_check;'` on the copy prints `ok`
   - Known record: log in, open one item chosen in advance (title only, recorded as "item checked: yes", never its name or content); the item count equals the live vault's
   - Same copy on a PC: SHA-256 of `db.sqlite3` in that dated folder on the VM equals the one in the PC's `homelab-backups` copy
   - RTO = time from copying the folder to a successful login
3. **Archive check of the VM dump** (no restore): `zstd -t <newest vzdump-qemu-120-*.vma.zst>` prints `OK`
4. **Cleanup** as in the method: containers, network and `/tmp/vw-restore` removed; the tunnel closed.

## Part C: off-site B2 and offline USB copies (ADR-012, ADR-013)

Both print only `match` or `mismatch` (SHA-256 equality); no digest, path content or secret is shown. Run after 05:00, so today's 04:30 B2 snapshot holds the newest app backup.

1. **B2 → VM 120**: a root shell on VM 120, from the repo root (works in bash and fish): `rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.20 sudo -i'; rbw lock`. Paste the block (root reads the env file; `--no-cache` leaves restic's cache alone), then `exit`:
   ```
   ( set -euo pipefail; set -a; . /etc/offsite-backup.env; set +a
   d=(/opt/backups/vaultwarden/????-??-??/); f=${d[-1]}db.sqlite3; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
   restic --no-cache restore latest --host docker --include "$f" --target "$t" >/dev/null
   [ "$(sha256sum <"$t$f")" = "$(sha256sum <"$f")" ] && echo "b2-restore $(date -Is) match" || echo "b2-restore $(date -Is) mismatch" )
   ```
   The parentheses keep `set -e`, the exported secrets and the trap inside a subshell; the temp folder is removed when it ends.
2. **USB vs B2**, on the ExpertBook, agent idle, drive opened and mounted as in [backup-policy.md](../policies/backup-policy.md#usb-offline-copy-refresh-monthly-adr-013):
   `cd ~/homelab-iac && rbw unlock && scripts/usb-offline-copy.sh --restore-test /mnt/usbcopy/restic-homelab; rbw lock`, then unmount, close and detach as there. It prints `usb-offline-copy restore-test: <time> file=<path> result=match|mismatch`

## Pass criteria

| Check | Pass |
|---|---|
| CT restores and its service starts | `active` |
| Restored CT data | config hash = live, DB `integrity_check` = `ok` |
| Off-site source (after B-29) | restored file SHA-256 = local dump |
| Vaultwarden | login OK, known item present, count = live, DB `ok`, PC copy hash = VM |
| VM 120 archive | `zstd -t` OK |
| B2 copy (Part C.1) | `match` |
| USB copy vs B2 (Part C.2) | `result=match` |
| RTO | each part within the "same day" target; record the minutes |
| Cleanup | `pct status 999` = does not exist, temp folders gone, same day |

A failure is logged as it happened, then fixed; it is not retried until it passes and logged as a pass.

## Evidence template

One row in the [restore test log](../policies/backup-policy.md#restore-test-log) per part, plus one evidence entry (next free E-number) in [evidence-log.md](../evidence-log.md):

```
| E-xxx | YYYY-MM-DD | 11.1, 11.4, R-009 | Quarterly restore test: CT 117 from <local|off-site> dump to scratch CT 999; Vaultwarden app backup | Owner, root shell on pve; dump <file name, no path>; start/end times | CT: active, config hash = live, DB ok, RTO <n> min; off-site hash = local <yes|n/a>; Vaultwarden: login OK, item checked, count = live, PC hash = VM, RTO <n> min; VM 120 zstd -t OK; cleanup done <time> |
```
