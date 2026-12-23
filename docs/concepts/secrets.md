# Secrets

Three stores, each with one job. No secret is stored in plain text in the repo or on an admin PC, and none is passed on a command line, apart from one accepted case: the Discord webhook token, once, when `host.yml` creates the Proxmox notification endpoint ([R-055](../risk-register.md#r-055)).

| Store | Holds | Read by |
|---|---|---|
| Ansible Vault (`ansible/group_vars/all/vault.yml`) | Every secret a host needs: API tokens, app passwords and hashes, OIDC secrets, backup repo passwords | Ansible, at run time |
| Vaultwarden | Every credential the owner needs, including the Ansible vault password, plus a paper copy of the critical ones | The owner; rbw on the admin PCs |
| OpenTofu state encryption | The state file and plans (`terraform.tfstate` is committed) | OpenTofu, with `TF_VAR_state_passphrase` |

## Ansible Vault

`vault.yml` is one encrypted file of `vault_*` keys. Other files refer to a key by name and never hold the value:

```yaml
authelia_secrets:
  session_secret: { env: AUTHELIA_SESSION_SECRET, value: "{{ vault_authelia_session_secret }}" }
  storage_key: { env: AUTHELIA_STORAGE_ENCRYPTION_KEY, value: "{{ vault_authelia_storage_key }}" }
```

| Check | Where | Fails when |
|---|---|---|
| Header | Pre-push gate | `vault.yml` does not start with `$ANSIBLE_VAULT` |
| [vault-encrypted-check.sh](../../scripts/vault-encrypted-check.sh) | CI (all history), pre-push gate (pushed range) | Any commit ever held a plaintext `vault.yml` |
| Rule HL-05 | Conftest, CI and pre-push | A variable named `*password`, `*passphrase`, `*secret`, `*token` or `*key` holds anything but `{{ vault_* }}` or an env var name |
| gitleaks | CI and pre-push | A known-format or high-entropy secret appears anywhere |

`ansible.cfg` sets no vault password file: every run passes `--vault-password-file ../scripts/rbw-vault-pass` or `--ask-vault-pass`.

## On the hosts

Secrets land as root-owned files, never as arguments, and the tasks that write them use `no_log: true`:

```yaml
- name: Cloudflare token env file
  ansible.builtin.copy:
    dest: /etc/caddy/cloudflare.env
    content: "CF_API_TOKEN={{ vault_cloudflare_api_token }}\n"
    owner: root
    mode: "0600"
  no_log: true
```

Authelia reads its secrets through `<ENV>_FILE` variables from `/etc/authelia/secrets` (root:authelia, 0440); Alertmanager reads its webhook URLs from files (`webhook_url_file`, `url_file`).

## rbw on the admin PCs

rbw reads one item from the Vaultwarden account `ops` per command; the owner unlocks it only for the command and locks it right after. The helper scripts exit 1 when rbw is locked and never prompt:

```bash
cd ~/homelab-iac && scripts/play services gatus
```

The run's output is saved, so a task that uses a secret has `no_log: true`, or `diff: false` on a file task; the gate and CI check it (ADR-027 A10).

Items, setup and fallback: [rbw runbook](../runbooks/rbw.md), [ADR-005](../decisions/ADR-005-ssh-and-pve-sudo-from-rbw.md).

## Handling rules

- A new secret is generated in Vaultwarden, copied to paper and tested from the stored copy at once, never typed into `echo` or `printf` ([INC-001](../incidents/INC-001-vault-password-loss.md)).
- A secret value is never pasted into chat, a ticket or a log; evidence names the key or shows a hash ([INC-002](../incidents/INC-002-immich-db-passwords-in-chat.md)).
- Every copy is tested quarterly in the [secrets recovery test](../policies/backup-policy.md#secrets-recovery-test).
- A leak follows the [leaked secret playbook](../incident-response.md#leaked-secret-in-git).
- Inventory of keys and algorithms: [cryptography inventory](../inventories/crypto-inventory.md).
