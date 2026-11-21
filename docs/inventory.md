# Asset and account inventory

Covers CIS 1.1, 1.2, 5.1, 5.3, 6.1, 6.2. Guests come from `terraform/*.tf` and `ansible/inventory.yml`, which stay the source of truth; this page adds what is not in code. Risks are in the [risk register](risk-register.md). Review quarterly with the risk register; next review **2027-02-15**.

## 1.1 Devices

| Asset | Address | Role | Managed by |
|---|---|---|---|
| pve (Proxmox host; Dell OptiPlex 5060, BIOS 1.29.0, RAM DIMM1/2 8 GB + DIMM3/4 4 GB: keep this layout, INC-003) | 192.168.1.42 | Hypervisor, backups to `backup-hdd` | `ansible/host.yml` |
| CT 113 tailscale | 192.168.1.13 | Tailscale subnet router | `terraform/tailscale.tf`, `roles/tailscale` |
| CT 114 pihole | 192.168.1.14 | DNS | `terraform/pihole.tf`, `roles/pihole` |
| CT 115 caddy | 192.168.1.15 | Reverse proxy, TLS | `terraform/caddy.tf`, `roles/caddy` |
| CT 116 monitoring | 192.168.1.16 | Prometheus, Grafana, Alertmanager | `terraform/monitoring.tf`, `roles/monitoring` |
| CT 117 gatus | 192.168.1.17 | Status page (Gatus, built from source, R-031) | `terraform/gatus.tf`, `roles/gatus`, `scripts/build-gatus.sh` |
| CT 118 authelia | 192.168.1.18 | SSO + MFA portal (Authelia) | `terraform/authelia.tf`, `roles/authelia` |
| VM 120 docker | 192.168.1.20 | Vaultwarden, Immich ×2, Syncthing, ezBookkeeping, Homepage | `terraform/docker.tf`, `docker_apps` |
| Router (ISP fiber ONT, True Gigatex T625Pro since 2026-11-17) | 192.168.1.1 | Gateway, DHCP .50–.99 | ISP (TR-069), [router-baseline.md](router-baseline.md), E-042 |
| ExpertBook (Windows 11) | DHCP (seen at .50 and .51, Ethernet) | Admin PC, backup copy | Manual, E-009 |
| Fedora PC | Off-site | Admin PC, backup copy | Manual, B-02 |

Static addresses: .11–.49, VMID = 100 + last octet.

**Tailnet** (all owner's): ExpertBook, Fedora PC, iPhone, iPad, CT 113, pve (`tag:pve`, B-10, E-020).

**Other LAN devices** (out of scope, no admin access; DHCP): air conditioner, IP camera, 5 phones, 1 iPad, guests' phones.

## 1.2 Unauthorized devices (quarterly)

1. From pve as root: `nmap -sn -n 192.168.1.0/24` (discovery only, no port scan; install, run, purge). Then router → DHCP client list: every lease must be a device above or a known family device.
2. `tailscale status` on CT 113 (or the admin console): every machine must be the owner's.
3. Unknown device: block it (router MAC filter or remove from the tailnet), then follow [incident-response.md](incident-response.md).

## 5.1 Accounts

| System | Account | Kind | Login |
|---|---|---|---|
| pve | `phat@pam` | Admin (sudo, Administrator role) | SSH key; GUI TOTP (E-001) |
| pve | `root@pam` | Built-in admin | GUI only with TOTP (E-002); SSH off |
| pve | `tofu@pve` | Service (token only, TofuLXC/TofuVM) | API token |
| pve | `prometheus@pve` | Service (token only, PVEAuditor) | API token |
| CTs 113–118 | `root` | Admin | SSH key (`phat_ssh_keys`) |
| VM 120 | `phat` | Admin (sudo) | SSH key |
| Vaultwarden | owner; `/admin` | User; admin | Master password + TOTP (E-004); `/admin` off by default (E-014) |
| Vaultwarden | `ops` (owner) | User: only the seven `homelab-*` items, read by rbw on both admin PCs (E-069, ADR-005) | Master password (Argon2id KDF) + TOTP (Ente Auth); invited via `/admin`, signups stay off |
| Authelia | `phat` (group `admins`) | Admin (SSO for the apps behind it) | Password + passkey/TOTP |
| Immich family, camellia | owner, admin account | Admin (users, jobs; settings come from the repo) | Password; break-glass only once password login is off (`immich_password_login`) |
| Immich family, camellia | owner, daily account (also the mobile app) | User | Authelia OIDC, linked by hand (Account Settings → OAuth); no `immich_role` claim and Auto Register off, so OIDC never creates users or admins |
| ezBookkeeping | owner, one daily account (web + phone PWA) | Admin | Authelia OIDC (two factors), linked by hand (Security → Third-Party Login); password login off, break-glass only (`ezbookkeeping_password_login`); auto-register off, so OIDC never creates users |
| Grafana, Pi-hole, Syncthing GUI | `admin` / `phat` | Admin | Password from vault (R-023) |
| Homepage | (none of its own) | Viewer (read-only dashboard) | Authelia login (password + passkey/TOTP) |
| Immich family, camellia | API key `homepage` | Service (`server.statistics` only) | Key in vault |
| Grafana | service account `homepage` | Service (Viewer; created by hand, not provisioned) | Token in vault |
| Router | ISP user account | Admin | Default password (R-026) |
| SaaS: GitHub, Cloudflare, Tailscale (via GitHub), healthchecks.io, Discord | owner | Admin | MFA where evidenced (E-007, E-008) |

Single user: the owner is the only user of every app and of Pi-hole (via Tailscale DNS, ADR-001); the household uses the router's DNS (1.1.1.1, 1.0.0.1).

## Certificate Transparency (quarterly)

Search crt.sh for `ixphat.xyz`: every cert issued by us must be the Caddy wildcard `*.ixphat.xyz`; Google Trust Services certs are Cloudflare Universal SSL. Any new specific name means a per-name cert was issued somewhere: find out where. Baseline in E-036.

## 6.1 Granting access

Self-signup is off everywhere (Vaultwarden, ezBookkeeping, Immich). Only the owner creates accounts, one per person, never shared. Service accounts get a token with the least role and a vault entry; pve users and tokens are added in `ansible/host.yml`.

## 6.2 Revoking access

Same day the need ends: disable or delete the app account; remove SSH keys from `phat_ssh_keys` and run `host.yml` + `services.yml`; remove the device from the tailnet; delete the pve token in `host.yml` and the GUI. A lost device follows [incident-response.md](incident-response.md).

## 5.3 Dormant accounts (quarterly)

Check every row of 5.1 and each app's user list: an account unused for 45 days or not needed any more is disabled or removed. Record the review below.

## Review log

| Date | 1.2 devices | 5.3 accounts | Result |
|---|---|---|---|
| 2026-11-15 | Tailnet: 5 devices, all owner's; iPad last seen 87 days ago, kept (still in use). LAN: owner listed devices from memory, router lease table not checked yet | Every app has only the owner's account; pve users and tokens match `host.yml` | No unknown device or account (E-016) |
| 2026-11-15 | Ping sweep from pve: 11 hosts; all servers and .50 (ExpertBook) match; .51, .54, .56 unidentified (.56 randomized MAC, likely a phone). Router lease table blocked (E-011) | — | Open: identify .51, .54, .56 once the router password is reset (E-017) |
| 2026-11-17 | Router swapped by the ISP; lease table after reboot: ExpertBook .50, Windows 10 PC .51, phones .52, .56; two randomized-MAC Wi-Fi clients still at .35 and .41 (static range) | — | Open: identify and move .35, .41 (R-033, B-15) |
| 2026-11-19 | Router "Lan Host Information" after a router reboot: every client in .50–.61. .35/.41 were the owner's iPad and iPhone (randomized MACs), now .55/.61; father's PC .50, ExpertBook .51, three household phones, IP camera, air conditioner. Ping sweep of .11–.49 from pve: only the guests | — | No unknown device; static range clear, R-033 closed (E-079) |
