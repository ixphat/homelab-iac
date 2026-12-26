# rbw: admin secrets from Vaultwarden without copy-paste

rbw (unofficial Bitwarden CLI) reads its items from the dedicated Vaultwarden account `ops`, so playbook, tofu, SSH and pve sudo runs need no pasted or typed secret except the rbw master password (clipboard history, R-028 G2; ADR-005, R-038). The SSH key still lives in the agent for at most 30 min (`ssh-add -t 30m`).

| Item | Used by |
|---|---|
| `homelab-ansible-vault` | `scripts/rbw-vault-pass` (`--vault-password-file`) |
| `homelab-pve-sudo` | `scripts/rbw-become-pass` (`--become-password-file`, host.yml and update.yml) |
| `homelab-tofu-state` | `scripts/rbw-tofu` (`TF_VAR_state_passphrase`) |
| `homelab-pve-token-fedora`, `homelab-pve-token-expertbook` | `scripts/rbw-tofu` (`PROXMOX_VE_API_TOKEN`), picked by `HOMELAB_RBW_TOKEN_ITEM` |
| `homelab-ssh-fedora`, `homelab-ssh-expertbook` | `scripts/rbw-ssh-add` (this PC's SSH key passphrase, via `SSH_ASKPASS`), picked by `HOMELAB_RBW_SSH_ITEM` |
| `homelab-pve-sudo` | also `scripts/rbw-pve-sudo` (one command as root on pve, `sudo -S` on stdin) |
| `homelab-b2-readonly` (username = B2 key ID, password = application key, custom field `repository` = the restic repo URL), `homelab-restic-b2`, `homelab-restic-usb` | `scripts/usb-offline-copy.sh` (ADR-013): read-only B2 key, B2 and USB restic repo passwords; used only on the ExpertBook, but rbw syncs the whole `ops` account, so both PCs hold them (R-028) |

CT 121 is the third workplace ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md)), for user `phat` only. It adds three items: `homelab-pve-token-terminal`, `homelab-ssh-terminal`, and `homelab-github-pat-terminal` for `git-push-main`. `roles/terminal` writes the rbw config and the two item names there, so *Setup* is only `rbw login; rbw sync; rbw lock`. Before each `rbw unlock` there, run `host-run-check <last approved SHA>` and stop if it stops; `play` does that itself. Like every item in `ops`, the three also reach both PCs.

Item names can be overridden with `HOMELAB_RBW_VAULT_ITEM`, `HOMELAB_RBW_BECOME_ITEM`, `HOMELAB_RBW_STATE_ITEM`. The helpers never prompt or fall back: they exit 1 if rbw is locked or `HOMELAB_RBW_TOKEN_ITEM` / `HOMELAB_RBW_SSH_ITEM` is unset. `rbw-ssh-add` also exits 1 outside an ssh-agent and gives up after one wrong passphrase.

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
set -Ux HOMELAB_RBW_SSH_ITEM homelab-ssh-fedora
```

ExpertBook (bash): the same `rbw` lines, then `printf 'export %s\n' HOMELAB_RBW_TOKEN_ITEM=homelab-pve-token-expertbook HOMELAB_RBW_SSH_ITEM=homelab-ssh-expertbook >> ~/.bashrc`. `rbw login` asks for the master password and a TOTP code (rbw can't use passkeys).

## Use

```
cd ~/homelab-iac && scripts/play <pb> <limit>
cd ~/homelab-iac && rbw unlock && scripts/rbw-tofu -chdir=terraform plan; rbw lock
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "id -u"'; rbw lock
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -N -L 9090:127.0.0.1:9090 root@192.168.1.16'; rbw lock
cd ~/homelab-iac/ansible && rbw unlock && ansible-vault edit group_vars/all/vault.yml --vault-password-file ../scripts/rbw-vault-pass; rbw lock
```

To add or replace a secret, use [the command below](#add-or-replace-a-vault-secret), not the editor.

`scripts/play` (on CT 121 `play`) unlocks and locks rbw itself: [run a playbook](run-a-playbook.md#check-run). The same lines work in bash and fish. A tunnel or plain `ssh` session locks rbw as soon as the key is loaded; the open connection outlives the key's 30 min.

`rbw-pve-sudo` has no TTY and gives the command an empty stdin. Anything interactive (`pct enter`, `qm terminal`, editors, apt prompts, `pveum passwd`) uses the fallback below with the password typed. It never uses `ssh -tt`: a pty would echo the password.

`ansible.cfg` has no `vault_password_file` on purpose: the quarterly paper test needs `--ask-vault-pass`.

After changing an item in Vaultwarden: `rbw sync`. If Vaultwarden is down, unlock and `get` still work from rbw's local (encrypted) copy.

After changing the `ops` master password: on **each** PC, `rbw purge && rbw login && rbw sync && rbw list | grep -c '^homelab-'; rbw lock` (compare the count with what the web vault shows for `ops`); on CT 121 the same as `phat`. Until then that PC's `rbw unlock` still wants the **old** password, because it checks against the local copy (seen on the Fedora PC 2026-11-24, four days after the 2026-11-20 change).

## Add or replace a vault secret

One command, never an editor. It asks for the value (hidden), keeps every other name as it was, and reads the file back. Put the real name on the second line first.

```
cd ~/homelab-iac/ansible && bash -c '
export K=vault_NAME
export P="
import json, os, sys
f, k, v = sys.argv[1], os.environ[\"K\"], os.environ[\"VAL\"].strip()
try:
    old = json.load(open(f))
    assert v and k.startswith(\"vault_\") and k != \"vault_NAME\"
    text = json.dumps({**old, k: v}, indent=2, ensure_ascii=False)
    open(f, \"w\").write(text + chr(10))
    print(\"Replaced\" if k in old else \"Added\", k, \"with\", len(v), \"characters\")
except Exception as e:
    print(\"STOP, nothing changed:\", type(e).__name__)
"
export EDITOR="python3 -c \"import os, textwrap; exec(textwrap.dedent(os.environ[chr(80)]))\""
V="--vault-password-file ../scripts/rbw-vault-pass"
rbw unlock || exit 1; trap "rbw lock" EXIT
read -rsp "Paste the value (hidden): " VAL; echo; export VAL
ansible-vault edit group_vars/all/vault.yml $V 2>/dev/null
ansible-vault view group_vars/all/vault.yml $V 2>/dev/null |
  python3 -c "import json, sys; print(\"Readable:\", len(json.load(sys.stdin)), \"names\")" 2>/dev/null ||
  echo "NOT readable. git restore group_vars/all/vault.yml drops every uncommitted vault change"
git status --short .
'
```

Good: `Added` or `Replaced` with the length you expect, `Readable` with the right number of names, and one changed file. `STOP`: the file is as it was.

**Why this command**: the decrypted vault is one JSON object, `{ … }`. A new key added after the last `}` makes the whole file unreadable for Ansible, so no secret can be read any more, not only the new one. This happened on 2026-12-25 with an earlier command that put the line there (E-238).

**Consequence**: CI cannot see a broken vault, because it never has the vault password, so it stays green. The next `play` sees it: it stops with exit code 4 before it reaches any host, and until the repair no host run works. Undo: `git restore` before the commit, `git revert` after it.

## New Proxmox API token

When `host.yml` makes a token (a new name in `tofu_token_ids`, or a token deleted on pve), Proxmox shows its secret once. The run writes it to a root-only file on pve (0600) and prints only the path, because run logs are kept (ADR-027 A10):

- `/root/pve-token-tofu-<pc>.json` for `tofu@pve!<pc>`: into the `ops` item `homelab-pve-token-<pc>`, as `tofu@pve!<pc>=<value>`
- `/root/pve-token-exporter.json` for `prometheus@pve!exporter`: into `ansible/group_vars/all/vault.yml` as `vault_pve_exporter_token`

1. In your own terminal, never in the agent's: `ssh -t phat@pve.tail35e118.ts.net 'sudo cat /root/pve-token-<name>.json'`, and copy the `value` field straight into its place.
2. Test the stored copy. A tofu token, on the machine it belongs to: `cd ~/homelab-iac && rbw unlock && rbw sync && scripts/rbw-tofu -chdir=terraform plan; rbw lock`. The exporter token: a `services` run on monitoring, then the pve graphs in Grafana.
3. Delete the file: `ssh -t phat@pve.tail35e118.ts.net 'sudo rm /root/pve-token-<name>.json'`. A file left behind stops the next run before it makes another token with that name.

## Fallback

`--ask-vault-pass`, `-K`, and `read -s` for the tofu variables, as before. SSH: `ssh-add -t 30m ~/.ssh/id_ed25519` with the passphrase typed (paper section C). pve sudo: `ssh -t phat@pve.tail35e118.ts.net 'sudo …'` with the password typed. Admin-PC sudo and the quarterly paper test are always typed (E-057, docs/policies/backup-policy.md).
