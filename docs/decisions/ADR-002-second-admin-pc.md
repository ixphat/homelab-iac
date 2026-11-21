# ADR-002: Fedora PC becomes a second admin PC

- Status: accepted, built 2026-11-17 (E-054 SSH key, E-058 first `tofu plan` from the Fedora PC)
- Update 2026-11-21: the secrets part (typed `read -s`, `--ask-vault-pass`) is superseded by E-069 and [ADR-005](ADR-005-ssh-and-pve-sudo-from-rbw.md) (rbw); typing is now the fallback
- Date: 2026-11-17
- Supersedes: the "no key, no tooling" stance of E-048
- Related: R-028, R-029, E-048, E-049, E-050

## Context

- The ExpertBook (Fedora WSL) has been the only admin PC. The Fedora desktop is off-site (dorm). Until now it was kept unable to reach hosts, so the AI agent there could not apply anything (E-048).
- Real work happens at the Fedora PC too: needing the ExpertBook for every plan, check and run makes changes slow and splits work across two machines.
- The OpenTofu state is local, encrypted (`encryption` block in `terraform/versions.tf`, enforced for state and plans) and committed to git. Any PC with the repo and the passphrase gets the same state.

## Decision

The Fedora PC gets the same capabilities as the ExpertBook: its own SSH key, OpenTofu, Ansible and the galaxy collections, `tofu plan` / `--check`, and later real runs by the owner.

- **Credentials per PC, revocable on their own**:
  - New ed25519 key `phat@fedora` with a passphrase, added to `phat_ssh_keys`.
  - Its own Proxmox API token for `tofu@pve` with the same TofuLXC/TofuVM roles.
  - Its own Tailscale node (key expiry on).
- **No secret files on disk**: no tfvars (the repo uses none). The API token and the state passphrase are typed per command with `read -s` inside `bash -c`; they never go into fish config or universal variables. The vault password stays `--ask-vault-pass`.
- **SSH agent**: only the 30-min one-command pattern from CLAUDE.md, started by the owner while the AI agent is idle.
- **OpenTofu state, option (b)**: keep the encrypted state in git, plus an apply rule: start from a clean, up-to-date `main`, then commit and push `terraform.tfstate` right after the apply.

## Alternatives for the state

| Option | For | Against |
|---|---|---|
| (a) Shared backend in the homelab (e.g. `pg` on a CT) | Locking; one copy | New service, on the same pve it manages (chicken and egg in a recovery); another secret; tailnet-only reach |
| **(b) Encrypted state in git (chosen)** | Already in place; history and backup through GitHub; no new service | No locking: two applies from stale checkouts could diverge. One operator using one PC at a time, plus the pull/push rule, makes this unlikely, and git rejects a non-fast-forward push |
| (c) tofu only on the ExpertBook | No divergence possible | Fedora stays half an admin PC; the reason for this change remains |

If the state ever diverges, never merge it by hand: keep the newest pushed `terraform.tfstate`, then run `tofu plan` to see what the other apply changed.

## Consequences

- R-028 now covers two PCs, and the Fedora PC has no interop wall, so the agent there runs with the owner's full user. Residual risk goes up until the gaps in E-050 are fixed (R-028).
- An off-site PC holds admin credentials. The compensating controls are LUKS, the screen lock, the key passphrase, no stored token, passphrase or vault password, and revoking each PC's credentials on its own.
- Revoking the Fedora PC: remove its line from `phat_ssh_keys` and run the base role; delete its PVE token; remove the node in the Tailscale admin console.
