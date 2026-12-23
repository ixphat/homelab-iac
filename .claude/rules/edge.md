---
paths:
  - "ansible/roles/caddy/**"
  - "ansible/roles/adguard/**"
  - "ansible/roles/tailscale/**"
  - "caddy/**"
  - "scripts/build-caddy.sh"
  - "ansible/group_vars/**"
  - "terraform/{adguard,caddy,tailscale}.tf"
  - "docs/tailscale-policy.hujson"
---

# Edge: Caddy, AdGuard Home, DNS, Tailscale

Human doc: [inventory](../../docs/inventories/asset-inventory.md), [ADR-001](../../docs/decisions/ADR-001-pihole-tailscale-dns.md), [ADR-008](../../docs/decisions/ADR-008-pinned-caddy-build.md), [incident-response](../../docs/incident-response.md), [tailscale-policy-b57](../../docs/archive/tailscale-policy-b57.md)

- AdGuard Home (CT 119) serves only the owner's devices: Tailscale DNS global nameserver .19 and split DNS `ixphat.xyz` → .19, "Override DNS servers" on (ADR-001 update, ADR-017). It is the only global nameserver on purpose: Tailscale queries them in parallel, so 1.1.1.1 would leak blocked domains. If CT 113/119 is down, owner devices lose DNS (break-glass below). Pi-hole (CT 114) was removed in B-85; no standby DNS filter.
- Household: not filtered (router DNS 1.1.1.1/1.0.0.1, ISP IPv6 RA DNS accepted, R-032). DHCP stays on the router so the household never depends on pve.
- DNS break-glass: `tailscale set --accept-dns=false` on the affected device (revert `--accept-dns=true`); if no device works, turn "Override DNS servers" off in the Tailscale admin console from a phone on mobile data.
- Caddy (CT 115): wildcard cert *.ixphat.xyz via Cloudflare DNS-01 (token in vault). Custom binary with caddy-dns/cloudflare via dpkg-divert + alternatives, built from `caddy/` (go.mod + go.sum); only `caddy_sha256` is installed (ADR-008). Update = bump go.mod, `scripts/build-caddy.sh`, new hash, CI match, update.yml; never `caddy upgrade` or apt.
- `caddy_proxies` (group_vars/all/main.yml; edit its source, `caddy_sites`) is the single source for the Caddyfile, AdGuard rewrites (CT 119, ADR-017), Gatus, Homepage and blackbox probes. `dns: false` keeps a name out of AdGuard and needs its own Cloudflare A record (DNS only), else the public wildcard sends it to .15 (browsers with secure DNS skip AdGuard).
- `auth.*` answers only `caddy_auth_sources` (.13 = tailnet clients, .16, .17, VM 120's OIDC apps; A-28): LAN devices get 403 and log in through the tailnet; the checks at the end of `roles/caddy` prove it each normal run (in the Authelia break-glass they check that the shells are closed, ADR-027 A11).
- Sites with `auth: true` refuse (403) what a page on any other name sends, except a plain link (R-060). A new site goes into one of the two lists in `scripts/test-caddy-guard.sh`, which CI runs with the pinned Caddy; one with `auth: true` also into `roles/authelia/tests/render.yml`.
- Tailscale subnet router CT 113 (userspace mode). Policy in docs/tailscale-policy.hujson, applied by hand (B-57); homelab-check flags drift.
