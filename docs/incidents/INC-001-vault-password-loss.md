# INC-001: Ansible vault password lost

Blameless postmortem. Date: 2026-11-15. Handler: owner (see [incident response](../incident-response.md)). Evidence: E-027, E-028 in the [evidence log](../evidence-log.md).

## Summary

The repo and tools moved from the Ubuntu WSL distro to Fedora WSL, and the Ubuntu distro was unregistered. Afterwards the Ansible vault password could not be recovered: the password the owner had noted did not decrypt any git version of `ansible/group_vars/all/vault.yml`. The vault was rebuilt with a new password by reading every secret back from the running hosts. No data was lost and no service was down.

## Timeline (2026-11-15, Asia/Bangkok, from git)

Times are commit times. When Ubuntu WSL was removed and when the failure was first seen were not written down; the first two rows are approximate.

| Time | Event |
|---|---|
| 22:39 | Repo and tools now live in Fedora WSL (`57f0f70`). The Ubuntu WSL distro, which held the vault password file, had been unregistered |
| 22:43–23:31 | Detected: the noted password fails on every git version of `vault.yml`. Recovery run (below) |
| 23:31 | Vault rebuilt with a new password, `--check --diff` clean (`62ac6b3`, E-027) |
| 23:40 | Pi-hole password confirmed by web UI login; new vault password saved in Vaultwarden and on paper (`762edec`) |
| 23:48 | Vaultwarden admin token proven at `/admin`, then `/admin` turned off again (`d774e37`, E-028). Incident closed |

## Impact

- No data loss, no outage, no secret exposed
- The vault had to be rebuilt; all 13 secrets recovered and proven (E-027, E-028)
- Tailscale auth keys in the vault are placeholders now (hosts were already joined); a re-join needs a fresh key

## Detection

Found by the owner while setting up Ansible in Fedora WSL (exact step not recorded): the password noted down never decrypted any git version of `vault.yml`, so it was not a recent rekey but a wrong copy from the start.

## Root cause

- The vault password existed in exactly one working place: a password file on the Ubuntu WSL distro. Unregistering the distro deleted it
- The written copy had never been tested against the vault
- Most likely contributing cause (can't be confirmed, the file is gone): the password file was created with a shell command such as `echo "…" > file`, where characters like `$` or `!` were expanded by the shell. The real password then differed from what was typed and noted

## Control failure

[backup-policy.md](../policies/backup-policy.md) said "Passphrases in Vaultwarden and on paper". That was written down but never verified for the vault password, so the control looked done while it wasn't.

## Recovery

1. Owner ran a one-time script that read each secret back from the hosts over SSH (read-only `cat`, values never shown on screen or in chat)
2. Each value checked against the format its role expects
3. Pi-hole password and Vaultwarden admin token taken from the owner's notes (admin token re-hashed with argon2id)
4. Re-encrypted with a new password; decrypt round-trip checked; all 13 keys present
5. `services.yml` + `host.yml` with `--check --diff`: 0 failed/unreachable on 6 hosts, no secret file would change
6. Proven in use: Pi-hole web login (E-027), Vaultwarden `/admin` login (E-028)

## Corrective actions

| # | Action | Owner | Status |
|---|---|---|---|
| 1 | Vault password stored in Vaultwarden and on paper, verified by typing it (`--ask-vault-pass`, no password file on disk) | Owner | Done 2026-11-15 (E-027) |
| 2 | Quarterly secrets-recovery test: every critical secret retrievable from both Vaultwarden and paper, tested where safe ([backup policy](../policies/backup-policy.md#secrets-recovery-test)) | Owner | Done 2026-11-16 (process added); first run due 2027-02-15 |
| 3 | Rule for creating secrets: never `echo`/`printf` a typed string in a shell; generate in Vaultwarden, test the stored copy at once (CLAUDE.md) | Owner | Done 2026-11-16 |
| 4 | Risk register: single-copy / untested-copy secrets risk with the new controls ([R-030](../risk-register.md#r-030)) | Owner | Done 2026-11-16 |

## What went well

- Every secret was still on a running host, so nothing had to be rotated in a hurry
- Secrets were never shown; `--check --diff` proved the rebuilt vault matched live config before any real run
