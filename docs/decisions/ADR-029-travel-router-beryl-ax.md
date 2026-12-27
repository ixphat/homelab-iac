# ADR-029: GL.iNet Beryl AX as a travel router, DNS-only on the tailnet

- Status: accepted (owner, 2026-12-27, round part 108); proposed in round part 76 (2026-12-20, docs and tailnet policy only, E-213); installed 2026-12-20 (E-214), R-072 and R-073 signed 2026-12-21; checks on another network are open (B-111)
- Date: 2026-12-20
- Related: ADR-001, ADR-011, ADR-014, ADR-017, B-25, B-57, B-111, B-112, R-027, R-072, R-073, CIS 1.1, 4.1, 4.2, 4.6, 4.7, 5.2, 9.2, 11.1, 11.2, 12.1; [travel router baseline](../inventories/travel-router-baseline.md)

## Context

- The owner bought a GL.iNet Beryl AX (GL-MT3000). It is for use on networks other than the home LAN. It is not a home device: the home LAN stays flat behind the ISP router (R-027, R-034), and B-25 already noted on 2026-12-12 that this router does not replace it.
- Its job is a trusted private Wi-Fi for the owner's devices on such networks. The uplink is whatever the network offers: shared Wi-Fi (repeater mode) or an Ethernet port. Other people control that uplink.
- The owner's devices already reach the lab with their own Tailscale identities (B-57 grants); the router adds nothing they need for that.
- Lab DNS is AdGuard Home on CT 119 (.19), reachable over the tailnet through CT 113 (ADR-017). The Tailscale policy is code in [tailscale-policy.hujson](../tailscale-policy.hujson), applied by hand in the console (B-57) and compared daily with the live policy by homelab-check (ADR-014 C1).

Research, read 2026-12-20 (sources at the end):

- Firmware: the latest stable for GL-MT3000 is **4.11.5**, released 2026-12-18 (GL.iNet firmware API): patches in the MediaTek Wi-Fi driver for WPA2/WPA3 connection security, and an SQL injection fix in Clients Management. 4.11.4 (2026-12-10) patched vdb-submit-1112986 again, after 4.11.3 had left it open.
- GL.iNet advisory 2026-11-24: GL-MT3000 4.11.0 and earlier affected, fixed in 4.11.4. Four issues: EMQX authorization bypass leading to RCE (vdb-submit-1112985), root access through rtty configuration and a TLS certificate check bypass (1112986), AstroWarp API root command injection (1112997), login timestamp enumeration that bypasses authentication (1113491). Earlier advisories (2024-04, 2024-08, 2024-10, 2025-04) list MT3000 among models with authentication bypasses and command injections, each fixed in a later release.
- GoodCloud incident, November 2026: an attacker abused a permission error in GoodCloud's messaging service to send commands to connected routers and KVMs and installed malware (first activity 2026-11-19 01:32 UTC). Devices never connected to GoodCloud were not exposed through that path. Older malware (`urandom_seed`, files from as early as September 2025) was also found, entry point still under investigation. Minimum security firmware for MT3000: 4.11.2. GL.iNet's recovery advice for a suspected device: reinstall without keeping settings and use new credentials. On firmware 4.10 and later, binding a router to GoodCloud turns its remote web and SSH access on by default.
- Tailscale on the router: GL.iNet still calls the feature beta and warns against running it with the OpenVPN or WireGuard client, GoodCloud Site to Site, ZeroTier or AstroWarp. Firmware 4.9.0 upgraded it to 1.92.5; no later release note names a version (upstream stable is 1.106.6). Options: Advertise LAN Subnets, Advertise WAN Subnets (renamed in 4.9), Custom Exit Node, Run Exit Node (from 4.9). The router joins through a bind link (interactive login).
- Tailscale bulletins TS-2026-001 to TS-2026-019 (fixed after 1.92.5) concern Tailscale SSH, Serve and Funnel, Services, the client web interface (TS-2026-002, port 5252, fixed 1.98.0), 4via6 routing, the Kubernetes operator and macOS MDM. Each needs a feature the router does not use, or a peer that can reach the router; in this policy no device can (#2).
- A tagged device: Tailscale disables key expiry when a device first authenticates with a tag; a tag set later in the console keeps the device's state until it re-authenticates (B-111 records which applies). Removing the machine in the console is the way to cut a lost router off (R-073).
- Admin defaults (GL.iNet docs): SSH is on by default on port 22; Remote Access Control (Allow Ping from WAN, HTTPS Remote Access, SSH Remote Access) is separate from the LAN access settings; the admin panel has Force HTTPS and an auto-logout (default 5 minutes).

## Decision

| # | Decision | Reason |
|---|---|---|
| 1 | Role: travel router only. Uplink = the place's Wi-Fi (repeater) or Ethernet; it serves one private Wi-Fi for the owner's devices. Never the home gateway, never a VLAN gateway for the lab | It moves with the owner, so it cannot segment the home LAN; a stay-home device is B-112 |
| 2 | Tailscale on, as `tag:travel-router` (tag owner `autogroup:admin`). One grant: the router may reach `192.168.1.19` on TCP/UDP 53, nothing else. No grant has the router as destination, so no device (the PCs included) reaches it over the tailnet. Advertise LAN Subnets and Advertise WAN Subnets off; the policy has no `autoApprovers`, so an advertised route would also wait for the owner. Device approval stays on | Least privilege: the router needs only DNS; owner devices keep their own identities and grants; the travel LAN and the uplink never become reachable from the tailnet |
| 3 | Exit node: off, both ways (no Custom Exit Node on the router, the router is not an exit node, no `autogroup:internet` grant). A later change needs an addendum | Trade-off below; off keeps travel internet independent of the lab and keeps the lab's upload out of it |
| 4 | Remote management off: GoodCloud never bound and its service disabled; no GL.iNet Account sign-in; Remote Access Control (ping, HTTPS, SSH from WAN) off; no port forwards, DMZ or DDNS; UPnP off; WPS off where the UI offers it. Admin UI over the private LAN only, Force HTTPS on, auto-logout kept at 5 minutes. SSH off; if it is ever needed, key-only (no password login) and off again afterwards | The November 2026 incident came through GoodCloud; the published flaws are in the admin and cloud components, so the fewest reachable components is the main control |
| 5 | Firmware: stock GL.iNet stable, at least 4.11.5, no custom OpenWrt build, no beta or snapshot. First install = the stable image flashed without keeping settings, its SHA-256 checked against the firmware API. Updates: within 14 days of a stable release, checked monthly and with each GL.iNet security advisory; version recorded in evidence | Vendor fixes come fast and often; a clean flash removes anything left from the factory image; a custom build would move patching to the owner |
| 6 | Wi-Fi: WPA3-SAE only; WPA2/WPA3 mixed only if an owner device cannot join, recorded in the baseline. Guest network off. No extra plugins (AdGuard Home on the router, LuCI, file sharing, VPN servers) | Smallest attack surface |
| 7 | DNS: the router forwards to AdGuard Home `.19` over the tailnet (the route through CT 113 is proven in B-111; if the router does not use it, the fallback below becomes the setting). Fallback, and break-glass when the lab, CT 113 or CT 119 is down or the uplink uses `192.168.1.0/24`: the GL.iNet encrypted DNS option with a public resolver, switched back after | Same filtering as the owner's devices at home; the owner's own devices still use Tailscale DNS directly |
| 8 | Config backup: the GL.iNet backup file holds the Wi-Fi key and the router's credentials, so it never enters the repo; it is kept only in the owner's Vaultwarden (main vault, as an attachment). The repo keeps only the written, non-secret [baseline](../inventories/travel-router-baseline.md) | Public-by-default repo; the baseline is the auditable record |
| 9 | Secrets: admin password and Wi-Fi key generated by the owner in Vaultwarden (main vault), copied to paper, tested at once. Never in the repo, chat or evidence. No SSID, MAC, serial, location or ISP name in the repo either | INC-001, INC-002; public-by-default |

## Alternatives

- **Home VLAN gateway** (the original B-25 plan): rejected. The device is used on other networks, so the home LAN would lose its gateway each time. B-112 tracks a fixed device for VLANs.
- **Subnet router for the travel LAN** (Advertise LAN Subnets): rejected. It would put shared networks and every client on them into the tailnet, and the lab would gain a path from an untrusted network. Owner devices already run Tailscale themselves.
- **Lab as exit node for travel traffic**: rejected for now. For: the shared network sees only tailnet traffic. Against: travel internet then depends on pve, CT 113 and the home upload; CT 113 runs in userspace mode and would need exit-node rights and an `autogroup:internet` grant; household and lab bandwidth would share one line. The owner's own devices can still pick an exit node on their own later, through an addendum.
- **OpenWrt build instead of stock firmware**: rejected. Smaller vendor attack surface, but the owner would track patches for the Wi-Fi driver and kernel alone; stock firmware gets the vendor's fixes, and the components at fault stay off (#4).
- **No Tailscale on the router**: possible, and the fallback if B-111 shows problems. Then travel clients use the encrypted public DNS of #7 all the time and lose AdGuard filtering unless they run Tailscale themselves.

## Consequences

- The router has one tailnet permission (DNS to .19). If it is taken over, the attacker gets DNS queries to AdGuard and nothing else in the lab (R-073).
- The travel Wi-Fi is the owner's own network, but the uplink is not: whoever runs that network sees the router's encrypted tailnet traffic and its other traffic, and can tamper with plain-text traffic upstream of it (R-072).
- When the lab, CT 113 or CT 119 is down, travel clients that use the router's DNS lose DNS until the break-glass in #7.
- homelab-check reports Tailscale policy drift from the moment the console policy is saved until host.yml copies the new parsed policy to pve (ADR-014 C1); both happen in the same owner session.
- Updates are manual: the owner checks for firmware monthly and on each advisory (#5).

## Rollback

1. Router: turn Tailscale off in its UI, then reset it to factory settings (with the option to clear cloud account data), or stop using it.
2. Tailscale console: remove the router's machine.
3. Repo: remove the `tag:travel-router` tag owner, grant and tests; the owner saves the policy in the console and runs host.yml (C1 copy).
4. Vaultwarden: archive the admin password and Wi-Fi key items; delete the config backup file.

## Addendum 2026-12-20 (B-111 install): no config backup file

Decided by the owner 2026-12-20 during the install (E-214). The decision table above stays as written; this row amends it.

| # | Decision | Reason |
|---|---|---|
| A1 | Amends #8 and Rollback step 4: no config backup file is kept anywhere. The [baseline](../inventories/travel-router-baseline.md) checklist is the record; recovery = flash the stable image with Keep Settings off, redo the checklist, bind Tailscale again and tag the new machine. LuCI stays uninstalled | Firmware 4.11.5's own UI offers no backup page (owner-observed); a backup file would hold the Wi-Fi key and the router's credentials; GL.iNet's recovery advice after a suspected compromise is to reinstall without keeping settings; the checklist takes minutes |

Rollback step 4 now: archive the admin password and Wi-Fi key items; there is no backup file.

## Sources

Read 2026-12-20 from the ExpertBook with curl; nothing downloaded into the repo.

- GL.iNet firmware API (used by the download center <https://dl.gl-inet.com/router/mt3000/stable>): `https://firmware-api.gl-inet.com/cloud-api/model/info?model=mt3000`, release notes and SHA-256 per release.
- GL.iNet, [Security Advisories (Vulnerabilities and CVEs) Nov 24 2026](https://www.gl-inet.com/blogs/security-updates/security-advisories-vulnerabilities-and-cves-nov-24-2026), and the [security updates feed](https://www.gl-inet.com/blogs/security-updates) (2024-04-29, 2024-08-01, 2024-10-14, 2025-04-24 advisories).
- GL.iNet, [Security Notice: GoodCloud Remote Management Incident](https://www.gl-inet.com/blogs/blog/glinet-security-notice-2026-11-20) (updated 2026-11-26) and [GoodCloud Security Incident: Timeline and Update](https://www.gl-inet.com/blogs/blog/goodcloud-security-incident-timeline-and-update-2026-12-04).
- GL.iNet docs: [Tailscale](https://docs.gl-inet.com/router/en/4/interface_guide/tailscale/), [GoodCloud](https://docs.gl-inet.com/router/en/4/interface_guide/cloud/), [Security](https://docs.gl-inet.com/router/en/4/interface_guide/security/).
- Tailscale: [security bulletins](https://tailscale.com/security-bulletins), [tags](https://tailscale.com/kb/1068/tags) (key expiry), stable version from `https://pkgs.tailscale.com/stable/?mode=json`.
