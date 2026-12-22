# pve upgrade with reboot (B-42)

Upgrades the 28 packages pending on pve (read 2026-11-23: 20 from the Debian 13 point release, 8 from pve-no-subscription) and reboots pve, because `intel-microcode` and libc only take effect after a reboot. Prepared 2026-11-23; **run 2026-11-23 22:21–22:38** ([E-118](../evidence-log.md)), with the fixes found that night folded in below.

- **On site only**, with monitor and keyboard on pve (docs/archive/on-site-session-2026-11-19 rule: never upgrade or reboot pve from off-site). Admin PC: ExpertBook (bash). Tailscale commands go in a Windows terminal, never in WSL.
- **No-go window 02:00–03:30:** Immich dumps (02:00), app backups (02:30/02:35), vzdump (03:00). Start before 01:00 at the latest: the reboot plus Loki's cold start takes about 20 min.
- Keep the full output of every command (`tee` below) for the evidence entry (next free E-number on the day).
- The agent may run the read-only checks marked *agent* (Gatus API, Loki, Prometheus through a tunnel); everything on pve is run by the owner.

## Package list (read 2026-11-23)

Read on pve with `apt list --upgradable` at 19:36 (owner). No kernel, ZFS or pve-cluster package.

**Debian 13 point release (20):**

| Package | From | To |
|---|---|---|
| `base-files` | 13.8+deb13u7 | 13.8+deb13u8 |
| `dhcpcd-base` | 1:10.1.0-11+deb13u4 | 1:10.1.0-11+deb13u5 |
| `intel-microcode` | 3.20251111.1~deb13u1 | 3.20260925.1~deb13u1 |
| `libc-bin` | 2.41-12+deb13u4 | 2.41-12+deb13u5 |
| `libc-l10n` | 2.41-12+deb13u4 | 2.41-12+deb13u5 |
| `libc6` | 2.41-12+deb13u4 | 2.41-12+deb13u5 |
| `libefiboot1t64` | 38-3.1+b1 | 38-3.1+deb13u1 |
| `libefivar1t64` | 38-3.1+b1 | 38-3.1+deb13u1 |
| `libfreetype6` | 2.13.3+dfsg-1+deb13u1 | 2.13.3+dfsg-1+deb13u2 |
| `libisns0t64` | 0.101-1+b1 | 0.101-1+deb13u1 |
| `libnet-dns-perl` | 1.56-0+deb13u1 | 1.57-0+deb13u1 |
| `libnghttp2-14` | 1.64.0-1.1+deb13u1 | 1.64.0-1.1+deb13u2 |
| `libssl3t64` | 3.5.7-1~deb13u3 | 3.5.9-1~deb13u1 |
| `libtemplate-perl` | 2.27-1+b8 | 2.27-1+deb13u1 |
| `libwww-perl` | 6.78-1 | 6.78-1+deb13u1 |
| `locales` | 2.41-12+deb13u4 | 2.41-12+deb13u5 |
| `openssl-provider-legacy` | 3.5.7-1~deb13u3 | 3.5.9-1~deb13u1 |
| `openssl` | 3.5.7-1~deb13u3 | 3.5.9-1~deb13u1 |
| `rsync` | 3.5.0+ds1-0+deb13u1 | 3.5.0+ds1-0+deb13u2 |
| `sudo` | 1.9.16p2-3+deb13u2 | 1.9.16p2-3+deb13u5 |

**pve-no-subscription (8):**

| Package | From | To |
|---|---|---|
| `librrd8t64` | 1.7.2-4.2+pve4 | 1.7.2-4.2+pve5 |
| `librrds-perl` | 1.7.2-4.2+pve4 | 1.7.2-4.2+pve5 |
| `proxmox-firewall` | 1.2.5 | 1.2.6 |
| `pve-qemu-kvm` | 11.1.3-3 | 11.1.3-4 |
| `rrdcached` | 1.7.2-4.2+pve4 | 1.7.2-4.2+pve5 |
| `swtpm-libs` | 0.10.2+pve2 | 0.10.2+pve3 |
| `swtpm-tools` | 0.10.2+pve2 | 0.10.2+pve3 |
| `swtpm` | 0.10.2+pve2 | 0.10.2+pve3 |

If the list on the day differs (new point release, new PVE build), record the new list in the evidence, re-read this runbook's rollback section for any new package class, and continue only if nothing new is a kernel, ZFS or a pve-cluster/pmxcfs package. Otherwise stop and ask the advisor.

## 1. Pre-check

```bash
cd ~/homelab-iac && git pull --ff-only && git status -sb && rbw unlock && rbw sync && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "date +%T; free -m; qm list; pct list; qm listsnapshot 120; grep -H onboot /etc/pve/qemu-server/120.conf /etc/pve/lxc/*.conf; pvesh get /nodes/pve/tasks --typefilter vzdump --limit 3; pgrep -a vzdump || echo no-vzdump-running; findmnt /mnt/data1tb; lvs -o lv_name,data_percent,metadata_percent,lv_size pve/data; pvesm status; grep -m1 microcode /proc/cpuinfo; pve-firewall status; systemctl is-active proxmox-firewall || true; dpkg-query -W sudo openssl libssl3t64 libc6 intel-microcode pve-qemu-kvm proxmox-firewall pve-firewall; pveversion -v; apt-get update -q; apt list --upgradable; date +%T"' 2>&1 | tee ~/b42-pre.log; rbw lock
```

- Expect: `## main...origin/main` and nothing after it; time outside 01:00–03:30; `free -m` (note `available`); 120 and 113–118 `running`; VM 120 snapshots: only `current` (`pre-b38` deleted beforehand); `onboot: 1` on all 7; the last vzdump task (03:00 today) `OK`, and healthchecks.io check `vzdump` green (the hook pings it only when every guest succeeded); `no-vzdump-running`; `/mnt/data1tb` mounted; thin pool `pve/data` data % and metadata % (note them) and whether LVM prints an overcommit WARNING; microcode revision (note it); `apt list --upgradable` = the list above.
- `apt-get update` first: the real run refreshes the cache (`update_cache`), so the list must come from a fresh cache, or the real run can install more than was reviewed (and `--check` shows the upgrade as `ok`, E-086). It only refreshes the package index.
- *Agent:* Gatus API 18/18 green; Loki `/ready`; `count(ALERTS{alertstate="firing", alertname!="Watchdog"})` = 0.
- Backup point: the nightly vzdump of all 7 guests (job `nightly`, storage `backup-hdd`) is the restore point, as in E-075. A pve upgrade does not touch guest disks, so no extra guest snapshots are taken. pve itself has no snapshot: rollback is per package (section 5).
- Stop if: pull is not a fast-forward, `rbw sync` fails (rbw must have a fresh cache: Vaultwarden is down during the reboot), last vzdump not OK, a vzdump is running, anything in Gatus is red, an alert is firing, thin pool data ≥ 85 % or metadata ≥ 80 %, or the package list has a stop-class package (above).
- Gate: the real run (2b) starts only after the agent says GO, once every pre-check answer is in (incl. the owner's healthchecks.io and Discord answers); on 2026-11-23 that answer came after the real run had started (deviation, E-118).

### 1b. Firewall baseline (read-only)

`proxmox-firewall` (nftables daemon) is `active` and `enabled` on pve while unused (read 2026-11-23): it only applies rules with `nftables: 1` in host.fw. Record the state before apt touches it, so 4c compares against it:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "date +%T; pve-firewall status; systemctl is-active proxmox-firewall || true; systemctl is-enabled proxmox-firewall || true; grep -i nftables /etc/pve/nodes/pve/host.fw || echo no-nftables-line; nft list tables; pve-firewall localnet; iptables -S PVEFW-HOST-IN; cat /etc/pve/nodes/pve/host.fw; date +%T"' 2>&1 | tee ~/b42-fw-pre.log; rbw lock
```

## 2. Upgrade (host.yml, tag `upgrade`)

On the PC at home first: Tailscale "use subnet routes" off (R-007), since CT 113 goes down with the reboot. pve stays reachable over the tailnet directly.

### 2a. Check

```bash
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook host.yml --limit pve --tags upgrade --vault-password-file ../scripts/rbw-vault-pass --become-password-file ../scripts/rbw-become-pass --check --diff' 2>&1 | tee ~/b42-check.log; rbw lock
```

- Expect: `failed=0`; only `Apt full-upgrade` changed; its diff lists exactly the 28 packages, 0 removed. Any removal, or a package outside the list: stop.

### 2b. Real run

Keep the PC awake and the terminal open until the recap (a closed terminal kills apt mid-upgrade).

```bash
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook host.yml --limit pve --tags upgrade --vault-password-file ../scripts/rbw-vault-pass --become-password-file ../scripts/rbw-become-pass' 2>&1 | tee ~/b42-real.log; rbw lock
```

- Expect: same recap as the check. "REBOOT NEEDED" only prints for a new kernel; reboot anyway (microcode, libc).
- Then, still before the reboot: `dpkg --audit` empty and `apt list --upgradable` empty:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "date +%T; echo AUDIT-START; dpkg --audit; echo AUDIT-END; apt list --upgradable; tail -n 6 /var/log/apt/history.log; dpkg-query -W sudo openssl libssl3t64 libc6 intel-microcode pve-qemu-kvm proxmox-firewall pve-firewall; pve-firewall status; systemctl is-active proxmox-firewall || true; nft list tables; qm status 120 --verbose | grep running-qemu; readlink /proc/\$(cat /run/qemu-server/120.pid)/exe; pveversion -v; date +%T"' 2>&1 | tee ~/b42-after-apt.log; rbw lock
```

- Stop if `dpkg --audit` prints anything: fix that at the console before rebooting (`dpkg --configure -a`), never reboot with half-configured packages.

## 3. Reboot

```bash
cd ~/homelab-iac && rbw unlock && rbw sync && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "date +%T; systemctl reboot"' 2>&1 | tee ~/b42-reboot.log; rbw lock
```

- Note the time. Watch the console: boot menu, kernel, no POST halt. pve answers SSH after ~2 min; guests start by `onboot`; expect GuestDown/SiteDown in Discord, resolving by themselves.
- Wait for Loki: it needed ~14–16 min after earlier cold boots (LokiNotReady fires only after 20 min); on 2026-11-23 it was ready about 1 min after pve booted (E-118). *Agent* polls `/ready` and Gatus until 18/18.
- Tailnet rule: no tailnet to pve 10 min after the reboot → owner starts the console checks below; 20 min → STOP and report to the advisor.
- If pve does not come back: console. `journalctl -b -p err`, `systemctl --failed`, `findmnt /mnt/data1tb` (never format, partition or wipe it). Locked out of SSH/GUI: `pve-firewall stop` at the console (break-glass, CLAUDE.md), then section 4c.
- Optional, not part of B-42: a vsock device for VM 120 would stop the `systemd-ssh-generator` "AF_VSOCK CID" errors (~11/day, accepted in E-115). It needs a full VM stop/start, which this reboot gives; decide and prepare it as its own change before step 3, otherwise skip. **Skipped 2026-11-23, decided by advisor** (B-42 kept to the 28 packages).

## 4. Post-checks

### 4a. Versions and reboot effects

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "date +%T; uptime; uname -r; qm list; pct list; systemctl --failed --no-legend; dpkg-query -W sudo openssl libssl3t64 libc6 intel-microcode pve-qemu-kvm proxmox-firewall pve-firewall; journalctl -k -b --no-pager | grep -i microcode; grep -m1 microcode /proc/cpuinfo; qm status 120 --verbose | grep running-qemu; readlink /proc/\$(cat /run/qemu-server/120.pid)/exe; findmnt /mnt/data1tb; pve-firewall status; systemctl is-active proxmox-firewall || true; systemctl is-enabled proxmox-firewall || true; grep -i nftables /etc/pve/nodes/pve/host.fw || echo no-nftables-line; nft list tables; pve-firewall localnet; iptables -S PVEFW-HOST-IN; cat /etc/pve/nodes/pve/host.fw; pct exec 116 -- curl -s -G http://127.0.0.1:9090/api/v1/query --data-urlencode \"query=count(up==1)\"; echo; pct exec 116 -- curl -s -G http://127.0.0.1:9090/api/v1/query --data-urlencode \"query=up==0\"; echo; pct exec 116 -- curl -s -G http://127.0.0.1:9090/api/v1/query --data-urlencode \"query=count by (alertname, alertstate) (ALERTS)\"; echo; date +%T"' 2>&1 | tee ~/b42-post.log; rbw lock
```

- Expect: uptime matches the reboot; all 7 guests `running`; `sudo`, `openssl`/`libssl3t64`, `libc6`, `intel-microcode` at the new versions from the list; the kernel log shows `microcode: Current revision` / `Updated early from` and the revision equals `/proc/cpuinfo` (it changes only if the new package carries a newer blob for this CPU: on 2026-11-23 it stayed 0xfa, BIOS 0xf4); no failed units; `running-qemu` equal to the installed `pve-qemu-kvm` (11.1.3-4 upstream part) and the exe path **without** ` (deleted)`, so VM 120 runs the new QEMU after the reboot; `/mnt/data1tb` mounted.

### 4b. Services

- *Agent:* Gatus 18/18, Loki `/ready`, Loki has lines from all 8 hosts since the reboot, Prometheus 16/16 targets up and only Watchdog firing (read by the 4a command on CT 116, no tunnel needed); healthchecks.io all up.
- Owner devices resolve through Pi-hole again; Tailscale "use subnet routes" back on.

### 4c. Firewall (B-10), read-only

`proxmox-firewall` (the nftables daemon) is upgraded too, but pve uses the classic `pve-firewall` (no `nftables: 1` in host.fw), so check both stay as in the 1b baseline. Read from the 4a output; compare with `diff` against `~/b42-fw-pre.log`.

- Expect: `Status: enabled/running`; `proxmox-firewall` same state as in 1b (`active`, `enabled`), still no `nftables` line in host.fw and `nft list tables` empty; localnet = pve's own IP only; `PVEFW-HOST-IN` accepts tcp 22, 443, 8006 only on `-i tailscale0`, tcp 8006, 9100 only from 192.168.1.16, udp 41641, icmp, then drops; host.fw unchanged from `host.yml` step 9.
- *Agent:* from the ExpertBook over the tailnet (not the LAN), the GUI at `https://pve.<tailnet>.ts.net` answers; Prometheus target `pve` (pve-exporter) and node_exporter on pve up, so .16 still reaches 8006/9100.
- Stop if: any LAN-wide accept for 22/8006, an `nftables` line in host.fw or any nft table, a rule set or `PVESIG` different from 1b, or the firewall is stopped. Open an incident (next INC number).

## 5. Rollback per package class

Only for a package that breaks something; pve has no whole-system rollback. Old .debs are in `/var/cache/apt/archives`; take the old versions from `/var/log/apt/history.log` (`Upgrade:` line). Commands are typed at the console or with `ssh -t phat@pve.<tailnet>.ts.net 'sudo …'`.

| Class | Symptom | Rollback |
|---|---|---|
| `pve-qemu-kvm` | VMs fail to start | `apt install pve-qemu-kvm=<old>`, then VM 120 full stop/start (on-site-session-2026-11-22 2b) |
| `proxmox-firewall`, `pve-firewall` | Lockout, or rules not as in 4c | Console `pve-firewall stop`; `apt install <pkg>=<old>`; `pve-firewall start`; recheck 4c |
| `librrd8t64`, `librrds-perl`, `rrdcached`; `swtpm*` | GUI graphs empty; a VM with a TPM fails to start (none today) | `apt install <pkg>=<old>` for the whole trio, `systemctl restart rrdcached pvestatd` |
| `intel-microcode` | Boot hang or MCE errors | At the boot menu add `dis_ucode_ldr` once, then `apt install intel-microcode=<old>` and reboot |
| Kernel (only if on the day's list) | Does not boot | Pick the previous kernel in the boot menu; `proxmox-boot-tool kernel pin <old>` until fixed |
| libc6, openssl, sudo and other Debian point-release packages | Service failures | No downgrade of libc6 (unsupported). One other package: `apt install <pkg>=<old>`. Otherwise restore guests from vzdump only if they are affected; pve itself is fixed forward |

Any rollback = incident entry (next INC number) and an evidence line.

## 6. Stop conditions (whole runbook)

- Before step 2: anything listed under 1.
- Check run: removal, unexpected package, or a change outside `Apt full-upgrade`.
- After apt: `dpkg --audit` not empty.
- After the reboot: pve not back on the tailnet in 20 min (console checks from 10 min, section 3), a guest not running after 10 min, `/mnt/data1tb` not mounted, Loki not ready after 25 min, Gatus not 18/18 after 25 min, any firewall deviation in 4c.
- Clock: it is past 01:00 before step 2b, or a step would run inside 02:00–03:30.

## 7. Evidence

One entry (next free E-number), CIS 7.3, 7.4, B-42: pre-check output (packages before, vzdump OK, free RAM), check and real-run recaps (logs kept), `dpkg --audit` empty, reboot time, time until Loki ready and Gatus 18/18, versions after (sudo, openssl, libc6, intel-microcode, pve-qemu-kvm, proxmox-firewall), microcode revision before → after, `running-qemu` equals installed, firewall 4c output (rules, not IPs beyond the documented .16), any deviation. Then close B-42 in the backlog.
