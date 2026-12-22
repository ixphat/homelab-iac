# On-site session 2026-11-19 (Thursday, physical access)

Checklist for the jobs that need physical access to pve: BIOS, power-cut test, pve upgrade with reboot, router password, clients in the static range. Backlog B-18. Never do the pve upgrade or the power-cut test from off-site.

Log each part as its own evidence entry (next free E-number). pve commands run from an admin PC as `ssh -t phat@pve.<tailnet>.ts.net 'sudo …'`; keep a monitor and keyboard on pve for the BIOS and in case the tailnet doesn't come back.

## 0. Before the on-site session

- [ ] Nothing on pve still uncommitted or half-applied (`git status` clean, last check run shows no changes except the PVE upgrade)
- [ ] Gatus all green, healthchecks.io all up

## 1. Pre-checks (on site, before touching anything)

- [ ] On the PC on the LAN: Tailscale "use subnet routes" off (or Tailscale disconnected), else the PC loses the LAN while CT 113 is down (R-007). pve stays reachable over the tailnet directly
- [ ] Last nightly vzdump OK for every guest: `pvesh get /nodes/pve/tasks --typefilter vzdump --limit 3` (status OK) and healthchecks `vzdump` green
- [ ] Backup job still enabled: `pvesh get /cluster/backup`
- [ ] Every guest starts on boot: `grep -H onboot /etc/pve/qemu-server/120.conf /etc/pve/lxc/*.conf` shows `onboot: 1` for all 7 (fix in OpenTofu first if not)
- [ ] Pending packages recorded: `apt list --upgradable` (expect the ~10 PVE packages: pve-manager, pve-qemu-kvm, …) and `pveversion -v` (before)
- [ ] Not between 02:00 and 03:30 (Immich dumps, app backups, vzdump)

## 2. pve upgrade

- [ ] Check run from an admin PC: `ansible-playbook host.yml --tags upgrade --ask-vault-pass -K --check --diff` (in the usual ssh-agent wrapper); only the upgrade task should change
- [ ] Keep the admin PC awake and its terminal open for the whole upgrade run (a sleep or closed terminal kills apt mid-upgrade)
- [ ] Real run, same command without `--check`; the play warns that a reboot is needed (it never reboots itself)
- [ ] Reboot from the pve console or `sudo systemctl reboot`, and go straight into the BIOS (step 3)

## 3. BIOS (during that reboot)

- [ ] Restore on AC power loss / AC Recovery = **Power On**
- [ ] POST does not stop on warnings (no keyboard, fan or "press F1 to continue" halts; e.g. Halt On = No Errors)
- [ ] Note the BIOS version; photo of the changed pages for the evidence (no serial numbers)
- [ ] Save and boot

## 4. Post-checks (after the upgrade reboot)

- [ ] `pveversion -v` shows the new versions; `apt list --upgradable` empty for PVE packages
- [ ] `qm list` and `pct list`: all 7 guests running; `/mnt/data1tb` mounted (`findmnt /mnt/data1tb`)
- [ ] Gatus green, Alertmanager GuestDown/SiteDown resolved, healthchecks.io up
- [ ] Owner devices resolve through Pi-hole again (CT 114 up)

## 5. Power-cut test

Only after step 4 is green and a vzdump from last night is OK.

- [ ] Pull pve's power plug while idle (no backup running), wait 30 s, plug it back in; touch nothing else
- [ ] pve powers on by itself (AC Recovery) and boots without a keyboard press (POST)
- [ ] Repeat the step 4 checks; note the time from plug-in to Gatus all green
- [ ] Check filesystems came back clean: `journalctl -b -p err` on pve, no fsck errors for the data disk

## 6. Router and LAN (B-15, R-026)

- [ ] R-026: set a unique router admin password (generated in Vaultwarden, no longer than the form accepts), log out and log in again with the stored copy before closing the session; then close R-026
- [ ] B-15: in the router's DHCP client list identify the clients at .35 and .41; on those devices forget and rejoin the Wi-Fi so they lease in .50–.99; confirm the list has nothing in .11–.49, then close R-033's fix
- [ ] B-17a / E-062: with Tailscale subnet routes off, start Syncthing on the ExpertBook and confirm it connects in directly over the LAN: the VM's Syncthing shows it connected as `tcp-server` or `quic-server`, and `sudo iptables -L DOCKER-USER -v -n -x` on VM 120 shows packets on a 22000 rule

## 7. Afterwards

- [ ] Tailscale subnet routes back on for the PC when it leaves the LAN (R-007)
- [ ] Evidence entries for: pve upgrade, BIOS + power-cut test, router password, static range clear
- [ ] Still open (needs an IPv6-capable outside network, not the home LAN): router inbound IPv6 filtering test (R-032)

## Outcome (2026-11-19)

Run from the ExpertBook with the rbw command forms from CLAUDE.md; pve reached by `pve.<tailnet>.ts.net`, and by its 100.x address with `HostKeyAlias` once Tailscale DNS was off.

| Step | Result | Evidence |
|---|---|---|
| 1. Pre-checks | All green 17:09; subnet routes off on the ExpertBook | E-075 |
| 2. pve upgrade | 22 packages + kernel 7.0.14-30, `failed=0`; first reboot only checked the new kernel (one change per boot), BIOS on a later boot | E-075, E-076 |
| 3. BIOS | AC Recovery Power On, Continue on warnings, clock in UTC; CMOS clock was lost while unplugged, battery replaced | E-077 |
| 4. Post-checks | Green 20:11–20:13 | E-077 |
| 5. Power-cut test | Powered on by itself, Gatus green about 4 min after plug-in, data disk clean | E-078 |
| 6. Router and LAN | R-026 deferred to the owner's own router (B-25); B-15 done; Syncthing direct over the LAN proven | E-079, E-080 |
| Extra | Reboot without monitor and keyboard ended in a POST stop (memory), fixed with another RAM layout; 76 min outage | E-081, E-082, [INC-003](../incidents/INC-003-pve-post-failure-ram.md) |

Headless retest the same night: warm reboot and a power cut, both boot without monitor and keyboard (E-082). Afterwards the ExpertBook went back to normal: subnet routes on, `accept-dns=true`, pve reached by name again. Still open: the router's inbound IPv6 test (R-032, needs an outside IPv6 network). Lessons for the next on-site session: change one thing per boot; after a reboot judge Gatus by results newer than the boot; with pve down, use `tailscale set --accept-dns=false`, never turn Tailscale off.
