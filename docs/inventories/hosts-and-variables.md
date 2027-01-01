# Hosts and variables

The Ansible inventory ([ansible/inventory.yml](../../ansible/inventory.yml)) and the shared variables ([group_vars/all/main.yml](../../ansible/group_vars/all/main.yml)) are the source of truth for hosts, addresses and routing. The guest list is also in `terraform/`; rule HL-04 fails CI if the two disagree. Owner devices, the router and accounts are in the [asset inventory](asset-inventory.md).

## Groups

| Group | Hosts | Connection |
|---|---|---|
| (top level) | pve | `phat` over the tailnet name `pve.tail35e118.ts.net`, sudo with a password |
| `containers` | tailscale, caddy, monitoring, gatus, authelia, adguard, terminal | `root` with the admin PCs' SSH keys |
| `vms` | docker, hermes, authentik, polka, n8n | `phat`, passwordless sudo |
| `alloy` | Every guest and pve | Log shipping membership only |

## Host variables

| Variable | Hosts | Meaning |
|---|---|---|
| `ansible_host` | All | Address; the VMID is derived from it (100 + last octet) |
| `firewall_rules` | All guests | Extra nftables input rules for `roles/firewall`, each limited to a source |
| `firewall_output_policy`, `firewall_output_first`, `firewall_output_rules`, `firewall_sets` | terminal, hermes, authentik, polka, n8n | Egress chain and named sets for `roles/firewall`; `firewall_output_first` rules come before the loopback accept; the default `accept` renders no output chain ([ADR-026](../decisions/ADR-026-web-terminal-claude-code.md), [ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md)) |
| `firewall_forward_block` | polka | `true`: containers reach no private address and have no IPv6, and Docker does not start without nftables ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md)) |
| `polka_start` | group_vars | Off (default): a run places Polka's files and starts nothing ([ADR-035](../decisions/ADR-035-polka-install-backup-watch.md) #1). The image, its ID and `polka_emergency_stop` are in `roles/polka/defaults/main.yml` |
| `backup_exclude` | group_vars | Guests left out of vzdump and homelab-check's backup age check (CT 121, VM 124) |
| `homelab_checks` | group_vars | The checks in `homelab-check` that report to Prometheus, with their CIS numbers, maximum age and Discord words ([monitoring](../concepts/monitoring.md#results-per-check)) |
| `discord_webhook_url_later` | group_vars | Webhook of the channel Read later; the Urgent one until the vault has `vault_discord_webhook_url_later` (B-134) |
| `base_sudo_user` | gatus | Log in as `phat` with sudo instead of root ([ADR-007](../decisions/ADR-007-ct-sudo-user.md)) |
| `shell_users` | terminal | Accounts that may log in without an SSH key, besides `base_login_users` (B-52) |
| `caddy_auth_sources` | caddy | Addresses allowed to reach `auth.ixphat.xyz` |
| `loki_senders`, `alloy_push_relay` | monitoring | Who may push logs to CT 116; push-only relay in front of Loki |
| `alloy_files` | pve, hermes | Log files shipped besides the journal (pveproxy access log; Hermes `agent.log`, ADR-028) |
| `alloy_limit` | hermes | Log streams with a line limit before Loki (ADR-028 A28) |
| `docker_apps` | docker | Compose app roles to apply, in order |
| `backup_dir`, `backup_keep`, `backup_gid` | docker | App backup folder, days kept on the VM, group that Syncthing reads with |
| `docker_lan_ports` | docker | Published ports open to the LAN (Syncthing 22000); all others are Caddy-only |
| `n8n_out` | n8n | The addresses that n8n may reach outside, per service ([ADR-015](../decisions/ADR-015-n8n-control-report.md) #7, [refresh](../runbooks/n8n.md#an-address-changed)) |
| `docker_no_egress` | authentik | `true`: no container opens a connection to anything outside the VM ([ADR-033](../decisions/ADR-033-authentik-trial.md)) |
| `immich_instances` | docker | Immich instances with port and uid; data on virtiofs mapping `immich-<name>` |

## Shared variables

| Variable | Read by | Meaning |
|---|---|---|
| `caddy_proxies` | caddy, adguard, authelia, monitoring, gatus, homepage | The sites that are on: `caddy_sites` without the `passkey_only` ones while `authelia_passkey_only` is `false`, and without the `shell` ones while `authelia_forward_auth` is `false` |
| `caddy_sites` | Through `caddy_proxies` | One entry per site: `name`, `backend`, optional `probe`, `auth`, `backend_cert`, `dns`, `stream_timeout`, `passkey_only`, `shell`, `paused` |
| `immich_on` | immich, homepage, and through `caddy_sites`' `paused` gatus and monitoring | `false` per instance: off on purpose, started by hand ([runbook](../runbooks/immich-on-demand.md), B-132) |
| `authelia_passkey_only` | authelia, and all readers of `caddy_proxies` | `true` turns TOTP off for every site and `admin`, `hermes` and `n8n` on ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A7) |
| `iam_access`, `authentik_apps` | authentik | Which role a department has in which app, and the apps ([ADR-033](../decisions/ADR-033-authentik-trial.md)) |
| `proxy_domain` | Same | `ixphat.xyz` |
| `authelia_forward_auth` | caddy, and all readers of `caddy_proxies` | `false` removes every Authelia check and the sites marked `shell`: `term`, `admin`, `hermes` and `n8n` (break-glass, [ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A11) |
| `base_login_users`, `base_ssh_keys`, `base_sudo_rule`, `base_root_login` | base, homelab-check | Who logs in to a machine, with which keys and which sudo rule; the daily access check compares them (B-52) |
| `pve_accounts`, `pve_tokens`, `pve_custom_roles`, `pve_acls` | host.yml, homelab-check | Accounts, tokens, own roles and rights in Proxmox, made by `host.yml` and compared every day (B-52) |
| `pve_lan_ip` | host.yml, monitoring | pve's LAN address; `ansible_host` is its tailnet name |
| `homelab_timezone` | base, immich | `Asia/Bangkok` |
| `dns_servers` | host.yml | pve's resolvers, independent of the DNS guests |
| `data_disk_uuid`, `data_disk_path`, `backup_path` | host.yml | Data disk, mount point and vzdump folder (mount only, never formatted) |
| `backup_job_opts` | host.yml | Nightly vzdump schedule and retention |
| `pve_dir_mappings` | host.yml, `terraform/docker.tf` | virtiofs folders attached to VM 120 (rule HL-06) |
| `phat_ssh_keys` | base, host.yml, `terraform/` | One public key per admin PC |
| `terminal_ssh_keys` | base, host.yml | CT 121's key, on every guest its firewall rule covers, so not on CT 121 itself ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) #8, A14) |
| `tofu_privs`, `tofu_node_privs`, `tofu_vm_privs`, `tofu_token_ids` | host.yml | OpenTofu API role privileges and one token per admin PC |
| `retention_enforce` | host.yml, base, docker, immich | Applies the log and data retention values (B-33) |

OpenTofu reads `phat_ssh_keys` and `pve_dir_mappings` from the same file, so each value exists once:

```hcl
locals {
  phat_ssh_keys = yamldecode(file("${path.module}/../ansible/group_vars/all/main.yml")).phat_ssh_keys
}
```

## Role variables

Each role keeps its own variables in `roles/<role>/defaults/main.yml`, prefixed with the role name. Pins follow one pattern, read by [scripts/software-inventory.py](../../scripts/software-inventory.py) and checked by rules HL-01 and HL-02:

| Pattern | Example |
|---|---|
| `<role>_version` + `<role>_sha256` | `offsite_backup_restic_version`, `offsite_backup_restic_sha256` |
| `<role>_image` (tag and digest) | `homepage_image: ghcr.io/gethomepage/homepage:v2.9.1@sha256:…` |
| apt version pin | `authelia_version: 4.39.28-1` |

## Secrets

Secrets are `vault_*` keys in the encrypted `group_vars/all/vault.yml`. Other files only reference them, and rule HL-05 fails CI if a secret-named variable holds anything else ([secrets](../concepts/secrets.md)).

## Precedence

Lowest to highest: role defaults, `group_vars/all`, inventory host variables, extra vars (`-e`). The CM-01 guard's checks read git and the clock directly, never a variable, so a forged `-e` cannot pass them. The only bypass is `-e cm01_override='<reason>'`, by design, logged as a CM-01-E entry.
