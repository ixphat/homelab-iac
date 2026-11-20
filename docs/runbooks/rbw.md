# rbw: admin secrets from Vaultwarden without copy-paste

rbw (unofficial Bitwarden CLI) reads five items from the dedicated Vaultwarden account `ops`, so playbook and tofu runs no longer need pasted secrets (clipboard history, R-028 G2). The SSH key passphrase stays with `ssh-agent -t 30m`.

| Item | Used by |
|---|---|
| `homelab-ansible-vault` | `scripts/rbw-vault-pass` (`--vault-password-file`) |
| `homelab-pve-sudo` | `scripts/rbw-become-pass` (`--become-password-file`, host.yml and update.yml) |
| `homelab-tofu-state` | `scripts/rbw-tofu` (`TF_VAR_state_passphrase`) |
| `homelab-pve-token-fedora`, `homelab-pve-token-expertbook` | `scripts/rbw-tofu` (`PROXMOX_VE_API_TOKEN`), picked by `HOMELAB_RBW_TOKEN_ITEM` |

Item names can be overridden with `HOMELAB_RBW_VAULT_ITEM`, `HOMELAB_RBW_BECOME_ITEM`, `HOMELAB_RBW_STATE_ITEM`. The helpers never prompt or fall back: they exit 1 if rbw is locked or `HOMELAB_RBW_TOKEN_ITEM` is unset.

## Rule

Unlock only while the AI agent is idle (no Claude Code task running) and lock right after: while unlocked, rbw's socket answers any process of the owner's user (R-028). Every command below ends with `rbw lock`; `lock_timeout 300` is only the backstop.

Never put an admin PC's own sudo password (Fedora PC, ExpertBook WSL) in the `ops` account: while unlocked, rbw would hand it to any process of the owner's user, and that password is what keeps the agent from becoming root (E-057). Type it by hand.

## Setup (once per PC)

Fedora PC (fish):

```
sudo dnf install rbw pinentry; sudo -k
rbw config set email <ops account email>
rbw config set base_url https://vault.ixphat.xyz
rbw config set lock_timeout 300
rbw config set sync_interval 3600
rbw config set pinentry pinentry-curses
rbw login; rbw sync; rbw lock
set -Ux HOMELAB_RBW_TOKEN_ITEM homelab-pve-token-fedora
```

ExpertBook (bash): the same `rbw` lines, then `echo 'export HOMELAB_RBW_TOKEN_ITEM=homelab-pve-token-expertbook' >> ~/.bashrc`. `rbw login` asks for the master password and a TOTP code (rbw can't use passkeys).

## Use

```
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c 'ssh-add -t 30m ~/.ssh/id_ed25519 && ansible-playbook <pb>.yml --vault-password-file ../scripts/rbw-vault-pass [--become-password-file ../scripts/rbw-become-pass] --check --diff'; rbw lock
cd ~/homelab-iac && rbw unlock && scripts/rbw-tofu -chdir=terraform plan; rbw lock
cd ~/homelab-iac/ansible && rbw unlock && ansible-vault edit group_vars/all/vault.yml --vault-password-file ../scripts/rbw-vault-pass; rbw lock
```

`ansible.cfg` has no `vault_password_file` on purpose: the quarterly paper test needs `--ask-vault-pass`.

After changing an item in Vaultwarden: `rbw sync`. If Vaultwarden is down, unlock and `get` still work from rbw's local (encrypted) copy.

## Fallback

`--ask-vault-pass`, `-K`, and `read -s` for the tofu variables, as before.
