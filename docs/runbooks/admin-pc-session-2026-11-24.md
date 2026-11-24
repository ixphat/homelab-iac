# Admin PC session 2026-11-24 (Fedora PC, fish)

Goal: the Fedora PC works with the new `ops` password (E-083) and its SSH passphrase comes from rbw (ADR-005); then append the Fedora line to E-087. Commands below are fish-safe: anything with bash syntax sits inside `bash -c '…'`. Unlock rbw only while no Claude Code task runs, and lock it right after (R-028).

## 1. Pull and re-login to rbw

The `ops` master password changed on 2026-11-20, so the local rbw copy is stale: purge it and log in again (master password + TOTP).

```fish
cd ~/homelab-iac && git pull --ff-only && rbw purge && rbw login && rbw sync && rbw list | grep -c '^homelab-'; rbw lock
```

- Expect: fast-forward to the latest main; `rbw login` accepts the new password; the count prints `7`.
- Stop if: login fails (check `rbw config show` points at the Vaultwarden URL and the `ops` account; never paste either into the chat), or the count is not 7 (compare names with docs/runbooks/rbw.md, item names only).

## 1b. Syncthing: Fedora PC as second receiver (R-046)

Added 2026-11-23: VM 120 has only `expertbook` as a device (E-100), so the ExpertBook holds the only off-pve copy. VM 120 has no route to the tailnet, so this PC always dials VM 120, never the other way.

1. On this PC, in its Syncthing GUI (http://127.0.0.1:8384): Actions → Show ID, keep it at hand.
2. Tunnel to VM 120's GUI (runs until Ctrl-C): `rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -N -L 8385:127.0.0.1:8384 phat@192.168.1.20'`, then open http://127.0.0.1:8385 (8385: this PC's own GUI uses 8384). Note `camellia`'s Global State size (must fit this PC's free space in /home). Add the Fedora PC's device ID, name `fedora`, address `dynamic`; share `camellia` and `backups` with it. Copy VM 120's own ID (Actions → Show ID), then close the tunnel.
3. Back on this PC (changed 2026-11-24): `scripts/syncthing-receiver.sh <VM 120 ID>` adds device `docker` with the static address `tcp://192.168.1.20:22000` (discovery is off on VM 120, so not `dynamic`) and both folders in `~/homelab-sync` (LUKS disk, outside the repo): **Receive Only**, **Ignore Delete**, **Staggered** versioning 365 days, each created in one call with these settings, so no sync starts without them. Re-running it changes nothing; it refuses a folder that already exists with other settings. Do not accept the folder offers in the GUI: the script's folders answer them.
- Expect: both folders reach 100% (camellia is large: the first copy runs over Tailscale for hours). The agent then reruns the E-100 read-only dump and logs the evidence; R-046 closes.
- Linger: Syncthing here is a user service, so it only runs without a login (and after a reboot until someone logs in) while linger is on. Check: `loginctl show-user $USER -p Linger` → `Linger=yes` (seen 2026-11-24, E-120); if `no`: `sudo loginctl enable-linger $USER`. `syncthing-receiver.sh` does not set it.
- Stop if: a folder shows Send & Receive, or VM 120 shows the folder as anything but Send Only.

## 2. SSH passphrase from rbw, access test

### 2a. Item names and key fingerprint

```fish
cd ~/homelab-iac && set -Ux HOMELAB_RBW_SSH_ITEM homelab-ssh-fedora && set -Ux HOMELAB_RBW_TOKEN_ITEM homelab-pve-token-fedora && ssh-keygen -lf ~/.ssh/id_ed25519.pub
```

- Expect: `256 SHA256:k/kx3ZL8… phat@fedora (ED25519)`.
- Stop if: the fingerprint starts differently (wrong key file; every host only knows `k/kx3ZL8…` for this PC, E-085).

### 2b. rbw-ssh-add, 8 hosts, pve sudo

```fish
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && ssh-add -l && for h in phat@pve.tail35e118.ts.net root@192.168.1.1{3..8} phat@192.168.1.20; do ssh -o BatchMode=yes "$h" true && echo "OK $h" || echo "FAIL $h"; done; scripts/rbw-pve-sudo "id -u"'; rbw lock
```

- Expect: `Identity added: … (phat@fedora)`, `Lifetime set to 00:30:00`; `ssh-add -l` shows `SHA256:k/kx3ZL8…`; 8 lines `OK …` (pve, CT 113–118, VM 120); last line `0`. No passphrase or sudo prompt.
- Stop if: `rbw-ssh-add` fails (one wrong passphrase and it gives up: check `homelab-ssh-fedora` against paper section C, test with a typed `ssh-add`, fix the item, `rbw sync`); any `FAIL` (a host-key prompt counts as FAIL under BatchMode: connect once by hand and compare the key); `rbw-pve-sudo` prints anything but `0` (`homelab-pve-sudo` stale: `rbw sync`).

## 3. Ansible check from this PC

Gatus needs the pinned build on this controller first:

```fish
cd ~/homelab-iac && bash -c 'test "$(sha256sum < build/gatus | cut -d" " -f1)" = "$(sed -n "s/^gatus_sha256: \([0-9a-f]*\).*/\1/p" ansible/roles/gatus/defaults/main.yml)" && echo MATCH || echo MISMATCH'
```

- Expect: `MATCH`. If `MISMATCH` or no file: run `scripts/build-gatus.sh` twice (hashes must match, R-031), then repeat.

```fish
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit gatus --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock
```

- Expect: `PLAY RECAP` for gatus with `unreachable=0 failed=0` (`changed` should be 0; anything else: stop and show the diff in the chat).
- Stop if: the vault password is refused (`homelab-ansible-vault` stale: `rbw sync`).

### 3b. Optional (added 2026-11-21, B-31): tool versions on this PC

Read-only. `terraform/versions.tf` now requires exactly `= 1.13.9`, so any other tofu refuses to run; `ansible/requirements.yml` pins the versions CI tested.

```fish
cd ~/homelab-iac && tofu version | head -1; ansible-galaxy collection list 2>/dev/null | grep -E '^(ansible\.posix|community\.(docker|general)) '
```

- Expect: `OpenTofu v1.13.9`; ansible.posix 2.2.2, community.docker 5.4.0, community.general 14.0.1. Anything else: note it in the chat. Nothing in this session needs tofu, so don't change it today.

## 4. Evidence

Append a line to E-087 in docs/evidence-log.md (append-only): date, Fedora PC (fish), steps 1–3, fingerprint prefix `SHA256:k/kx3ZL8…`, 8/8 OK, `id -u` = `0`, the gatus recap. Remove "Fedora PC test pending" only by appending "Fedora PC tested 2026-11-24", never by editing the old text.

## B-29. Off-site copy target (ADR-006)

The Fedora PC receives pve's weekly restic push. Files: admin-pc/fedora/rest-server/ (pinned binary, hardened unit, tailnet IP only). Steps 1–3 above first. Never run rbw or sudo while a Claude Code task runs.

### B29.1 HDD mount (read-only)

Find the HDD (`ROTA` 1, about 1 TB) and its mount point:

```fish
cd ~/homelab-iac && git pull --ff-only && lsblk -o NAME,SIZE,ROTA,FSTYPE,MOUNTPOINTS
```

Put that mount point in place of `<mount point>` (a universal variable, like the `HOMELAB_RBW_*` ones; not a secret):

```fish
cd ~/homelab-iac && set -Ux HOMELAB_OFFSITE_HDD <mount point> && findmnt $HOMELAB_OFFSITE_HDD && findmnt --fstab $HOMELAB_OFFSITE_HDD && df -h $HOMELAB_OFFSITE_HDD
```

- Expect: the HDD at that path, listed in fstab (so it comes back after a reboot), well over 400 GB free. Tell the chat the mount point (not a secret) for the evidence entry.
- Stop if: the HDD has no mount point, is not in fstab, or sits under /home (the unit's `ProtectHome` hides it; install.sh refuses it). Never format or repartition the HDD for this: it is the owner's call and not part of B-29.

### B29.2 Two secrets (Vaultwarden, browser)

- In the main Vaultwarden account, generate two passwords: 40 characters, letters and digits only (host.yml refuses anything else). Items: `offsite-restic-repo` (restic repo password) and `offsite-rest-server-pve` (rest-server user `pve`).
- Copy both to paper section B at once (INC-001). They are typed (pasted) into prompts below, which is their first test.

### B29.3 Install (sudo typed)

```fish
cd ~/homelab-iac && sudo HOMELAB_OFFSITE_HDD=$HOMELAB_OFFSITE_HDD bash admin-pc/fedora/rest-server/install.sh
```

- Expect: dnf installs restic and httpd-tools; `…/rs.tgz: OK`; last line `rest-server version rest-server 0.14.0 …`.
- Stop if: `FAILED` on the checksum (do not install; report in chat), or any `…: stop` line (variable empty, not a mount point, under /home).

### B29.4 Login and repo

`htpasswd` asks for the `offsite-rest-server-pve` password twice; `restic init` asks for the `offsite-restic-repo` password twice.

```fish
cd ~/homelab-iac && sudo htpasswd -B -C 12 -c /etc/rest-server/htpasswd pve && sudo chown root:rest-server /etc/rest-server/htpasswd && sudo chmod 0640 /etc/rest-server/htpasswd && sudo -u rest-server restic init --no-cache --repo $HOMELAB_OFFSITE_HDD/rest-server/pve
```

- Expect: `Adding password for user pve`; `created restic repository … at <mount point>/rest-server/pve`.
- The repo folder must be `pve` (`--private-repos`: user `pve` reaches only `/pve/`, matching `offsite_repo` in group_vars).

### B29.5 Start, local check

```fish
cd ~/homelab-iac && sudo systemctl enable --now rest-server && systemctl is-active rest-server && ss -ltnH 'sport = :8000'
```

- Expect: `active`; exactly one `LISTEN` line on `100.106.181.19:8000` (not `0.0.0.0`, `*` or `[::]`).
- Stop if: `failed` (`journalctl -u rest-server -n 30` into the chat; no secret is logged). `permission denied` on the data path: the mount point itself must let others traverse (`o+x`).

### B29.6 Checks by the agent (read-only), firewalld only if needed

Since B-44 (E-125) `tailscale0` sits in its own zone `tailnet` (target default = reject, nothing open), so expect the ExpertBook timeout and the firewalld step below; `tailnet` holds no LAN interface.

Tell Claude Code (here and on ExpertBook) to run: `curl -s -o /dev/null -w '%{http_code}\n' http://100.106.181.19:8000/pve/config` (expect `401`, no login sent) and, on this PC only, the same against `127.0.0.1:8000` (expect connection refused: not bound there). A timeout from ExpertBook (while the Fedora PC's own check gives `401`) means firewalld drops 8000/tcp on `tailscale0`. Find that interface's zone and open the port in **that zone only**, permanently; never in `public` (if `tailscale0` falls in `public`, stop and report instead):

```fish
cd ~/homelab-iac && set z (firewall-cmd --get-zone-of-interface=tailscale0; or firewall-cmd --get-default-zone) && echo "zone: $z" && test "$z" != public && sudo firewall-cmd --permanent --zone=$z --add-port=8000/tcp && sudo firewall-cmd --reload && firewall-cmd --zone=$z --list-ports
```

- Expect: `zone: <name>` (not `public`), `success` twice, `8000/tcp` in the list; then the ExpertBook curl gives `401`. Record zone, command and result as evidence (B-29 entry). If that zone also holds the LAN interface, the port opens there too; rest-server still answers only on the tailnet IP and only to tailnet sources (unit `--listen`, `IPAddressAllow`).

### B29.7 Tailscale policy (admin console)

Open https://login.tailscale.com/admin/acls/file, add these lines, Save (the tests must pass). Then Claude Code copies the change into docs/tailscale-policy.hujson and commits it (the file follows the console).

```diff
 		// Only the two PCs reach pve: SSH, serve (GUI), GUI fallback
 		{"src": ["expertbook", "fedora"], "dst": ["tag:pve"], "ip": ["tcp:22", "tcp:443", "tcp:8006"]},
+		// pve pushes the weekly off-site copy to rest-server on the Fedora PC (ADR-006, B-29)
+		{"src": ["tag:pve"], "dst": ["fedora"], "ip": ["tcp:8000"]},
 	],
@@ tests
 		{"src": "iphone", "accept": ["192.168.1.15:443"], "deny": ["tag:pve:443", "tag:pve:22", "tag:pve:8006"]},
+		{"src": "tag:pve", "accept": ["fedora:8000"], "deny": ["fedora:22", "expertbook:8000"]},
 	],
```

### B29.8 Healthchecks check (browser)

At https://healthchecks.io add a check with slug `offsite-copy`, period 7 days, grace 3 days, same integrations as the others (email + ntfy).

### B29.9 pve side (ansible-vault, then --check)

Add `vault_offsite_restic_password` and `vault_offsite_rest_password` (paste from the two Vaultwarden items):

```fish
cd ~/homelab-iac/ansible && rbw unlock && ansible-vault edit group_vars/all/vault.yml --vault-password-file ../scripts/rbw-vault-pass; rbw lock
```

Then Claude Code sets `offsite_copy_enabled: true` in group_vars/all/main.yml (host.yml targets only pve) and checks `head -c 14 group_vars/all/vault.yml` is `$ANSIBLE_VAULT`. Then:

```fish
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook host.yml --vault-password-file ../scripts/rbw-vault-pass --become-password-file ../scripts/rbw-become-pass --skip-tags upgrade --check --diff'; rbw lock
```

- Expect: changes only in the "Off-site copy" block (restic, /etc/offsite-copy.env with its content hidden, the script, the two units; the timer task may error and is ignored in --check). Anything else changed: stop and show the diff in chat.
- Stop if: the assert "Off-site passwords are plain alphanumeric" fails (wrong item pasted or a symbol in it: regenerate per B29.2).

### B29.10 Real run and first copy (owner)

Same command as B29.9 without `--check --diff`; then start the first copy without waiting for Sunday:

```fish
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "systemctl start --no-block offsite-copy.service && systemctl status --no-pager offsite-copy.service | head -5"'; rbw lock
```

- Timing: the first run uploads the newest dump of all 7 guests, up to about 47 GB, through the home uplink: it can take hours; leave the PC on, awake and on the tailnet. Later Sundays send each newer dump again in full (zstd vzdumps don't deduplicate); only an unchanged dump is skipped.
- When `journalctl -u offsite-copy` on pve shows success, on this PC (asks for the `offsite-restic-repo` password):

```fish
cd ~/homelab-iac && sudo du -sh --block-size=1G $HOMELAB_OFFSITE_HDD/rest-server/pve && sudo -u rest-server restic snapshots --no-cache --repo $HOMELAB_OFFSITE_HDD/rest-server/pve
```

- Expect: one snapshot, host `pve`, tag `vzdump`. The `du` figure is S, the real size of one run (repo holds only this one).
- **Stop if S > 50 GB**, and report before the second Sunday: 4 weekly + 3 monthly kept plus the next upload (8 × S) would pass the 400 GB cap (ADR-006 update; the advisor's first limit was 55 GB, but 8 × 55 = 440 GB). Turn the timer off until decided: `cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "systemctl disable --now offsite-copy.timer"'; rbw lock`.
- Otherwise S sets the prune interval in B29.11. The delete-refused test and evidence follow (ADR-006 rollout step 4, its own session).

### B29.11 Prune (owner, on this PC, from then on)

Append-only means only this PC can delete. Keep 4 weekly + 3 monthly (ADR-006 update). How often: quarterly if S ≤ 20 GB, monthly if S ≤ 33 GB, after every Sunday run if S ≤ 50 GB. Run it while no Claude Code task runs; it asks for the `offsite-restic-repo` password:

```fish
cd ~/homelab-iac && sudo -u rest-server restic snapshots --no-cache --repo $HOMELAB_OFFSITE_HDD/rest-server/pve && sudo -u rest-server restic forget --no-cache --repo $HOMELAB_OFFSITE_HDD/rest-server/pve --keep-weekly 4 --keep-monthly 3 --prune
```

- Before it prunes, read the snapshot list: only host `pve`, tag `vzdump` (plus the one-off delete-test snapshot). An unexpected snapshot means someone with pve root added it: stop, keep everything, report (an attacker can add snapshots, never remove them).
- Expect: `restic forget` keeps at most 7 snapshots and prints the space freed.

## B-30. Narrow the LAN → PCs Tailscale grant (Syncthing only)

**Done 2026-11-23 from the ExpertBook (E-102); skip this section.** B30.1 timed out (124) to every PC tailnet IP before the change, so VM 120 has no route to the tailnet and this from-the-LAN test can't prove the deny.

The grant `192.168.1.0/24 → expertbook, fedora` allows every port, so any home LAN device reaches the PCs through CT 113, including rest-server's :8000 (ADR-006 update, threat model gap 5). It exists for Syncthing from VM 120. Do this after B29.9; the console comes first, then the repo file.

### B30.1 Before: the path works (agent asks, owner runs)

```fish
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh phat@192.168.1.20 "curl -s -m 5 -o /dev/null -w %{http_code} http://100.106.181.19:8000/pve/config; echo"'; rbw lock
```

- Expect: `401`. If it times out now, VM 120 has no route to the tailnet IP and the after-test below proves nothing: stop and report.

### B30.2 Policy (admin console)

Open https://login.tailscale.com/admin/acls/file, change the grant, Save.

```diff
 		// LAN back to the PCs, e.g. Syncthing from VM 120 when a PC is away
-		{"src": ["192.168.1.0/24"], "dst": ["expertbook", "fedora"], "ip": ["*"]},
+		// LAN back to the PCs: Syncthing sync only (B-30)
+		{"src": ["192.168.1.0/24"], "dst": ["expertbook", "fedora"], "ip": ["tcp:22000", "udp:22000"]},
```

- No policy test for this: test `src` must be a user, group, tag or host alias, and tests take no CIDR, so a LAN source can't be expressed (Tailscale policy syntax docs, Tests). B30.1 and B30.3 are the test.

### B30.3 After: only Syncthing gets through

Same command as B30.1.

- Expect: `000` after about 5 s (timeout). Then in the Syncthing GUI on both PCs (or `syncthing-check` the next morning) VM 120 is still `Connected` and up to date.
- Stop if: still `401` (policy not saved), or Syncthing lost VM 120: put `"ip": ["*"]` back in the console and report.
- Then Claude Code copies the change into docs/tailscale-policy.hujson and commits it; record B30.1/B30.3 results as evidence.

