# Architecture

One Proxmox VE host runs every service. Each service has its own guest; the guests share one LAN, the host's disks and its uptime.

![Architecture: over the tailnet, admin PCs reach the Proxmox host, phones the apps, and a travel router only DNS; caddy and authelia front the apps VM and the two AI agents (a Claude Code terminal, and Hermes, which has no lab access); monitoring probes and alerts; backups go off-site and to an offline USB copy](../assets/diagrams/homelab.svg)

## Compute

| Layer | What | Defined in |
|---|---|---|
| Host | Proxmox VE 9 on Debian 13, node `pve` | `ansible/host.yml` (asserts PVE 9) |
| LXC guests | One unprivileged container per service, Debian 13 template | `terraform/<host>.tf`, rule HL-04 |
| VM 120 | Debian 13 cloud image, Docker, every compose app | `terraform/docker.tf`, `docker_apps` in the inventory |

VM 120 is a full VM because it runs Docker; it also holds the most data (Vaultwarden, Immich, ezBookkeeping), which concentrates risk in one guest ([R-011](../risk-register.md#r-011)). It has `protection = true` and `lifecycle.prevent_destroy`, so neither the API token nor a stray plan can delete it.

## Storage

| Storage | Device | Holds |
|---|---|---|
| `local-lvm` | System disk, LVM thin pool | Guest root disks |
| `local` | System disk | LXC template and VM cloud image (`templates.tf`) |
| `backup-hdd` | Data disk at `/mnt/data1tb/pve-backup` | Nightly vzdump of every guest |
| virtiofs mappings | Data disk, `/mnt/data1tb/immich-*` | Photo libraries, attached to VM 120 only |

The data disk is mounted by UUID and never formatted by code: `host.yml` checks it is the expected ext4 filesystem before it mounts it. Rule HL-06 allows only subfolders of `/mnt/data1tb` as mappings, never the backup folder and never a CT mount point ([R-008](../risk-register.md#r-008)):

```yaml
pve_dir_mappings:
  immich-family: /mnt/data1tb/immich-family
  immich-camellia: /mnt/data1tb/immich-camellia
```

## Network

- One LAN, `192.168.1.0/24`, on bridge `vmbr0`. Guests take static addresses .11–.49 with VMID = 100 + last octet; the router's DHCP pool is .50–.99.
- No inbound port is open on the router. Admin access and remote app access go through Tailscale: CT 113 advertises the LAN to the tailnet, pve runs its own Tailscale node ([request flow](request-flow.md)).
- pve resolves through `1.1.1.1` and `1.0.0.1` (`dns_servers`), the guests through `1.1.1.1` (set by OpenTofu), so a DNS guest that is down cannot break the host or the other guests. CT 116 resolves through AdGuard Home, then 1.1.1.1 (B-74).

## Filtering

Three layers, each default-deny inbound:

| Layer | Applies to | Allows |
|---|---|---|
| pve firewall | The host | SSH, the GUI (8006) and `tailscale serve` (443) only on `tailscale0`; 8006 and 9100 from CT 116 for metrics; Tailscale UDP 41641 and ICMP from anywhere |
| nftables (`roles/firewall`) | Every guest | SSH only from CT 113 and CT 121; each host's `firewall_rules` from the inventory |
| `DOCKER-USER` chain (`roles/docker`) | Published ports on VM 120 | Only Caddy, except Syncthing's sync port (22000) from the LAN |

Rule HL-03 fails CI if any guest has no play that applies `roles/firewall`. The guest template:

```text
table inet homelab {
  chain input {
    type filter hook input priority 0; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ct state invalid drop
    meta l4proto { icmp, ipv6-icmp } accept
    tcp dport 22 ip saddr {{ hostvars['tailscale']['ansible_host'] }} accept
{% for rule in firewall_rules %}
    {{ rule }}
{% endfor %}
  }
}
```

The pve firewall design and its auto-revert test: [pve management-plane firewall](../security/pve-firewall-plan.md).

## Shared fate

Everything runs on one host, so a host failure takes down the services, their monitoring and the local backups together.

| Failure | What still works |
|---|---|
| pve down | Watchdog stops pinging healthchecks.io, which alerts externally ([R-015](../risk-register.md#r-015)); app backups on the admin PCs; off-site copy |
| Data disk lost | Phone photo library on the admin PCs and off-site, static archive on an offline hard copy; guest disks on the system disk |
| System disk lost | vzdumps on the data disk; guests rebuilt from code |

Accepted residual risks are in the [risk register](../risk-register.md); the threat analysis is in the [threat model](../security/threat-model.md).
