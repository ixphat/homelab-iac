# ADR-001: Pi-hole serves only the owner's devices, via Tailscale DNS

- Status: accepted, applied 2026-11-17 (B-14, E-053)
- Date: 2026-11-17
- Related: R-032, R-006, R-007, B-14, B-16, E-045–E-047, E-051, E-052, CIS 9.2

## Context

- The router's RA (RDNSS) gives every LAN client the ISP's IPv6 DNS ahead of Pi-hole (E-045, E-047). The router cannot turn RA off. Its DNS Origin options are Network Connection, Static (two IPv6 addresses, both required) or Home gateway agent (a proxy to the ISP). This admin account cannot edit the WAN (E-051).
- The delegated IPv6 prefix changes when the router reboots (E-051), so Pi-hole has no stable IPv6 address to advertise.
- Only the owner uses the apps; the household only uses DNS (CLAUDE.md). The owner's devices are all on the tailnet.
- Tailnet DNS queries to 192.168.1.14 reach Pi-hole through the CT 113 subnet router with source .13, and Pi-hole answers them, local records and blocklists included (E-052).

## Decision

- **Tailscale DNS** (admin console, by hand): global nameserver 192.168.1.14, "Override DNS servers" ON. Pi-hole is the only global nameserver on purpose, with no 1.1.1.1 fallback: Tailscale may query resolvers in parallel, so blocked domains would leak. Accepted single point of failure, covered by the break-glass. Every tailnet device then uses Pi-hole on any network, IPv4 and IPv6 alike, because the queries go to Tailscale's resolver (100.100.100.100), not to the RA's DNS. The split DNS `ixphat.xyz → .14` stays (harmless, and it covers clients that ignore the override).
- **Router DHCP DNS**: 1.1.1.1 and 1.0.0.1. Household devices no longer depend on pve, CT 114 or CT 113.
- **Household IPv6 RA DNS (ISP resolvers)**: accepted. The household was never meant to be filtered, so this is not a control bypass.
- **IPv6 exposure** stays a separate fix: B-16 (VM 120) moves to top priority.

## Alternatives rejected

- **ULA-only LAN** (router Prefix Origin = Static with our ULA, IPv6 DNS = Pi-hole's ULA): it worked around the RA, but it changed the whole household's IPv6 and added a ULA address to Pi-hole, a router config to maintain and a new failure mode. It was planned on 2026-11-17 and dropped before any change.
- **Pi-hole's global IPv6 as Static DNS**: the prefix changes on every router reboot.
- **Blank or dummy IPv6 DNS such as `::1`**: the router requires both fields, and clients behave differently per OS.
- **Home gateway agent**: still the ISP's DNS.
- **WAN IPv4-only**: not available to this account; a remote WAN edit risks dropping PPPoE and with it all Tailscale access.

## Consequences

- When CT 113 or CT 114 is down, tailnet devices lose DNS. Break-glass: `tailscale set --accept-dns=false` on the affected device (tailnet stays up; reach hosts by 100.x or LAN IP), revert with `--accept-dns=true`; if no device works, turn "Override DNS servers" off in the Tailscale admin console from a phone on mobile data. Never turn Tailscale itself off: that cuts the way in to fix it. DnsDown and GuestDown alerts already cover both CTs.
- At home a PC still reaches Pi-hole through CT 113 (R-007), and Pi-hole sees every tailnet device as .13 (R-006). So the query log shows "the owner's devices", not which one.
- The household loses ad blocking and the local `*.ixphat.xyz` names. The local names were only for the owner's apps.
- Browser secure DNS (DoH) on the owner's devices still bypasses Pi-hole (CIS 9.2 stays 🟡).
- Rollback: Tailscale override off; router DHCP DNS back to 192.168.1.14 and 1.1.1.1.
