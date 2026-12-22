# ADR-007: Ansible reaches the CTs as a sudo user, then no root SSH

- Status: accepted 2026-11-21 (NOPASSWD, key-only login, no password on the account); code behind `base_sudo_user`, off on every host, not deployed. Pilot on gatus after the Loki ruler deploy. Update 2026-11-27: phase 1a done on CT 117 (gatus, E-111), root login unchanged there; other CTs not started
- Date: 2026-11-21
- Related: B-28, CIS 4.7, 5.4, R-028, ADR-004 (Loki, SudoUnexpected), ADR-005 (rbw)

## Context

- Ansible logs in to the six CTs (113–118) as root by key; their sshd has `PermitRootLogin prohibit-password`. pve and VM 120 already use `phat` (pve: sudo with password from rbw; VM 120: passwordless sudo from cloud-init).
- In roles/base the keys task and `PermitRootLogin` both followed `ansible_user`. Switching a CT to `phat` would have turned root login off in the same run, so there was no safe step between "phat works" and "root is gone".
- Rescue path for any CT: `pct enter <id>` as root on pve, which is reachable over the tailnet. It does not go through the CT's sshd or through CT 113. So a CT lockout can be fixed off-site while pve is up. B-28 assumed this needed physical access; it doesn't.

## Decisions

1. **User `phat`**, the same as on pve and VM 120: one name in auth logs, one entry per host in `monitoring_loki_sudo_allowed`. No new key: `phat_ssh_keys` (one per admin PC), managed exclusively by roles/base as today. No password (`*`), so login is by key only.
2. **Sudo without a password (accepted 2026-11-21)**, as on VM 120. Drop-in `/etc/sudoers.d/90-phat` (`phat ALL=(ALL:ALL) NOPASSWD: ALL`, 0440), written with `validate: visudo -cf %s`, so a broken file never lands.

   | | NOPASSWD (chosen) | Password |
   |---|---|---|
   | What stops a stolen-key attacker | Nothing more: root on the CT | The sudo password |
   | Where the password would live | n/a | ansible-vault or rbw: unlocked by the same rbw master as the SSH passphrase, so not an independent factor against a compromised admin PC (R-028) |
   | Reuse pve's password (`homelab-pve-sudo`) | n/a | No: its hash would sit on six more hosts, so cracking any one CT's shadow file gives pve sudo |
   | Automation | Unchanged runs | Every services.yml/update.yml run needs `--become-password-file` and a new secret to rotate |

   pve keeps its password: it is the hypervisor, one tier above the CTs. The gain B-28 is after is no direct root SSH and a named user in every log line; a sudo password adds little on top. Rejected alternative, kept for the record: a separate CT-only secret, created in Vaultwarden (INC-001), and `ansible_become_password` from vault for group `containers`.
3. **Two phases per CT, one CT at a time**, each a per-host change in `ansible/inventory.yml`, run with `services.yml --limit <ct> --check --diff` first. Order: gatus (CT 117, lowest value; it already ships logs to Loki, so the sudo alert path gets tested), monitoring, authelia, pihole, caddy, tailscale last.

## Rollout

| Step | inventory.yml, host vars of the CT | What changes on the CT | Done when |
|---|---|---|---|
| 1a (as root) | `base_sudo_user: true`; same commit: `<ct>: [phat]` in `monitoring_loki_sudo_allowed`, monitoring role deployed before the CT's 1a run | `sudo` package, user `phat` (password `*`), `/etc/sudoers.d/90-phat`, phat's authorized_keys. Root login and root's keys unchanged | `ssh phat@<ip> sudo -n true` exits 0 |
| 1b (as phat) | add `ansible_user: phat`, `ansible_become: true`, `base_root_login: true` | Nothing (keys for phat and root still managed; `PermitRootLogin prohibit-password`) | a full services.yml run on that CT as phat, `changed=0 failed=0` |
| 2 | remove `base_root_login: true` | `PermitRootLogin no` (sshd -t validated, restart: socket-activated sshd, E-097). Root's authorized_keys are deleted (B-50); the rollback puts them back | `ssh root@<ip>` refused, `ssh phat@<ip> sudo -n true` works |
| After the last CT | move the three vars to `containers: vars`, drop the host vars | Nothing | services.yml `--check` shows no change |

The assert "Root login stays on while Ansible uses root" in roles/base stops a run that would set `PermitRootLogin no` while Ansible still logs in as root. roles/base/tests/phases.yml (CI) checks the login users and the root login for each step.

## Rollback

- Step 1a/1b: revert the inventory commit; Ansible logs in as root again. To remove the user too: `pct enter <id>`, then `userdel -r phat && rm /etc/sudoers.d/90-phat`.
- Step 2: from an admin PC, `ssh -t phat@pve.<tailnet> 'sudo pct enter <id>'`, then `sed -i 's/^PermitRootLogin no$/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config.d/10-hardening.conf && sshd -t && systemctl restart ssh` (never reload on a CT, E-097); then revert the inventory commit so the next run doesn't undo it.
- Since B-50 (2026-11-27), step 2 also deletes root's `authorized_keys`: after the step 2 rollback, a `services.yml --limit <ct>` run (as phat, `base_root_login: true` again) puts root's keys back before root SSH works.

## Interactions

- **TMOUT** (roles/base idle-timeout.sh): phat's interactive shells and `sudo -i` get the 15 min timeout, as root's do today; Ansible's non-interactive shells skip it. No change needed.
- **Alloy**: phat gets no extra groups (not `adm`, not `systemd-journal`). homelab-check's group drift check covers only user `alloy`, so it is unaffected.
- **SudoUnexpected** (Loki ruler, ADR-004): today CTs have no sudo at all, so any `phat : … COMMAND=` line from a CT fires it. Each step 1a commit must add the CT to `monitoring_loki_sudo_allowed`, and the monitoring role (`services.yml --limit monitoring`) must be deployed before that CT's 1a run: 1a's own done check (`sudo -n true`) is already a sudo by phat, so waiting for 1b lets one expected alert reach Discord. Amended 2026-11-23 from step 1b after CT 117's 1a fired SudoUnexpected (E-111). With NOPASSWD there are no "incorrect password" lines. "NOT in sudoers" still fires, for any user.
- **CIS**: 4.7 (default accounts) and 5.4 (admin privileges on dedicated accounts) are rerated only after step 2 on every CT, not now.
