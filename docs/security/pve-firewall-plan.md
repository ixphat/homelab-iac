# B-10: pve management-plane firewall (design, not built)

Goal: only the owner's devices reach the Proxmox GUI/API (8006) and SSH (22); a compromised LAN device (R-027) can't even reach the login page. Status: design B built and enabled 2026-11-15 (E-020 Tailscale on pve, E-021 policy, E-022 firewall). The Caddy `proxmox` site and the `pve.ixphat.xyz` record are removed; the GUI is `https://pve.<tailnet>.ts.net`.

Update 2026-11-28 (B-66, A-41, E-155): "design, not built" in the title is out of date: design B is built and enabled (E-020–E-022), managed by `host.yml` ("Firewall config (staged)").

## What must keep working

| Who | Needs on pve | Why |
|---|---|---|
| CT 116 monitoring (.16) | 8006, 9100 | pve-exporter (API, token), node_exporter (already limited to .16 by systemd) |
| CT 116 blackbox | `https://proxmox.ixphat.xyz` via Caddy, if that site is kept | SiteDown alert |
| CT 115 Caddy (.15) | 8006, only if the `proxmox` site is kept | reverse proxy |
| Owner's PCs | 8006, 22 | GUI, Ansible, SSH |
| pve itself | outbound (apt, healthchecks, Discord, vzdump to local disks) | unaffected: rules are inbound only |
| Guests | nothing on pve | guest NICs have no `firewall` flag in `terraform/`, so guest traffic is not filtered |

## Gap in the first plan

Allowing Caddy (.15) to reach 8006 lets **every** LAN device reach the Proxmox login through `proxmox.ixphat.xyz`, including a compromised IoT device. So the `proxmox` site must either be limited in Caddy (`remote_ip` matcher, `abort` otherwise; also allow .16 or the blackbox probe fails) or removed, with pve no longer allowing .15.

## Design A: source IPs on the LAN

DHCP reservations ExpertBook .101, Fedora .102; pve firewall `management` IPSet = .101, .102, .13 (tailnet via CT 113), .15, .16; Caddy `proxmox` limited to the same IPs.

- Needs the router (blocked, E-011) and reservations outside the pool, which the ISP firmware may refuse
- Works off-site only through .13, which is **every** tailnet device (R-006) and anything CT 113 forwards
- IP allowlists are weak against the threat it targets: on a flat LAN a compromised device can ARP-spoof or take over an allowed IP while that PC is off the LAN
- Tailscale down: no effect on the LAN; off-site, no access (same as today)

## Design B: Tailscale on pve (recommended)

- Install Tailscale on pve (kernel mode, it's a host, not an LXC); `--accept-routes=false` (default on Linux) so pve never routes its own LAN via CT 113; no Tailscale SSH
- pve firewall, host level: IN ACCEPT 22, 8006 on interface `tailscale0`; IN ACCEPT 8006, 9100 from .16; everything else IN DROP. **Check before enabling**: Proxmox allows 8006/22 from the `management` IPSet and the `local_network` alias, which on a single node is the whole 192.168.1.0/24. Override `local_network` to pve's own IP in `cluster.fw`, then confirm with `pve-firewall localnet` and `pve-firewall compile` that no LAN-wide accept for 8006/22 is left
- Remove the `proxmox` Caddy site (pve no longer allows .15). Daily use: `tailscale serve` on pve gives `https://pve.<tailnet>.ts.net` with a valid cert, tailnet only (to verify: whether `serve` traffic passes the host firewall on `tailscale0`, i.e. needs IN ACCEPT 443 there)
- Tailscale ACLs: only the owner's PCs may reach pve (`tcp:22,443,8006`); phones and iPad can't. Optional: Tailnet Lock, so a new node needs a signature from a trusted device
- Ansible: `ansible_host` for pve becomes its tailnet name; templates that use `hostvars['pve']['ansible_host']` as the LAN IP (Caddy backend if kept, Prometheus targets, node_exporter) move to a new `pve_lan_ip` var first
- Works the same on the LAN and off-site; doesn't need the router
- Tailscale down:
  - tailscaled on pve stops: no remote admin; monitoring and backups unaffected (LAN, .16); fix at the console
  - Tailscale coordination outage: existing peers keep working on their cached map; a new or re-logged device can't join
  - Tailscale account lost: console, then `pve-firewall stop`

**Recommendation: B.** It doesn't wait on the router, it protects against a LAN attacker with keys (WireGuard) rather than IPs, it removes Caddy and CT 113 from the paths to pve, and the owner already relies on the tailnet for remote access. A is weaker against exactly the R-027 threat and only covers the LAN.

## Effect on risks (B)

| Risk | Effect |
|---|---|
| R-001 self-signed fallback | Daily path gets a valid cert via `tailscale serve`; `pve.ixphat.xyz` direct (LAN :8006) stops working, the fallback becomes `https://<pve tailnet IP>:8006` (self-signed, tailnet only); likelihood drops |
| R-002 Caddy → pve skips TLS | Closed if the `proxmox` site is removed |
| R-007 PC routes LAN via CT 113 | pve no longer depends on it: PCs reach pve directly over the tailnet |
| R-027 IoT on the flat LAN | pve 22/8006 unreachable from the LAN except .16; the router-admin part stays (R-026) |
| New | Tailscale on the hypervisor: trust in the Tailscale control plane (Tailnet Lock), one more agent on pve; add to the register when built |

## Rollout and lockout safety

1. Install Tailscale on pve, join, check `https://pve.<tailnet>.ts.net` and SSH over the tailnet work from the ExpertBook (no firewall yet)
2. `host.yml --check --diff`, then on pve `pve-firewall compile` (shows the ruleset without applying it): rules written to `/etc/pve/firewall/cluster.fw` and `/etc/pve/nodes/pve/host.fw`, datacenter firewall still `enable: 0`
3. Enable with auto-revert, at home, console within reach:
   ```bash
   systemd-run --on-active=10min --unit fw-revert pvesh set /cluster/firewall/options --enable 0
   pvesh set /cluster/firewall/options --enable 1
   ```
   Confirm (only after the tests below pass) with `systemctl stop fw-revert.timer`
4. Console recovery at any time (keyboard on pve, log in as root):
   ```bash
   pve-firewall stop                               # flushes rules now, until the service starts again
   pvesh set /cluster/firewall/options --enable 0  # off for good, survives reboot
   ```
5. Tests, recorded as evidence:
   - ExpertBook over the tailnet: GUI and SSH work
   - ExpertBook at home with Tailscale off: `curl -m5 https://192.168.1.42:8006` times out
   - Phone on Wi-Fi (not on the tailnet), or iPhone on the tailnet blocked by ACL: times out
   - Prometheus `pve` and `node` targets up; no TargetDown/SiteDown
   - Next morning: `homelab-check` and healthchecks.io pings normal

Then update 4.4, 4.5, 12.x, R-001, R-002, R-007, R-027 with evidence.
