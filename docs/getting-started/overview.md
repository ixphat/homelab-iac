# Overview

homelab-iac defines a single-node Proxmox homelab as code: OpenTofu creates the guests, Ansible configures them, and every change leaves evidence for audit. One owner operates it and is its only user.

![Lab overview: a device on the tailnet reaches CT 113; CT 119 answers DNS; CT 115 Caddy routes to the apps on VM 120, to the AI agents on CT 121 and VM 122 and to monitoring, asking CT 118 Authelia first for some apps; monitoring alerts to Discord; VM 120 sends encrypted backups off-site, and a monthly offline USB copy is made from the off-site copy](../assets/diagrams/lab-overview.svg)

## Components

| Guest | IP | Role |
|---|---|---|
| pve | .42 | Proxmox VE host; admin access only over the tailnet |
| CT 113 tailscale | .13 | Tailscale subnet router: the only way in |
| CT 115 caddy | .15 | Reverse proxy, wildcard TLS certificate for `*.ixphat.xyz` |
| CT 116 monitoring | .16 | Prometheus, Alertmanager, Grafana, Loki |
| CT 117 gatus | .17 | Status page |
| CT 118 authelia | .18 | Single sign-on with MFA (forward auth and OIDC) |
| CT 119 adguard | .19 | DNS for owner devices, with blocklists |
| VM 120 docker | .20 | Vaultwarden, Immich (two instances), Syncthing, Homepage, ezBookkeeping, Seafile, fihnancee, backup jobs |
| CT 121 terminal | .21 | Web terminals: Claude Code, and the owner's shell for host runs |
| VM 122 hermes | .22 | Hermes Agent, a personal assistant with no lab access |
| VM 123 authentik | .23 | Second login server, on trial with Grafana only ([ADR-033](../decisions/ADR-033-authentik-trial.md)) |
| VM 124 polka | .24 | For the owner's Discord bot, not installed yet; its containers never reach the home network ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md), [ADR-035](../decisions/ADR-035-polka-install-backup-watch.md)) |
| VM 125 n8n | .25 | Weekly control report to Discord ([ADR-015](../decisions/ADR-015-n8n-control-report.md)) |

All addresses are in 192.168.1.0/24. Guest ID = 100 + last octet. Each service runs in its own unprivileged LXC container; VM 120 and VM 122 to VM 125 are full VMs because they run Docker.

## Access

- **Network**: no inbound port is open on the router. Owner devices join a Tailscale tailnet; CT 113 advertises the LAN to it. Tailscale sets AdGuard (CT 119) as the devices' DNS server. Other LAN clients use the router's DNS ([ADR-001](../decisions/ADR-001-pihole-tailscale-dns.md), [ADR-017](../decisions/ADR-017-adguard-home-not-pihole.md)).
- **TLS**: every site name points to Caddy, which holds one wildcard certificate, so site names do not appear in Certificate Transparency logs (E-036).
- **Login**: Authelia is the single login with MFA ([ADR-010](../decisions/ADR-010-authelia-not-authentik.md)). One exception until 2027-01-12: Grafana logs in through authentik, on trial ([ADR-033](../decisions/ADR-033-authentik-trial.md)):

| Method | Sites |
|---|---|
| Forward auth (Caddy asks Authelia before proxying) | Homepage, AdGuard, the web terminals `term` and `admin`, Hermes, n8n |
| OIDC (the app redirects to Authelia) | Immich (both), ezBookkeeping, Seafile |
| OIDC (the app redirects to authentik) | Grafana (trial) |
| Own login | authentik (passkey only, on trial), Vaultwarden (master password is the vault key; Authelia's passkey is stored in it, [R-030](../risk-register.md#r-030)) |
| None (tailnet and LAN only) | Gatus status page |

The site list and the `auth` flag are `caddy_proxies` in [ansible/group_vars/all/main.yml](../../ansible/group_vars/all/main.yml); OIDC clients are in [roles/authelia/defaults/main.yml](../../ansible/roles/authelia/defaults/main.yml).

## Monitoring

Prometheus reads every guest's metrics from the Proxmox API (pve-exporter), scrapes node_exporter on pve and VM 120, and probes every site through Caddy; Alloy ships logs to Loki; Alertmanager sends alerts to Discord; Gatus shows site status; Grafana holds the dashboards. See [log management](../log-management.md).

## Backups

| Copy | What | When |
|---|---|---|
| App backups on VM 120, synced one-way to the admin PCs | Vaultwarden, ezBookkeeping, fihnancee | Nightly |
| Syncthing, one-way and versioned, to the admin PCs | Phone photo library (Immich camellia) | Continuous |
| Offline hard copy | Static photo archive (Immich family) | Once (no new photos) |
| vzdump to the data disk | Every guest | Nightly |
| Off-site (restic to Backblaze B2, encrypted) | App backups and the phone photo library | Daily ([ADR-012](../decisions/ADR-012-offsite-backup-b2.md)) |
| Offline USB (encrypted) | Copy of the off-site repository | Monthly ([ADR-013](../decisions/ADR-013-usb-offline-copy.md)) |

Restores are tested quarterly. Full scope and retention: [backup policy](../policies/backup-policy.md).

## Secrets

- **Ansible Vault**: secrets the code needs live encrypted in `ansible/group_vars/all/vault.yml`; CI fails if any commit holds it unencrypted.
- **Vaultwarden**: holds the vault password and every other credential, with a paper copy.
- **rbw**: CLI client for Vaultwarden; scripts read one secret per command and the owner locks it again after ([rbw runbook](../runbooks/rbw.md)).

## Next

- [Prerequisites](prerequisites.md): tools and access for an admin PC.
- [From code to running service](../concepts/code-to-service.md): how a guest goes from a `.tf` file to a monitored service.
- [Repo layout](repo-layout.md) and [docs index](../README.md).
