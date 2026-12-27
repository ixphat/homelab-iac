# Prerequisites

What an admin PC needs before it can plan, check or run a change. Two admin PCs exist, each with its own credentials ([ADR-002](../decisions/ADR-002-second-admin-pc.md)); everything below is per PC.

## Tools

Versions match CI's pins in [.github/workflows/security.yml](../../.github/workflows/security.yml); the pre-push gate, `render-diagram.sh`, `terraform/versions.tf` and `package.json` repeat some of them.

| Tool | Used for | Install |
|---|---|---|
| OpenTofu | `tofu plan` / `apply` in `terraform/` | Standalone binary |
| tflint | Terraform lint (CI only) | Standalone binary |
| ansible-core, ansible-lint | Playbooks and lint | `uv tool install --python 3.12 ansible-lint==<v> --with ansible-core==<v> --with-executables-from ansible-core` |
| Ansible collections | `ansible.posix`, `community.docker` (with its dependency), `community.general`, from GitHub by commit | `ansible-galaxy collection install -r ansible/requirements.yml` (needs git) |
| checkov | IaC scan, same rules as CI | `uv tool install --python 3.12 checkov==<v>` |
| gitleaks, conftest | Secret scan and Rego policies in the pre-push gate | Standalone in `~/.local/bin`, checksums in security.yml |
| ShellCheck, jq, python3 | Script lint, generators and checks | Distribution packages |
| d2 | Diagrams in `docs/assets/diagrams/` | Pinned version, checked by [render-diagram.sh](../../scripts/render-diagram.sh) |
| rbw | Secrets from Vaultwarden, one per command | [rbw runbook](../runbooks/rbw.md#setup-once-per-pc) |
| Node.js, pnpm | Docs site preview only | `pnpm install && pnpm run docs:dev` (pnpm version pinned in `package.json`) |

The pre-push gate refuses a push unless conftest and gitleaks match the CI pins.

## Access

| Item | Per PC | Purpose |
|---|---|---|
| Tailscale node | Yes | The only path to pve and the guests; no inbound port is open on the router |
| SSH key with passphrase | Yes | Public key in `phat_ssh_keys` ([group_vars/all/main.yml](../../ansible/group_vars/all/main.yml)); OpenTofu seeds it into new guests, `roles/base` keeps it in sync |
| Proxmox API token | Yes | `tofu@pve!<pc>`, listed in `tofu_token_ids`, created by `host.yml`; least-privilege roles, revocable on its own |
| Vaultwarden `ops` account (via rbw) | Shared | Ansible vault password, pve sudo password, tofu state passphrase, this PC's token and SSH key passphrase |

Each PC names its own rbw items in two environment variables:

```bash
HOMELAB_RBW_TOKEN_ITEM=homelab-pve-token-expertbook
HOMELAB_RBW_SSH_ITEM=homelab-ssh-expertbook
```

No `*.tfvars`, token file or vault password file exists on disk. The helper scripts in `scripts/rbw-*` read one secret per command and exit 1 if rbw is locked ([ADR-005](../decisions/ADR-005-ssh-and-pve-sudo-from-rbw.md)).

## Clone setup

```bash
git clone https://github.com/ixphat/homelab-iac.git ~/homelab-iac
cd ~/homelab-iac && ln -s ../../hooks/pre-push .git/hooks/pre-push && test -x .git/hooks/pre-push && echo linked
```

An older clone may still have `core.hooksPath` set, which switches the link off: make the link first, then run `git config --unset core.hooksPath`.

On a PC also install `play` and `host-run-check` outside the clone, with the command in [update the copies](../runbooks/run-a-playbook.md#update-the-copies); `~/.local/bin` must be on the `PATH`. On CT 121 `roles/terminal` does that.

The link is the only hook, and it covers worktrees of the clone too. `hooks/pre-push` runs [scripts/pre-push-check.sh](../../scripts/pre-push-check.sh) on the commit being pushed: vault encryption across the pushed range, generated-doc drift, Conftest policies, ShellCheck, fixture tests, `tofu fmt`, ansible-lint and gitleaks. It runs in a temporary worktree, so uncommitted files cannot hide a failure.

## Next

- [Repo layout](repo-layout.md)
- [Run a playbook](../runbooks/run-a-playbook.md)
