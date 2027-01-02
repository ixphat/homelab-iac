# Asset and account inventory

Covers CIS 1.1, 1.2, 2.3, 5.1, 5.3, 6.1, 6.2. Guests come from `terraform/*.tf` and `ansible/inventory.yml`, which stay the source of truth; this page adds what is not in code. Risks are in the [risk register](../risk-register.md). Review quarterly with the risk register; next review **2027-02-15**.

## 1.1 Devices

| Asset | Address | Role | Managed by |
|---|---|---|---|
| pve (Proxmox host; Dell OptiPlex 5060, BIOS 1.29.0, RAM DIMM1/2 8 GB + DIMM3/4 4 GB: keep this layout, INC-003) | 192.168.1.42 | Hypervisor, backups to `backup-hdd` | `ansible/host.yml` |
| CT 113 tailscale | 192.168.1.13 | Tailscale subnet router | `terraform/tailscale.tf`, `roles/tailscale` |
| CT 115 caddy | 192.168.1.15 | Reverse proxy, TLS | `terraform/caddy.tf`, `roles/caddy` |
| CT 116 monitoring | 192.168.1.16 | Prometheus, Grafana, Alertmanager | `terraform/monitoring.tf`, `roles/monitoring` |
| CT 117 gatus | 192.168.1.17 | Status page (Gatus, built from source, R-031) | `terraform/gatus.tf`, `roles/gatus`, `scripts/build-gatus.sh` |
| CT 118 authelia | 192.168.1.18 | SSO + MFA portal (Authelia) | `terraform/authelia.tf`, `roles/authelia` |
| CT 119 adguard | 192.168.1.19 | DNS filter for the owner's devices (AdGuard Home, ADR-017; Tailscale global nameserver since B-83) | `terraform/adguard.tf`, `roles/adguard` |
| CT 121 terminal | 192.168.1.21 | Web terminal with Claude Code (ttyd, tmux), egress rules per user: `claude` reaches public websites over HTTPS, no internal address (A8.1); `phat` GitHub, Vaultwarden, pve over the tailnet and guest SSH ([ADR-026](../decisions/ADR-026-web-terminal-claude-code.md); [ADR-027](../decisions/ADR-027-workplace-on-ct-121.md), E-220) | `terraform/terminal.tf`, `roles/terminal` |
| VM 122 hermes | 192.168.1.22 | Hermes Agent, the owner's personal assistant on Discord and at `hermes.ixphat.xyz`; every internal range dropped ([ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md)) | `terraform/hermes.tf`, `roles/hermes` |
| VM 123 authentik | 192.168.1.23 | Login server on trial for Grafana (authentik with PostgreSQL); its containers open no connection to the outside ([ADR-033](../decisions/ADR-033-authentik-trial.md), [runbook](../runbooks/authentik.md)) | `terraform/authentik.tf`, `roles/authentik` |
| VM 124 polka | 192.168.1.24 | The owner's Discord bot with PostgreSQL and a Cloudflare Tunnel, **not installed yet**; a firewall keeps its containers out of the home network ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md), [ADR-035](../decisions/ADR-035-polka-install-backup-watch.md), [runbook](../runbooks/polka.md)) | `terraform/polka.tf`, `roles/polka` |
| VM 125 n8n | 192.168.1.25 | Weekly control report to Discord (n8n); reads Prometheus and public pages, holds no key ([ADR-015](../decisions/ADR-015-n8n-control-report.md), [runbook](../runbooks/n8n.md)) | `terraform/n8n.tf`, `roles/n8n` |
| VM 120 docker | 192.168.1.20 | Vaultwarden, Immich ×2, Syncthing, ezBookkeeping, Homepage, Seafile (parallel run, ADR-023), fihnancee (ADR-036) | `terraform/docker.tf`, `docker_apps` |
| Router (ISP-managed fiber ONU, since 2026-11-17) | 192.168.1.1 | Gateway, DHCP .50–.99 | ISP (TR-069), [router-baseline.md](router-baseline.md), E-042 |
| ExpertBook (Windows 11) | DHCP (seen at .50 and .51, Ethernet) | Admin PC, backup copy | Manual, E-009 |
| Fedora PC | Off-site | Admin PC, backup copy | Manual, B-02 |
| Travel router (GL.iNet GL-MT3000; never on the home LAN as gateway) | Own LAN, not the home LAN; tailnet `tag:travel-router` | Private Wi-Fi for the owner's devices on other networks; DNS to .19 only ([ADR-029](../decisions/ADR-029-travel-router-beryl-ax.md)) | Manual, [travel-router-baseline.md](travel-router-baseline.md), B-111 |

Static addresses: .11–.49, VMID = 100 + last octet.

**Tailnet** (all owner's): ExpertBook, Fedora PC, iPhone, iPad, CT 113, pve (`tag:pve`, B-10, E-020), CT 121 (`tag:terminal`, ADR-027, E-220).

**Other LAN devices** (out of scope, no admin access; DHCP): household devices.

### Move the domain to the new registrar

**Next step by 2027-05-15**: move `ixphat.xyz`. The domain expires 2027-07-05, and every site and its certificate need it. After the move, write the new expiry date and the next date here. The weekly report (ADR-015) and the Monday CI job read this line through the roadmap.

## 1.2 Unauthorized devices (quarterly)

1. From pve as root: `nmap -sn -n 192.168.1.0/24` (discovery only, no port scan; install, run, then `apt-get purge -y nmap nmap-common`: purging nmap alone left nmap-common, 2026-11-23). Then router → DHCP client list: every lease must be a device above or a known family device.
2. `tailscale status` on CT 113 (or the admin console): every machine must be the owner's.
3. Tailscale policy (B-57): https://login.tailscale.com/admin/acls/file must equal [tailscale-policy.hujson](../tailscale-policy.hujson); copy the console text into a file and `diff -B` it with the repo copy (the repo file keeps the console's own layout, so in sync = no output; `-B` skips blank lines the paste adds). Keep the diff output (empty or not) under `docs/evidence/` as `tailscale-policy-<date>.txt`; any difference is a console-only change: put it back as code or revert it.
4. Unknown device: block it (router MAC filter or remove from the tailnet), then follow [incident-response.md](../incident-response.md).

## 2.3 Unauthorized software (monthly)

Authorized software = what the code declares ([software-inventory.md](../software-inventory.md), generated from the repo) plus the Debian/PVE base system. Done at the monthly check in [vulnerability-management.md](../policies/vulnerability-management.md#cadence).

1. From `ansible/`, read-only: `ansible-playbook software-drift.yml` (usual rbw/ssh-agent wrapper, `--check --diff` works the same; no become password needed). Per host it lists manually installed apt packages, running services and, on VM 120, running containers, and fails on any line that differs from `ansible/software-baseline/<host>.txt`.
2. Each difference is either explained by a commit since the last review (then refresh the baseline: same command without `--check` and with `-e software_baseline_write=true`, which writes only on the admin PC, review `git diff ansible/software-baseline`, commit) or is unauthorized: remove it (as code where possible), or record a time-boxed exception in the [risk register](../risk-register.md). Unknown and suspicious = [incident-response.md](../incident-response.md).
3. Log the result as one evidence entry (hosts checked, differences, action).

Between monthly checks, `homelab-check` on pve runs the same comparison (login-session `user@<uid>` units ignored) every Monday 08:00 and alerts Discord on a difference (B-98). It reads pve's copy of the baselines, which `host.yml` refreshes: after committing a baseline change, run `host.yml --skip-tags upgrade` (pve) too.

Not covered: the two admin PCs (installed apps are listed only by `scripts/pc-evidence.*`, not compared). First run and baseline: 2026-11-23 (E-101).

## 5.1 Accounts

Columns: **MFA** = second factor at login (E-ID where evidenced); **Credential** = where the secret lives, by name only: `ops` items are the 13 `homelab-*` items read by rbw ([rbw.md](../runbooks/rbw.md)), `vault_*` keys are in ansible-vault (`ansible/group_vars/all/vault.yml`), "main vault" = the owner's own Vaultwarden account (item names there are not recorded in the repo: unverified); **Grant / revoke** = where the account is created and removed (process in [6.1](#61-granting-access) and [6.2](#62-revoking-access)).

| System | Account | Kind | Login | MFA | Credential | Grant / revoke |
|---|---|---|---|---|---|---|
| pve | `phat@pam` | Admin (sudo, Administrator role) | SSH key; GUI password | GUI TOTP (E-001); SSH key + passphrase | sudo: `homelab-pve-sudo` (`ops`), hash `vault_phat_password_hash`; SSH passphrases `homelab-ssh-expertbook`, `homelab-ssh-fedora`, `homelab-ssh-terminal` (`ops`) | `ansible/host.yml` (`pveum user add`, create-only password); keys via `phat_ssh_keys` and `terminal_ssh_keys` (exclusive) |
| pve | `root@pam` | Built-in admin | GUI only; SSH off | TOTP (E-002), recovery keys offline (E-003) | Main vault (item name unverified) | Built-in, cannot be removed; root SSH off in `ansible/host.yml` |
| pve | `tofu@pve`, tokens `!expertbook`, `!fedora`, `!terminal` (CT 121, ADR-027) | Service (TofuLXC on /, TofuVM on `/vms/<id>`, TofuNode on the node, PVEMappingUser on the directory mappings) | API token, one per admin PC (E-055, E-056) | n/a (token) | `homelab-pve-token-expertbook`, `homelab-pve-token-fedora`, `homelab-pve-token-terminal` (`ops`) | `ansible/host.yml` (`tofu_token_ids`); revoke: remove its ID from `tofu_token_ids` first (else `host.yml` makes a new one), then delete the token in the GUI or `pveum user token remove` |
| pve | `prometheus@pve!exporter` | Service (PVEAuditor, privsep) | API token | n/a (token) | `vault_pve_exporter_token` | `ansible/host.yml`; revoke as above |
| CTs 113–121 | `root` | Admin | SSH key (`phat_ssh_keys`; `terminal_ssh_keys` except on CT 121) | Key + passphrase | `homelab-ssh-*` (`ops`) | OpenTofu seeds keys, `roles/base` keeps them exclusive; revoke = drop the key, run `services.yml` |
| CT 117 | `phat` | Admin (passwordless sudo, B-28 phase 1, E-111) | SSH key | Key + passphrase | `homelab-ssh-*` (`ops`) | `roles/base` with `base_sudo_user: true` (`ansible/inventory.yml`); revoke as above, or `userdel -r phat` + `/etc/sudoers.d/90-phat` ([ADR-007](../decisions/ADR-007-ct-sudo-user.md#rollback)) |
| CT 121 | `claude` | User (no sudo, password locked, no SSH key; R-060) | ttyd at `term.ixphat.xyz` behind Authelia | Authelia 2FA | None of its own | `roles/terminal`; revoke: drop CT 121 or `term` from `caddy_proxies` ([ADR-026](../decisions/ADR-026-web-terminal-claude-code.md#rollback)) |
| CT 121 | `phat` (B-108) | Owner's shell for host runs (no sudo, password locked; R-060) | ttyd at `admin.ixphat.xyz` behind Authelia | Password + passkey, TOTP off | `homelab-ssh-terminal`, `homelab-pve-token-terminal`, `homelab-github-pat-terminal` (`ops`) | `roles/terminal`; revoke: `authelia_passkey_only: false`, drop its key from `terminal_ssh_keys` and `terminal` from `tofu_token_ids`, delete its PVE token ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md#rollback)) |
| claude.ai | Claude Code session on CT 121 | Owner's subscription login (R-063) | OAuth token in `~claude/.claude/.credentials.json` | claude.ai account login | The file, 0600, not in vzdump | `/login` on CT 121; revoke: claude.ai settings or `/logout` |
| VM 120 | `phat` | Admin (passwordless sudo) | SSH key | Key + passphrase | `homelab-ssh-*` (`ops`) | cloud-init (`terraform/docker.tf`), `roles/base`; revoke as above |
| VM 122 | `phat` | Admin (passwordless sudo) | SSH key | Key + passphrase | `homelab-ssh-*` (`ops`) | cloud-init (`terraform/hermes.tf`), `roles/base`; revoke as above |
| VM 122 | UID 10000 (Hermes in its container) | User, no sudo, no lab credential (R-067) | Discord, from the one allowed user ID and channel | Discord 2FA (R-068) | None of its own | `roles/hermes`; revoke: stop the container ([ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md#rollback)) |
| Hermes web page | `owner` | Full control of the agent (R-075) | Password, at `hermes.ixphat.xyz` behind Authelia | The passkey in front of it | Main vault; scrypt hash in `/opt/hermes/data/config.yaml` | Set by hand; change it and restart the container ([incident response](../incident-response.md#hermes-page-or-agent-compromised)) |
| VM 123 | `phat` | Admin (passwordless sudo) | SSH key | Key + passphrase | `homelab-ssh-*` (`ops`) | cloud-init (`terraform/authentik.tf`), `roles/base`; revoke as above |
| authentik | `phat` | The only admin (R-080) | Two passkeys, no password | The passkey checks the person | Main vault and Windows Hello | `roles/authentik`; [lost passkeys](../runbooks/authentik.md#both-passkeys-are-lost) |
| authentik | Three fictional staff accounts | Their department's role in Grafana, nothing else | Passkey | As above | Main vault | Made and closed in the web page, all closed after the exercise |
| authentik | `akadmin` | None: made by the vendor, closed, no password | None | n/a | None | `roles/authentik` keeps it closed |
| VM 124 | `phat` | Admin (passwordless sudo) | SSH key | Key + passphrase | `homelab-ssh-*` (`ops`) | cloud-init (`terraform/polka.tf`), `roles/base`; revoke as above |
| VM 125 | `phat` | Admin (passwordless sudo) | SSH key | Key + passphrase | `homelab-ssh-*` (`ops`) | cloud-init (`terraform/n8n.tf`), `roles/base`; revoke as above |
| n8n | owner | The only account (R-079) | Password, at `n8n.ixphat.xyz` behind Authelia | TOTP in n8n, turned on by hand; each Ansible run says when it is off | Main vault | Made in the web page after the first run; [lost password or factor](../runbooks/n8n.md#password-or-second-factor-is-lost) |
| Discord | webhook of the report channel | Service (may only post there) | Webhook address in n8n's encrypted store and `/opt/n8n/import` on VM 125 | n/a (address) | `vault_n8n_discord_webhook_url` | Delete it in Discord, make a new one |
| Discord | Hermes bot in the owner's private server (not the alert server) | Bot (token; Message Content intent, no Server Members intent) | Token in `/opt/hermes/agent.env` on VM 122 | n/a (token) | `vault_hermes_discord_bot_token` | Reset the token or delete the application in the Discord developer portal (ADR-028 Rollback) |
| OpenCode Go | model key for Hermes | API key (R-070) | Key in `/opt/hermes/agent.env` | n/a (key) | `vault_hermes_opencode_go_api_key` | Revoke at the provider |
| GitHub | fine-grained PAT for Hermes, this repo only since 2027-01-01 (ADR-028 A30), Contents read + Metadata read, expires 2027-01-19 (R-069) | Read-only | Token in `/opt/hermes/agent.env` as `HOMELAB_REPO_PAT` | n/a (token) | `vault_hermes_github_pat` | Revoke in GitHub settings; not renewed when it expires (owner's decision) |
| GitHub | deploy key `hermes-llm-wiki`, private repo `ixphat/hermes-llm-wiki` only, no expiry (R-076) | Read and write, git only | SSH key `/opt/hermes/managed/wiki_key` on VM 122, made there | n/a (key without passphrase) | None: a lost key is replaced | Delete it in that repo's settings ([incident response](../incident-response.md#hermes-wiki)) |
| GitHub | fine-grained PAT for `claude` on CT 121 (B-108): this repo Contents and Workflows read/write, Actions read, Metadata read; `claude-memory` the same; expires 2027-03-22 (ADR-027 A12, R-064) | Write | File in `claude`'s home, 0600 | n/a (token) | Main vault | Revoke in GitHub settings; renew before it expires |
| GitHub | fine-grained PAT for `phat` on CT 121 (B-108): this repo only, Contents and Workflows read/write; expires 2027-03-22 (ADR-027 A7.4) | Write | Read from rbw for each push by `git-push-main`, never stored on CT 121 | n/a (token) | `homelab-github-pat-terminal` (`ops`) | Revoke in GitHub settings; renew before it expires |
| Vaultwarden | owner | User | Master password | TOTP (E-004) | Master password on paper (R-030) | Signups off; created via `/admin` |
| Vaultwarden | `/admin` | Admin | Admin token | None, off by default (E-014, R-023) | `vault_vaultwarden_admin_token` (argon2 hash) | Off unless `-e vaultwarden_admin_enabled=true` for one run (`roles/vaultwarden`) |
| Vaultwarden | `ops` (owner) | User: only the 13 `homelab-*` items, read by rbw on both admin PCs and by `phat` on CT 121 (E-069, ADR-005; three for the USB copy on the ExpertBook, ADR-013; three for CT 121, ADR-027) | Master password (Argon2id KDF) | TOTP, Ente Auth (E-083) | Master password on paper (R-030) | Invited via `/admin`, signups stay off; revoke = delete the user in `/admin` |
| Authelia | `phat` (group `admins`) | Admin (SSO for the apps behind it) | Password | Passkey (two_factor policy; TOTP off, ADR-027 A7) | `vault_authelia_phat_password_hash` | File backend (`roles/authelia`); revoke = remove from the users file, run `services.yml` |
| Immich family, camellia | owner, admin account | Admin (users, jobs; settings come from the repo) | Password; break-glass only (`immich_password_login`) | None (break-glass, R-023) | Main vault (item names unverified) | Created at first start; Auto Register off |
| Immich family, camellia | owner, daily account (also the mobile app) | User | Authelia OIDC, linked by hand (Account Settings → OAuth) | Via Authelia (E-066) | Authelia login | No `immich_role` claim, Auto Register off: OIDC never creates users; revoke = delete the user in Immich |
| Immich family, camellia | API key `homepage` | Service (`server.statistics` only) | Key | n/a (key) | `vault_homepage_immich_family_key`, `vault_homepage_immich_camellia_key` | Made by hand in Immich; revoke = delete the key there |
| ezBookkeeping | owner, one daily account (web + phone PWA) | Admin | Authelia OIDC (Security → Third-Party Login); password login break-glass only (`ezbookkeeping_password_login`) | Via Authelia | Authelia login; password: main vault (unverified) | Registration and auto-register off; revoke = delete the user |
| fihnancee | owner, the only account | Admin | Passkey, or password plus authenticator code, in the app itself | Yes, in the app | Main vault; backup codes there too | The first visitor signs up, then sign-up is closed ([ADR-036](../decisions/ADR-036-fihnancee-on-vm-120.md)); sign-in devices: in the app |
| Seafile | local admin (break-glass) | Admin (system admin) | Password (local login stays on for it) | TOTP in Seafile (`ENABLE_TWO_FACTOR_AUTH`), enrolled by the owner | `vault_seafile_admin_email`, `vault_seafile_admin_password` (first start only); password in Vaultwarden | Created at first start (`roles/seafile`, ADR-023); revoke = deactivate in System Admin → Users |
| Seafile | owner, daily account (web, desktop and phone apps) | User | Authelia OIDC (Seafile creates it at the first OIDC login); password login off for it (`DISABLE_ADFS_USER_PWD_LOGIN`) | Via Authelia | Authelia login | Signup off; revoke every login and key at once with `seafile-sign-out` ([steps](../runbooks/seafile-lost-device.md)) |
| Grafana | `admin` (local) | Admin, break-glass | Password, login off unless `-e monitoring_grafana_password_login=true` | None (R-023) | `vault_grafana_admin_password` (first start only) | `roles/monitoring`; reset with `grafana cli admin reset-admin-password` |
| Grafana | `phat` | Editor (group `admins`) | Authelia OIDC (E-063) | Via Authelia | Authelia login | No `admins` group = no login. Not reachable while Grafana is on authentik (ADR-033) |
| Grafana | `phat@iam.ixphat.xyz` | Editor (department `owner`, `iam_access`) | authentik OIDC (E-239, trial) | The passkey checks the person | authentik login | One department with a role in `iam_access`, else no login |
| Grafana | service account `homepage` | Service (Viewer; created by hand, not provisioned) | Token, expires 2027-11-16 (B-13) | n/a (token) | `vault_homepage_grafana_token` | Grafana UI → Service accounts; revoke = delete the token |
| AdGuard Home | `phat` (web UI) | Admin | Password (bcrypt hash in the config) | Via Authelia (`auth: true`; AdGuard has no 2FA) | `vault_adguard_password_hash`; password in Vaultwarden (main) | `roles/adguard`; hash = `htpasswd -nBC 12 phat` (prompts), part after `phat:` into vault; rotate = new hash, `--limit adguard` run (ADR-017) |
| Syncthing | GUI `phat` | Admin, SSH tunnel only | Password | None; SSH key to reach it (R-023) | `vault_syncthing_gui_password_hash` | `roles/syncthing` |
| Homepage | (none of its own) | Viewer (read-only dashboard) | Authelia login | Via Authelia | — | `auth: true` in `caddy_proxies` |
| Router | ISP user account | Admin | Password (E-192) | None (B-25) | main vault | ISP-managed (R-034) |
| Travel router | `root` (web admin, the only account) | Admin, LAN only | Password (B-111) | None (no WAN admin, ADR-029 #4) | main vault, with the config backup | Reset to factory settings; remove its machine in the Tailscale console |
| GitHub | owner | Admin (repo, CI; also the Tailscale identity) | Passkey | Passkey + TOTP (E-007) | Main vault (unverified); recovery codes on paper (E-083) | No collaborators besides the owner (`gh api …/collaborators`, 2026-11-21); revoke = settings → sessions, SSH keys, tokens |
| Tailscale | owner (GitHub identity) | Admin (tailnet, ACLs) | Via GitHub | Via GitHub (E-006) | — | Devices: approve/remove in the admin console; device approval on (E-146, 2026-11-28); auth keys `vault_tailscale_authkey`, `vault_tailscale_pve_authkey` |
| Cloudflare | owner; API token | Admin; scoped API token | Password; token | TOTP (E-008); n/a (token) | Main vault (unverified); `vault_cloudflare_api_token` | Revoke the token in the dashboard, new one into ansible-vault |
| Backblaze B2 | owner; application key `vm120-offsite-backup-files` (one bucket: `listFiles`, `readFiles`, `writeFiles`, `readBuckets`; B-56, E-147); application key `usb-offline-readonly` (same bucket, read-only, ADR-013) | Admin; scoped key; scoped read-only key | Password; key; key | Set by the owner at signup, **unverified** until E-142; n/a (key) | Main vault; `vault_offsite_backup_key_id`, `vault_offsite_backup_key`; `ops` item `homelab-b2-readonly` | Delete the key in App Keys (cuts all access), new one into ansible-vault (ADR-012) or the `ops` item (ADR-013); VM 120's key is made and revoked only with `scripts/b2-keys.sh` (native API): the web console can't set its capabilities and doesn't list it (ADR-012 amendment 2026-11-28) |
| Tailscale API | OAuth client `homelab-check C1 pve read-only` (created 2026-11-28, ADR-014 C1) | Service, read-only: `policy_file:read`, `devices:core:read`, `devices:posture_attributes:read` | Client ID + secret (OAuth client credentials, 1 h tokens) | n/a (service) | Main vault (unverified); `vault_tailscale_oauth_client_id`, `vault_tailscale_oauth_client_secret` → `/etc/homelab-tailscale-oauth` on pve (root 0600) | Revoke in the admin console → Settings → Trust credentials; then `homelab_check_tailscale_policy: false` |
| healthchecks.io | owner; ping key per project (homelab, `fedora-pc`) | Admin; ping-only keys | Password; key | Security key + TOTP (E-134); n/a (key) | Main vault (unverified); homelab: `vault_healthchecks_ping_key`; `fedora-pc`: `/etc/healthchecks.env` on that PC, not in ansible-vault (E-131) | Rotate the ping key in the project settings |
| Discord | owner; two webhooks | Admin of the alert server; post-only webhooks, one per channel (B-134) | Password; URL | Security key + TOTP (E-134); n/a (URL) | Main vault (unverified); `vault_discord_webhook_url` (Urgent), `vault_discord_webhook_url_later` (Read later) | Delete the webhook in the channel settings, new URL into ansible-vault |

Single user: the owner is the only user of every app and of AdGuard Home (via Tailscale DNS, ADR-001, ADR-017); the household uses the router's DNS (1.1.1.1, 1.0.0.1).

## Certificate Transparency (quarterly)

Search crt.sh for `ixphat.xyz`: every cert issued by us must be the Caddy wildcard `*.ixphat.xyz`; Google Trust Services certs are Cloudflare Universal SSL. Any new specific name means a per-name cert was issued somewhere: find out where. Baseline in E-036.

## 6.1 Granting access

Self-signup is off everywhere (Vaultwarden, ezBookkeeping, Immich). Only the owner creates accounts, one per person, never shared. Service accounts get a token with the least role and a vault entry; pve users and tokens are added in `ansible/host.yml`.

Access to a machine or to Proxmox goes into the code first, then `host.yml` (it gives pve the new list), then `services.yml`. In another order the daily check reports it as [unknown access](../runbooks/alert-help.md#unknown-access) (B-52). What the privileged accounts may do: [privileged accounts](../security/privileged-accounts.md).

## 6.2 Revoking access

Same day the need ends: disable or delete the app account; remove SSH keys from `phat_ssh_keys` and run `host.yml` + `services.yml`; remove the device from the tailnet; delete the pve token in `host.yml` and the GUI. Apps keep their own sessions after the Authelia login ends (R-050): also sign out the app sessions in Immich (both instances), ezBookkeeping and Grafana, and run `seafile-sign-out` for Seafile ([steps](../runbooks/seafile-lost-device.md)). A lost device follows [incident-response.md](../incident-response.md).

## 5.3 Dormant accounts (quarterly)

Check every row of 5.1 and each app's user list: an account unused for 45 days or not needed any more is disabled or removed. Record the review below.

### GitHub third-party access review

Quarterly, with the account review above (B-51, ITGC-AM-01). Owner signs off: Phat. Scope and where to look, each signed in to GitHub:

| What | URL | Keep only |
|---|---|---|
| OAuth apps authorized | https://github.com/settings/applications | Used in the last quarter and still needed |
| GitHub Apps authorized | https://github.com/settings/apps/authorizations | Same |
| GitHub App installations | https://github.com/settings/installations | Same; expected: 2 Claude installs (`homelab-iac`, `claude-memory`) and Renovate (`homelab-iac` only, R-051), all "Only select repositories"; note any with all-repository access (R-028) |
| Personal access tokens (fine-grained and classic) | https://github.com/settings/tokens | Same, with an expiry |
| SSH, signing and GPG keys on the account | https://github.com/settings/keys; agent: `gh api users/ixphat/keys`, `users/ixphat/ssh_signing_keys`, `users/ixphat/gpg_keys` `--jq length` (public endpoints, no token scope needed) | One per admin PC |
| Deploy keys on the repo | `gh api repos/ixphat/homelab-iac/keys --jq length` (agent) | None expected |
| Deploy keys on Hermes's wiki repo | <https://github.com/ixphat/hermes-llm-wiki/settings/keys> (owner, browser) | Exactly one, `hermes-llm-wiki`, with write access (R-076) |

Same review, outside GitHub: every `authorized_keys` file (all users, all hosts) and the PVE token list (`pveum user token list`), compared with `phat_ssh_keys` and `host.yml`. PVE tokens have no expiry (accepted, ITGC-AM-01); this list is their control.

Cloudflare API token `caddy-ixphat-dns` (Cloudflare dashboard → API Tokens, names only): still Zone `Read` + DNS `Edit` on `ixphat.xyz` only. No expiry and no IP filter are accepted ([zero trust assessment](../zero-trust-gap-assessment.md#6-owner-check-results-2026-11-27-appended) N-3, advisor 2026-11-27); this check is their control.

Backblaze B2 application keys: the owner runs `scripts/b2-keys.sh list` (typed master key; the web console doesn't list keys made with the v4 API, E-147). Expected exactly `vm120-offsite-backup-files` (`listFiles`, `readFiles`, `writeFiles`, `readBuckets`) and `usb-offline-readonly`, both on the one bucket; anything else is revoked (advisor decision after round 2026-11-28 part 18).

1. Owner screenshots https://github.com/settings/installations, so the installation total is owner-observed, not agent-reported. Screenshots stay out of the repo.
1. Revoke anything not needed; never used in the quarter = not needed.
2. Record counts before → after per row, no app names, no e-mail addresses: one line in the review log below and one evidence entry; keep the output under `docs/evidence/`.

## Review log

| Date | 1.2 devices | 5.3 accounts | Result |
|---|---|---|---|
| 2026-11-15 | Tailnet: 5 devices, all owner's; iPad last seen 87 days ago, kept (still in use). LAN: owner listed devices from memory, router lease table not checked yet | Every app has only the owner's account; pve users and tokens match `host.yml` | No unknown device or account (E-016) |
| 2026-11-15 | Ping sweep from pve: 11 hosts; all servers and .50 (ExpertBook) match; .51, .54, .56 unidentified (.56 randomized MAC, likely a phone). Router lease table blocked (E-011) | — | Open: identify .51, .54, .56 once the router password is reset (E-017) |
| 2026-11-17 | Router swapped by the ISP; lease table after reboot: ExpertBook .50, the rest household devices; two randomized-MAC Wi-Fi clients still at .35 and .41 (static range) | — | Open: identify and move .35, .41 (R-033, B-15) |
| 2026-11-19 | Router "Lan Host Information" after a router reboot: every client in .50–.61. .35/.41 were the owner's iPad and iPhone (randomized MACs), now .55/.61; ExpertBook .51, the rest household devices. Ping sweep of .11–.49 from pve: only the guests | — | No unknown device; static range clear, R-033 closed (E-079) |
| 2026-11-27 | — | GitHub third-party grants: OAuth apps 15 → 11, GitHub Apps authorized 9 → 4, installations 6 → 2 (both left have all-repository access, R-028); deploy keys 0. Keys and PVE tokens as in E-134 | Unused grants revoked (E-136, B-51) |
| 2026-11-27 (addendum) | — | Both installations restricted to selected repos (0 with all-repository access); PATs classic 0, fine-grained 0; account SSH, signing and GPG keys 0 | Every scope row counted (E-137, B-51) |
| 2026-12-27 (ITGC audit, not a full review) | — | GitHub, read by the owner: OAuth apps 11 → 13, GitHub Apps authorized 4 → 7, 2 installations, 3 tokens, 0 deploy keys on this repo | Nothing revoked; the owner states that all are still used (E-244, AM-03-X1) |
