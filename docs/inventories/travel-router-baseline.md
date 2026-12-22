# Travel router baseline

Target configuration of the owner's travel router, a GL.iNet Beryl AX (GL-MT3000), and the hardening checklist to reach it. It has no API used here, so this page (plus the evidence log) stands in for config as code, like the [router baseline](router-baseline.md) of the home router. Decision: [ADR-029](../decisions/ADR-029-travel-router-beryl-ax.md); risks [R-072](../risk-register.md#r-072), [R-073](../risk-register.md#r-073); install and checks: B-111.

- **Role**: travel router only; for networks other than the home LAN, never the home gateway
- **Admin UI**: `http://192.168.8.1` (GL.iNet default) from a device on its own Wi-Fi or LAN port; never from the uplink side
- **Never record here or in git**: admin password, Wi-Fi name or key, MAC addresses, serial number, device ID, the config backup file, the places it is used, the uplink's provider

## Checklist

Do the steps in order, once, from the ExpertBook on the router's LAN port (step 9 changes the Wi-Fi), with the router's WAN on a network you trust for the first install. The **CIS** column names the IG1 safeguard the step supports.

| # | Step | Target | CIS |
|---|---|---|---|
| 1 | Firmware: download the stable `.img` for GL-MT3000 from <https://dl.gl-inet.com/router/mt3000/stable>, compare its SHA-256 with the one on that page, then in **SYSTEM → Upgrade → Local Upgrade** upload it with **Keep Settings off** | Stock stable, at least 4.11.5; no beta, snapshot or custom OpenWrt | 2.2, 12.1 |
| 2 | First login: set the admin password generated in Vaultwarden (main vault), copy it to paper, log out and in again with the stored copy | Unique password, tested | 4.7, 5.2 |
| 3 | **SYSTEM → Time Zone**: Asia/Bangkok | Same time zone as the lab | 8.4 |
| 4 | **CLOUD SERVICES → GoodCloud** (and **GL.iNet Account**): never bind; GoodCloud switched off | Not bound, service off | 4.6, 4.8 |
| 5 | **SECURITY** menu, Remote Access Control (exact submenu not recorded for 4.11.5): Allow Ping from WAN, HTTPS Remote Access, SSH Remote Access all off; no allowed IPs | All off | 4.2, 4.8 |
| 6 | **SECURITY → Admin Access** (exact page for these settings not recorded for 4.11.5): admin panel Force HTTPS on, auto-logout 5 minutes; **SSH off** (if ever needed: key-only, password login off, off again afterwards) | HTTPS only, SSH off | 4.2, 4.3, 4.8 |
| 7 | **SECURITY → Port Forwarding** (DMZ on the same page), **SECURITY → Admin Access → Open Ports on Router**, **APPLICATIONS → Dynamic DNS**: no port forwards, DMZ off, no open ports, DDNS off | None | 4.2, 4.4 |
| 8 | **APPLICATIONS → UPnP** off; **APPLICATIONS** in general: no plugins installed (no AdGuard Home, file sharing, ZeroTier, VPN servers); LuCI not installed | Off, none | 4.8 |
| 9 | **WIRELESS**: one private network per band, security **WPA3-SAE** (WPA2/WPA3 only if an owner device cannot join; record which here), key generated in Vaultwarden and tested by joining; **WPS** off where shown; **Guest Wi-Fi off** | WPA3, unique key, no guest network | 4.2, 5.2 |
| 10 | **APPLICATIONS → Tailscale**: enable Tailscale, open the **Device Bind Link** it shows and sign in with the owner's identity (no auth key); in the console's Machines page approve the device, then **Edit ACL tags** → `tag:travel-router`; note whether the console shows key expiry on or off for it | Node approved and tagged; key expiry state recorded | 1.1, 4.2 |
| 11 | Same page: **Advertise LAN Subnets off**, **Advertise WAN Subnets off**, **Custom Exit Node off**, **Run Exit Node off** | All off | 4.2 |
| 12 | First, on an uplink other than the home LAN (there the router's uplink is the home LAN, so it reaches .19 without the tailnet), from the ExpertBook on the router's LAN port with "Use Tailscale subnets" unticked: `nslookup example.com 192.168.1.19` must answer. Only then **NETWORK → DNS**: Manual DNS, Static DNS, `192.168.1.19` as the only server, "Apply Manual DNS to Router Itself" off (the router reaches Tailscale's login servers through the uplink's DNS); **DNS → Options**: rebinding protection on. No answer: set the encrypted public resolver instead (ADR-029 #7) and record it in the table below. Tick "Use Tailscale subnets" again | Router DNS = AdGuard Home over the tailnet, or the recorded fallback | 9.2 |
| 13 | No config backup file ([ADR-029](../decisions/ADR-029-travel-router-beryl-ax.md) addendum A1): this page is the record. To rebuild, redo steps 1–14 from a clean flash, bind Tailscale again and tag the new machine; remove the old machine in the console | Rebuild from this page; no backup file exists | 11.1 |
| 14 | **SYSTEM → Overview** (or **Upgrade**): read the firmware version; in **Security** check the GL.iNet *Security Scan* score and list | Version noted for evidence; scan items reviewed | 1.1, 12.1 |

## Target vs current

Current = installed and read back at home 2026-12-20 (E-214, E-215); the tailnet DNS path is tested on the next outside uplink (B-111; a phone-hotspot uplink at home did not connect).

| Setting | Target | Current | Status |
|---|---|---|---|
| Firmware | Stock stable ≥ 4.11.5, clean flash, updated within 14 days of each stable release | 4.11.5 release, up to date; automatic update check on; clean flash and SHA-256 match not recorded (skipped, owner decision; a hash now would not prove the flashed image); GL.iNet Security Scan 100, no risk (2026-12-20) | OK (flash method not recorded) |
| Admin password | Unique, in Vaultwarden, tested | In Vaultwarden; re-login with the stored copy passed (owner, 2026-12-20); uniqueness not separately recorded | OK (uniqueness not recorded) |
| GoodCloud / GL.iNet Account | Never bound, off | Not bound, off | OK |
| Remote Access Control (WAN ping, HTTPS, SSH) | Off | Off | OK |
| Admin panel | LAN only, Force HTTPS, auto-logout 5 min | Force HTTPS on, auto-logout 5 min; no WAN access (Remote Access Control off) | OK |
| SSH | Off | Off | OK |
| Port forwards, DMZ, DDNS, open ports | None, off | None, off | OK |
| UPnP | Off | Off | OK |
| Plugins | None | None (firmware built-in packages only) | OK |
| Wi-Fi | WPA3-SAE, unique key, WPS off, guest off | WPA3-SAE (was WPA2-PSK until 2026-12-20); 2.4 GHz radio off since 2026-12-20 (owner), 5 GHz only; WPS not shown; guest off; network name left at the factory default; key in Vaultwarden; a device rejoined with the stored key (owner, 2026-12-20) | OK (uniqueness not recorded) |
| Tailscale | `tag:travel-router`, approved, no subnets or exit node | Tagged (added in the console after the bind-link login), approved, no routes, exit node not allowed; key expiry on (6 months, kept); router's Tailscale 1.92.5 | OK |
| DNS | `192.168.1.19` over the tailnet, rebinding protection on (fallback: encrypted public resolver, ADR-029 #7) | Manual static `192.168.1.19` only, "Router Itself" off, rebinding protection on (was off until 2026-12-20); path over the tailnet not yet tested | Open (B-111, next outside uplink) |
| Config backup | None; rebuild from this page (ADR-029 A1) | None | OK |

## Verification (B-111)

Run once after the checklist, then the short form monthly. Owner steps; results go into one evidence entry (versions and pass/fail only, no names, addresses or keys).

1. Firmware version in the UI equals the latest stable in the firmware list.
2. From a device on the router's Wi-Fi that uses the router's DNS: a public name resolves and a name blocked in AdGuard is blocked; AdGuard's query log shows the query from CT 113's address. (Lab names answer with private addresses, which the router's rebinding protection drops on purpose.)
3. Tailscale console: the router shows `tag:travel-router`, no subnet routes and no exit node; key expiry state as recorded in step 10; the policy's `tests` passed on save.
4. From the ExpertBook on the router's Wi-Fi with "Use Tailscale subnets" unticked (Tailscale itself stays on), so its traffic to the lab can only go through the router's node: `nslookup example.com 192.168.1.19` answers (the path works), then `192.168.1.15:443` and `192.168.1.20:22` time out (the grant holds). Tick "Use Tailscale subnets" again.
5. From the ExpertBook over Tailscale (router's Wi-Fi not joined): the router's tailnet IP answers neither ping nor `443`.
6. From the uplink side (a phone on the same uplink network, or the router's WAN IP from the ExpertBook on the uplink): no answer on 80, 443, 22 or ping.
7. GoodCloud page shows not bound; Remote Access Control all off; SSH off.

## Monthly and advisory check

With the first-of-month routine, and on any new GL.iNet security advisory: read the latest stable version for GL-MT3000 and the [security updates](https://www.gl-inet.com/blogs/security-updates); install a newer stable within 14 days; re-read steps 4–9 and 11 of the checklist afterwards (an upgrade can change defaults). Log the version in a new evidence entry.
