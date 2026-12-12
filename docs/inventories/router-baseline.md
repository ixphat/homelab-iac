# Router baseline

Target configuration of the home router and its current state. The router is ISP-managed and has no API, so this page (plus the evidence log) stands in for config as code. Covers CIS 4.2, 4.7, 12.1; risks [R-026](../risk-register.md#r-026), [R-032](../risk-register.md#r-032), [R-033](../risk-register.md#r-033), [R-034](../risk-register.md#r-034).

- **Device**: ISP-managed Wi-Fi 6 GPON ONU (TR-069/ACS: the ISP pushes firmware). Installed by the ISP 2026-11-17; replaced the previous ISP ONT ([R-025](../risk-register.md#r-025), closed). Model and firmware version are read at each quarterly re-check and kept off this page
- **WAN**: CGNAT (address in 100.64.0.0/10), no public IPv4; IPv6 prefix delegated by the ISP
- **Never record here or in git**: admin password, serial number, LOID/GPON password, Wi-Fi passphrase, public IPv6 prefix

## Target vs current

Current = last checked 2026-11-17 (E-042 before, E-043 after changes, E-044/E-045 verification, E-051/E-053 IPv6 and DHCP DNS); admin password 2026-12-12 (E-192).

| Setting | Target | Current | Status |
|---|---|---|---|
| LAN address | 192.168.1.1/24 | 192.168.1.1/24 | OK |
| DHCP pool | .50–.99 (never the static range .11–.49) | .50–.99 | OK |
| DHCP lease | 1 day | 86400 s | OK |
| DHCP DNS | Manual: 1.1.1.1, 1.0.0.1 (AdGuard Home serves only the owner's devices via Tailscale DNS, [ADR-001](../decisions/ADR-001-pihole-tailscale-dns.md), [ADR-017](../decisions/ADR-017-adguard-home-not-pihole.md)) | Manual: 1.1.1.1, 1.0.0.1 (E-053, DHCPOFFER checked) | OK |
| DHCP reservations | None (servers are static outside the pool) | None | OK |
| Clients in the static range | None | Two randomized-MAC Wi-Fi clients at .35 and .41 | Open (R-033, B-15) |
| DHCPv6 | Off | Off | OK |
| RA "Get other via DHCP" (O flag) | Off | Off (E-047) | OK |
| IPv6 router advertisements / RDNSS | Left as the ISP set them (RA can't be turned off, E-051); household uses the ISP's IPv6 DNS | RA sent (600/200 s), DNS Origin = Network Connection, Prefix Origin = WANDelegated | Accepted (R-032, ADR-001) |
| IPv6 inbound filtering | Unsolicited inbound IPv6 dropped | Firewall on, IPv6 behaviour untested: no IPv6-capable outside network (E-059); since B-16 no LAN server relies on it (E-060) | Open (R-032) |
| UPnP | Off | Off (3 mappings existed before, E-042) | OK |
| Router firewall | On, DoS protection on | On (level Low), DoS on | OK |
| Port forwards / DMZ / DDNS | None / off / off | None / off / off | OK |
| Remote (WAN) management by the user | Off | Not exposed to this admin account; the ISP manages the CPE over TR-069 | Accepted (R-034) |
| TR-069 / ACS | ISP-controlled (accepted) | Present | Accepted (R-034) |
| Admin password | Unique, in Vaultwarden, tested by logging in again | Unique, in Vaultwarden, re-login tested 2026-12-12 (E-192); given to the ISP technician only on a visit, rotated after | OK |
| Wi-Fi security | WPA2-AES at least; WPA3 if offered | WPA2-AES (2.4 and 5 GHz) | OK |
| WPS | Off | Not shown in this firmware's UI | Accepted (R-034) |
| Firmware | Latest from the ISP | ISP-pushed, read 2026-11-17 (E-042) | Record each quarter (R-034) |
| IGMP proxy, ALGs | Left as the ISP set them (IPTV, VoIP) | IGMP proxy on; ALGs on except FTP | Accepted |

## Quarterly re-check

With the risk register review (next 2027-02-15). Read-only; log the result as a new evidence-log entry.

1. Log in to the admin UI from the LAN. Note the firmware version; if it changed, re-check every row above (an ISP push can reset settings)
2. DHCP: pool .50–.99, lease 1 day, DNS 1.1.1.1 + 1.0.0.1, no reservations
3. DHCP client list: every lease is a known device ([inventory.md](asset-inventory.md) 1.2); nothing inside .11–.49 except the servers
4. UPnP off and its mapping list empty; port forwards empty; DMZ and DDNS off
5. Firewall on, DoS protection on
6. IPv6: DHCPv6 off; RA/RDNSS state; on the ExpertBook `ipconfig /all` shows 1.1.1.1 and 1.0.0.1 as the LAN adapter's DNS servers and no ISP IPv6 DNS
7. Remote management off; WPS still absent or off; Wi-Fi WPA2-AES or better
8. From pve or CT 116: ping sweep of .13–.20 and .42 still answers (no IP conflict)
9. Update this page's Current column and the risk register if anything changed
