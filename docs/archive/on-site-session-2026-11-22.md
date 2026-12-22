# On-site session 2026-11-22 (Sunday–Monday, physical access)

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

## 3. Alloy on CT 117 (B-23 stage 2, Monday 2026-11-23)

First log shipper, CT 117 (Gatus) only. Do this after step 2 is green; plan in docs/log-management.md (Central shipping).

### 3a. Room on CT 117

- Browser: https://grafana.ixphat.xyz → Explore → Prometheus: `pve_memory_usage_bytes{id="lxc/117"} / pve_memory_size_bytes{id="lxc/117"}` below 0.6 (512 MB; Alloy needs ~60–100 MB). Above 0.6: stop, raise CT 117 to 768 MB via OpenTofu first (ADR-004).

### 3b. Check, then real run

```bash
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit gatus --tags alloy --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock
```

- Expect: `failed=0`; a few `ignored` on a fresh host (package, user and /etc/alloy don't exist in `--check`); diff shows the repo, pin, flags, drop-in and the config.
- Then the same line without `--check --diff` (owner). Expect `failed=0`, handler `Restart alloy` ran.

### 3c. Verify

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "pct exec 117 -- id alloy; pct exec 117 -- systemctl is-active alloy; pct exec 117 -- ss -tlnH sport = 12345"'; rbw lock
```

- Expect: `id` shows groups `alloy` and `systemd-journal` only (no `adm`); `active`; listener `127.0.0.1:12345` only.
- Browser: Grafana → Explore → Loki: `{host="gatus"}` shows lines from the last minutes, labels `job`, `unit`, `identifier`, `level` only. `{host="gatus"} |= "REDACTED"` may be empty (nothing to redact on Gatus); that is fine.
- `probe_success{job="blackbox-loki"}` still 1.
- Rollback: `scripts/rbw-pve-sudo "pct exec 117 -- systemctl disable --now alloy"` (same wrapper as 3c), remove `gatus` from group `alloy` in inventory.yml, commit.
- Evidence: next free E-number; B-23 row: "stage 2 started (CT 117)". CIS 8.2 stays 🟡 until every host ships.

## 4. After Alloy on CT 117 (Monday 2026-11-23)

In this order, each part only after the one before is green. Keep the no-go window (02:00–03:30). rbw locks after 300 s, so run each command on its own.

### 4a. Loki ruler (B-23 stage 3)

```bash
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit monitoring --skip-tags ssh --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock
```

- `--skip-tags ssh`: without it the guest baseline play also deploys 4d's SSH drop-in and TMOUT to CT 116, out of order (seen in the 2026-11-22 check).
- Expect: `failed=0`; diff shows `/etc/loki/rules/fake/homelab.yml` (three rules) and the ruler block in `loki.yml` (the owner's 2026-11-20 check: ok=55 changed=4). Stop if anything outside Loki changes.
- Then the same line without `--check --diff`. Loki restarts: wait for `probe_success{job="blackbox-loki"}` = 1 in Grafana → Explore → Prometheus, up to 20 min. `LokiNotReady` may fire meanwhile (20 min `for`); it must resolve.
- Rule errors:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "pct exec 116 -- journalctl -u loki --since -1h --no-pager | grep -i -e rule -e level=error | tail -n 30"'; rbw lock
```

- Expect: no `level=error` line naming a rule or `homelab.yml`. If one does: Loki keeps running without those rules (nothing else breaks); stop, fix in the repo, rerun 4a.

### 4b. host.yml: alloy drift check, pve SSH keepalive and idle timeout

```bash
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook host.yml --skip-tags upgrade --vault-password-file ../scripts/rbw-vault-pass --become-password-file ../scripts/rbw-become-pass --check --diff'; rbw lock
```

- Expect: `failed=0`; diff only in `/usr/local/sbin/homelab-check` (alloy group loop for `gatus`, B-13 token-expiry line), `/etc/ssh/sshd_config.d/10-hardening.conf` (`ClientAliveInterval 60`, `ClientAliveCountMax 3`) and the new `/etc/profile.d/idle-timeout.sh` (CIS 4.3, `TMOUT=900`). Stop on any other change and ask.
- Then the same line without `--check --diff`. Then check the result on pve:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "sshd -T | grep -i -e permitrootlogin -e passwordauthentication -e kbdinteractive -e clientalive; /usr/local/sbin/homelab-check && echo CHECK-RAN"'; rbw lock
```

- Expect: `permitrootlogin no`, `passwordauthentication no`, `kbdinteractiveauthentication no`, `clientaliveinterval 60`, `clientalivecountmax 3`; `CHECK-RAN` and no Discord message (a message means a real finding: read it).
- Idle timeout, typed (a new interactive login shell): `ssh -t phat@pve.tail35e118.ts.net 'bash -lic "readonly -p | grep TMOUT"'` → `declare -rx TMOUT="900"`. From now on an idle pve shell (SSH, console, GUI shell) closes after 15 min, by design: run long interactive work on pve in a fresh session or inside a tmux/screen started for it.

### 4c. SudoUnexpected safe trigger (ADR-004)

Typed (interactive sudo on pve):

```bash
ssh -t phat@pve.tail35e118.ts.net 'sudo pct exec 117 -- logger -t sudo "alerttest : TTY=pts/0 ; PWD=/root ; USER=root ; COMMAND=/bin/true"'
```

- Grafana → Explore → Loki: `{host="gatus", identifier="sudo"}` shows the `alerttest` line within a minute.
- Discord: `SudoUnexpected` firing for host `gatus` within about 5–10 min, then resolved after about 5 min more. Note both times for the evidence.
- AutheliaLoginFailures and PveSshNotFromTailnet need logs from CT 118 and pve: their triggers wait until Alloy ships from there (B-23 stage 2).

### 4d. Guest SSH hardening and idle timeout (`roles/base`, tag `ssh`)

Drop-in `/etc/ssh/sshd_config.d/10-hardening.conf`: key only, `PermitRootLogin prohibit-password` on CTs (Ansible logs in as root there), `no` on VM 120, `ClientAliveInterval 60`, `ClientAliveCountMax 3`; plus `/etc/profile.d/idle-timeout.sh` (CIS 4.3: `TMOUT=900`, readonly, interactive shells only). One host at a time, CT 117 first; tailscale (CT 113) last.

1. Open a second terminal and keep a typed session open on the host: `ssh root@192.168.1.17` (VM 120: `ssh phat@192.168.1.20`).
2. Check, then the same line without `--check --diff`:

```bash
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit gatus --tags ssh --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock
```

3. In the open session: `sshd -T | grep -i -e permitrootlogin -e passwordauthentication -e kbdinteractive -e clientalive` (VM 120: `sudo sshd -T …`). Expect the values above.
4. From a third terminal, a new key login must work: `ssh root@192.168.1.17 true`; a password-only login must be refused: `ssh -o PubkeyAuthentication=no root@192.168.1.17` → `Permission denied (publickey)`.
5. Idle timeout, in a new login: `ssh -t root@192.168.1.17 'bash -lic "readonly -p | grep TMOUT"'` (VM 120: `phat@192.168.1.20`) → `declare -rx TMOUT="900"`. The kept-open session started before the change, so it has no timeout.
   - CT 117 only, dash check (Debian's `/bin/sh`): `ssh root@192.168.1.17 'sh -lc "echo TMOUT=\${TMOUT-unset}"'` → exactly `TMOUT=unset`, no error line; `ssh -t root@192.168.1.17 'sh -lic ". /etc/profile.d/idle-timeout.sh; readonly -p | grep TMOUT"'` → one `readonly TMOUT=…900…` line (quote style may differ), no error (file sourced twice). Any dash error: stop the chain here.
6. Only then close the second session and repeat with `--limit` authelia, monitoring, pihole, caddy, docker, tailscale.

- Stop the chain at the first failure; fix or roll back that host before the next one.
- Locked out of a CT: from pve, `pct exec <id> -- rm /etc/ssh/sshd_config.d/10-hardening.conf` then `pct exec <id> -- systemctl restart ssh`. VM 120: the VM's console in the PVE GUI, same two commands with `sudo`.
- Restart, never reload, sshd on the CTs: it is socket-activated there and a reload (SIGHUP) kills it (CT 117, 2026-11-22, E-097).

### 4e. Evidence

One entry per part, next free E-number each: Loki ruler deployed (4a, journal clean, probe back to 1), host.yml drift check + pve keepalive (4b, `sshd -T` lines, check quiet), SudoUnexpected fired and resolved (4c, times), guest SSH hardening + idle timeout (4d, per host `sshd -T`, the refused password login and `TMOUT` readonly). Then: B-23 row stage 3 "deployed, SudoUnexpected proven"; CIS 4.3 ✅ only when pve and every guest show key-only SSH and `TMOUT` readonly (Monday) and the B-02 `scripts/pc-evidence.sh` run on the Fedora PC (admin PC session, 2026-11-24 to 2026-11-26) shows its screen/idle lock; until then 4.3 stays 🟡 (keepalive alone is not an idle timeout, see the report of 2026-11-20).

## 5. Loki readiness probe (B-26)

Deployed 2026-11-20 (E-088): confirm only, no playbook run.

- Browser: https://grafana.ixphat.xyz → Explore → Prometheus: `probe_success{job="blackbox-loki"}` is 1.
- No `LokiNotReady` alert in Discord after the VM 120 restart (Loki runs on CT 116, not VM 120; no log senders yet, B-23 stage 2).

## 6. Optional: RAM (INC-003 action 5)

Only if two matched 16 GB sticks were bought. Otherwise skip and write "INC-003 action 5 skipped, no RAM bought" in the outcome.

If done: one change per boot, monitor and keyboard attached, after step 2 is green. Power off cleanly (`systemctl poweroff` on the console), fit the two sticks in the slots the OptiPlex 5060 manual names for two DIMMs, first boot with monitor and keyboard, then a headless reboot as in E-082. Keep the old sticks; if POST hangs, put back the known-good layout (DIMM1 8G / DIMM2 8G / DIMM3 4G / DIMM4 4G). Note the time to Gatus green (about 3–4 min before).

## 7. Afterwards

- Evidence: E-089 for the VM 120 restart (QEMU before/after equality, outage time); the next free E-number for Alloy on CT 117 (step 3), then the step 4 entries (4e); Loki probe confirm as a follow-up sentence on E-088.
- Fill an Outcome table below like the 2026-11-19 runbook.

## Outcome (2026-11-22)

Run from the ExpertBook with the rbw command forms from CLAUDE.md, owner at home with monitor and keyboard on pve.

| Step | Result | Evidence |
|---|---|---|
| 1. Pre-check | Green 21:10–21:12: main up to date, `rbw sync` OK, VM 120 and CT 113–118 running, Gatus all green | E-089 |
| 2. VM 120 full stop/start | Clean shutdown and start 21:14:25–21:14:39 (14 s), no hard stop; exe no longer ` (deleted)`, `running-qemu` equal to the installed upstream version; no alert, Gatus green, vault loads, `rbw sync` OK | E-089 |
| 3. Alloy on CT 117 | Done 2026-11-22 22:22 (moved up from Monday): memory 0.125, Alloy 1.21.3-1 active, groups alloy + systemd-journal, UI 127.0.0.1 only, Gatus lines in Loki with the planned labels, probe 1 | E-093 |
| 4. After Alloy | Done 2026-11-22: 4a Loki ruler 22:32 (first check also showed 4d's ssh tasks on CT 116: stopped, runbook now `--skip-tags ssh`), 3 rules evaluated, probe down 15 s; 4b host.yml 22:39, `sshd -T` and TMOUT on pve OK, homelab-check quiet; 4c SudoUnexpected fired 22:45, resolved 22:50; 4d all 7 guests 22:54–23:18, CT 117 reload broke sshd (socket activation), restarted by hand, handler fixed (9aa222f) | E-094, E-095, E-096, E-097 |
| 5. Loki probe | Done 2026-11-22 about 23:21: probe 1, no LokiNotReady since the VM 120 restart | E-088 (follow-up) |
| 6. RAM | INC-003 action 5 skipped, no RAM bought | |

Extra (read-only, about 22:05): B-31 versions of Docker CE, Caddy, Tailscale and Pi-hole read on the hosts with an Ansible ad-hoc `dpkg-query`/`caddy version`/`pihole -v`; recorded in the B-31 row, nothing pinned yet.

Extra (task 9, 23:24–23:38): B-31 digest pins for vaultwarden and syncthing deployed to VM 120 (`services.yml --limit docker`); same images, only those two containers recreated; Vaultwarden login, `rbw sync` and `syncthing-check` OK; Syncthing GUI login not shown (B-37). E-098.

Extra (B-37, 23:41–23:55): Syncthing GUI password on VM 120 rotated (none of the saved passwords belonged to it), only syncthing restarted, login proven. E-099.
