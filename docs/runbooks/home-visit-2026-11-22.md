# Home visit 2026-11-22 (Sunday–Monday, physical access)

Admin PC: ExpertBook (Fedora WSL, bash). Tailscale runs on Windows only; Tailscale commands go in a Windows terminal, never in WSL. Monitor and keyboard on pve available. Log each part as its own evidence entry (next free E-number).

**No-go window 02:00–03:30:** Immich dumps (02:00), app backups (02:30/02:35), vzdump (03:00). Do not stop VM 120 or reboot pve then.

## 1. Pre-check

```bash
cd ~/homelab-iac && git pull --ff-only && git status -sb && rbw unlock && rbw sync && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "free -m; qm list; pct list"'; rbw lock
```

- Expect: `## main...origin/main` with nothing after it; `free -m` printed (note the `available` column for evidence); `qm list` shows 120 `running`, `pct list` shows 113–118 `running`.
- Browser: https://status.ixphat.xyz all green, results newer than now minus 5 min.
- Stop if: pull is not a fast-forward, `rbw sync` fails (Vaultwarden must be up now: rbw only works from its cache while VM 120 is down), or anything is red.

## 2. VM 120 full stop/start (E-086)

E-086 upgraded `pve-qemu-kvm` on pve while VM 120 kept running; it still runs the old QEMU binary. A reboot inside the guest is not enough; the QEMU process must restart. VM 120 hosts Vaultwarden, Immich, ezBookkeeping, Syncthing and Homepage: expect SiteDown/GuestDown alerts in Discord if it is down longer than 5 min.

### 2a. Record the "before" state

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "pveversion -v | grep pve-qemu-kvm; qm status 120 --verbose | grep running-qemu; readlink /proc/\$(cat /run/qemu-server/120.pid)/exe; grep pve-qemu-kvm /var/log/apt/history.log | tail -n 4"'; rbw lock
```

- Expect: the installed `pve-qemu-kvm` version; `running-qemu`; the exe path ending in ` (deleted)` (the binary on disk was replaced after the VM started); the last `Upgrade:` line names `pve-qemu-kvm:amd64 (<old>, <new>)` among other packages (note the old one, it is the rollback target).
- Stop if: no ` (deleted)` and `running-qemu` already matches the installed version: VM 120 was already restarted, skip to 3.

### 2b. Clean shutdown and start

The command runs `rbw sync` first: Vaultwarden lives on VM 120, so this is the last chance to refresh rbw's cache before it goes down.

```bash
cd ~/homelab-iac && rbw unlock && rbw sync && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "qm shutdown 120 --timeout 300 && qm start 120 && qm status 120"'; rbw lock
```

- `protection` only blocks delete, not stop/start. `qm shutdown` sends ACPI and waits up to 5 min; without `--forceStop` it never kills the VM, and `&&` means no start runs after a failed shutdown.
- Expect: `status: running` after 1–2 min.
- If the shutdown times out: wait 5 min, run 2b again once without `rbw sync &&` (Vaultwarden may already be stopping). Only if it still hangs: on the pve console `qm stop 120` (hard stop; Postgres and SQLite recover from their journals, the 02:00/02:30 dumps are the fallback), then `qm start 120`.

### 2c. Record the "after" state

Run the 2a command again. `rbw unlock` works offline from its cache, so it does not need Vaultwarden; if it fails anyway, type the same checks at the pve console with `sudo`.

- Expect: the exe path without ` (deleted)`; `running-qemu` equal to the installed `pve-qemu-kvm` upstream version (compare by equality, both lines in the evidence).
- Browser: https://status.ixphat.xyz green within about 5 min (Immich ML can take longer to load); Discord alerts resolve; https://vault.ixphat.xyz loads.
- Then `rbw unlock && rbw sync; rbw lock` once more (proves Vaultwarden answers).

### 2d. If VM 120 does not come back (pve console)

Log in on the console, then:

- `qm status 120` and `qm start 120`: read the error text.
- `findmnt /mnt/data1tb`: the virtiofs shares live there; if it is not mounted, virtiofsd cannot start. Mount it (`mount /mnt/data1tb`, fstab entry). Never format, partition or wipe it.
- `journalctl -b -p warning --no-pager | tail -50` and the task log of the start in the PVE GUI (Tasks).
- `qm config 120`: virtiofs entries match `pve_dir_mappings`; nothing edited by hand.
- VM runs but no services: wait 10 min, then from the ExpertBook `ssh phat@192.168.1.20 sudo docker ps` (typed) and the VM's console in the PVE GUI.
- New QEMU will not start any VM: roll back with the old version from 2a, typed: `ssh -t phat@pve.tail35e118.ts.net 'sudo apt install pve-qemu-kvm=<old version>'` (from `/var/cache/apt/archives`), then 2b. Open an incident (INC-004) if this happens.

## 3. Loki readiness probe (B-26)

Deployed 2026-11-20 (E-088): confirm only, no playbook run.

- Browser: https://grafana.ixphat.xyz → Explore → Prometheus: `probe_success{job="blackbox-loki"}` is 1.
- No `LokiNotReady` alert in Discord after the VM 120 restart (Loki runs on CT 116, not VM 120; no log senders yet, B-23 stage 2).

## 4. Optional: RAM (INC-003 action 5)

Only if two matched 16 GB sticks were bought. Otherwise skip and write "INC-003 action 5 skipped, no RAM bought" in the outcome.

If done: one change per boot, monitor and keyboard attached, after step 2 is green. Power off cleanly (`systemctl poweroff` on the console), fit the two sticks in the slots the OptiPlex 5060 manual names for two DIMMs, first boot with monitor and keyboard, then a headless reboot as in E-082. Keep the old sticks; if POST hangs, put back the known-good layout (DIMM1 8G / DIMM2 8G / DIMM3 4G / DIMM4 4G). Note the time to Gatus green (about 3–4 min before).

## 5. Afterwards

- Evidence: E-089 for the VM 120 restart (QEMU before/after equality, outage time); Loki probe confirm as a follow-up sentence on E-088.
- Fill an Outcome table below like the 2026-11-19 runbook.
