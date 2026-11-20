# ADR-005: SSH key passphrase and pve sudo from rbw

- Status: accepted
- Date: 2026-11-20
- Related: R-038, R-028, R-030, ADR-002, E-057, E-069, E-087

## Context

- Since E-069 the vault password, pve sudo password (for Ansible), state passphrase and PVE tokens come from rbw. Two long secrets were still typed in normal work: each PC's SSH key passphrase (every playbook, tunnel and `ssh`) and phat's sudo password on pve (`ssh -t phat@pve 'sudo …'`, e.g. update.yml rollback hints).
- Typing them many times a day is error-prone and pushes toward shorter passphrases or the clipboard (R-028 G2).

## Options considered

| Option | Result |
|---|---|
| Keep typing | Rejected: the passphrases are long, typed many times a day; tempts copy-paste |
| Hardware key (FIDO2 `ed25519-sk`, B-22) | Not now: no purchase decided, needs two keys per owner and a re-key of every host. Stays the long-term option |
| **rbw items + helpers** | Chosen: same pattern and controls as the existing five items |

## Decision

- Two new `ops` items, `homelab-ssh-expertbook` and `homelab-ssh-fedora`; each PC picks its own with `HOMELAB_RBW_SSH_ITEM`. `scripts/rbw-ssh-add` loads `~/.ssh/id_ed25519` for 30 min with the passphrase passed through `SSH_ASKPASS` (stdout to ssh-add, never argv, env, file or history).
- `scripts/rbw-pve-sudo '<cmd>'` runs one command as root on pve with `homelab-pve-sudo` on `sudo -k -S` stdin. No TTY; interactive commands stay typed.
- Stay typed on purpose: admin-PC sudo (E-057: rbw-fed local sudo would make a user-session compromise instant root), every fallback and break-glass path (`ssh-add` typed, `--ask-vault-pass`, `-K`, `read -s`, DNS break-glass), and the quarterly paper test (proves recovery without rbw). `ansible.cfg` gets no `vault_password_file`.

## Consequences

- In normal work only the rbw master password is typed.
- On device theft the SSH key file and the rbw database are both protected only by the rbw master password (Argon2id, LUKS/BitLocker while off): two factors become one. Accepted as R-038; the incident response for a lost PC now rotates every `ops` item.
- The SSH passphrases stay on paper (section C) as the fallback.
- While rbw is unlocked, any process of the owner's user can also get the SSH passphrase; the existing control holds (unlock only while the agent is idle, `rbw lock` at the end of every command, 300 s timeout).
