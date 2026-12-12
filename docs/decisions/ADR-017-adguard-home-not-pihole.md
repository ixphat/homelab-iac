# ADR-017: AdGuard Home replaces Pi-hole as the owner's DNS filter

- Status: accepted (owner, 2026-12-05). Phase 1 (build alongside, test) in round part 43; phase 2 (switch, then remove Pi-hole) is B-83–B-85
- Date: 2026-12-05
- Related: [ADR-001](ADR-001-pihole-tailscale-dns.md), CT 114 (`roles/pihole`), CT 119 (`roles/adguard`), R-005, R-055, B-33, CIS 4.1, 9.2

## Context

- Pi-hole (CT 114) answers DNS for the owner's devices only (Tailscale global nameserver, ADR-001); the household uses the router's DNS (R-032). One blocklist (StevenBlack hosts, read from gravity.db on 2026-12-05), no allow/deny entries, local records = every `caddy_proxies` name → Caddy, upstream 1.1.1.1/1.0.0.1 in plain DNS, DHCP off.
- Its pain points this year: the installer is a script pinned by hash that still pulls the latest FTL and repos (R-005, accepted), updates are `pihole -up` (unpinned), and the web password and TOTP seed reach `pihole-FTL`'s command line (R-055, accepted). Settings go in one key at a time through `pihole-FTL --config`.
- Everything else here is configuration as code, reviewed as a diff and applied with `--check --diff` first.

## Options

| | AdGuard Home | Stay on Pi-hole | Technitium | Blocky |
|---|---|---|---|---|
| Install | One static Go binary; each release publishes `checksums.txt` (and a GPG `.sig` in the archive): pinned version + sha256 like restic | Installer script + `pihole -up`, latest FTL at run time (R-005) | Needs the .NET runtime | One static Go binary |
| Config | One YAML file incl. users with a bcrypt hash; `--check-config` validates it | Many keys via `pihole-FTL --config`; adlists in gravity.db | Own JSON/binary store, set from its UI or API | One YAML file, stateless |
| Secrets | bcrypt hash in the file, never on a command line | Password and TOTP seed on argv (R-055) | Set via UI/API | None (no UI) |
| Encrypted upstream | DoT/DoH/DoQ built in | Needs a separate stub (cloudflared/unbound) | Built in | Built in |
| Web UI, query log | Yes | Yes, with TOTP | Yes | No UI; query log needs an extra database |
| Size | Tens of MB | Tens of MB | Hundreds of MB | Tens of MB |

## Decision

**AdGuard Home** on its own unprivileged CT 119 (192.168.1.19), built next to Pi-hole and tested before any client moves. It removes the installer and argv problems at the root, keeps a web UI with a query log, and its whole config is one template in git. Blocky was the runner-up (cleanest as code) but has no UI or query log; Technitium is an authoritative DNS server, more than an ad-blocking resolver needs.

- Install: pinned release tarball, sha256 from upstream `checksums.txt`, unpacked by root; runs as user `adguardhome` with only `CAP_NET_BIND_SERVICE`, `--no-check-update` (never updates itself).
- Config: `roles/adguard/templates/AdGuardHome.yaml.j2`, same blocklist as Pi-hole (StevenBlack), no allow/deny rules (Pi-hole has none), local records from `caddy_proxies`, upstream Cloudflare over DoT (`tls://1.1.1.1`, `tls://1.0.0.1`): same provider as today, so any answer difference is AdGuard's, not the provider's. `blocking_mode: null_ip` (0.0.0.0, as Pi-hole). The CT's own `/etc/hosts` is not served.
- Source of truth: AdGuard rewrites its YAML at runtime (adds defaults, saves UI changes), so a byte compare would flap. Ansible renders `/etc/adguardhome/desired.yaml` (validated with `--check-config`); the unit copies it over the live file at every start, so a UI change to any key lasts only until the next restart. Each run compares only the keys desired.yaml sets with the live file and restarts when the template changed or one of them drifted; keys AdGuard adds itself never count as drift, so a second run reports nothing.
- Data minimisation (owner, 2026-12-05): query log 24 hours (every name the owner looks up is personal data), statistics 30 days (aggregate counts only). Pi-hole keeps 30 days of queries (B-33).
- Exposure: UI at `adguard.ixphat.xyz` through Caddy (existing wildcard cert) with Authelia in front (`auth: true`, MFA: AdGuard has no TOTP) and AdGuard's own login; port 3000 only from Caddy. DNS 53 only from the LAN (tailnet clients arrive from CT 113), as Pi-hole.
- Licence: AdGuard Home is GPL-3.0; the repo (MIT) only downloads the upstream binary on the host and commits its own template, no AdGuard code.

## Consequences

- Phase 1: nothing points at CT 119; Pi-hole stays the only filter. Gatus, blackbox (`DnsDown`) and Alloy watch both.
- No Prometheus exporter: AdGuard has no native `/metrics`, the community exporters are third-party and need the admin password. Blackbox and Gatus cover "does it answer correctly".
- No TOTP in AdGuard itself: Authelia's MFA in front covers it; a break-glass with `authelia_forward_auth: false` leaves only AdGuard's password, from LAN/tailnet.
- Password rotation: new password in Vaultwarden, hash it with `htpasswd -nBC 12 phat` (Fedora `httpd-tools`; prompts, no `-b`, so the password never reaches a command line, INC-001, R-055), store only the part after `phat:` in vault (`vault_adguard_password_hash`), `--limit adguard` run.
- Updates: bump version + sha256 in `roles/adguard/defaults`, `update.yml`; Ansible refuses any other tarball. The old `/opt/adguardhome/<version>` folder stays as a manual rollback; delete it by hand once the new version is healthy.
- Phase 2 (B-83–B-85) closes R-005 and the Pi-hole part of R-055 once CT 114 is removed.

## Rollback

- Phase 1: nothing depends on CT 119: revert the commits, unset `protection`, and the owner destroys the one tofu resource.
- Phase 2: set the Tailscale global nameserver back to .14 (and CT 116's resolv.conf); Pi-hole stays running for the fallback window (B-84) before it is removed (B-85).

## Phase 2 note (2026-12-05, part 44)

- B-83: phone and iPad get `192.168.1.19:53` in the tailnet policy (the .14 grant stays until B-85); the Tailscale global nameserver becomes .19 alone and the `ixphat.xyz` split DNS moves to .19 ([ADR-001 update](ADR-001-pihole-tailscale-dns.md#update-2026-12-05-adguard-home-is-the-global-nameserver-adr-017-b-83)); CT 116 resolves through .19, then .14, then 1.1.1.1. pve and the other guests keep 1.1.1.1 (they need neither filtering nor local names, and must resolve while CT 119 is down).
- Why not .19 then .14 at Tailscale: it queries global nameservers in parallel, so .14 would be no true fallback and Pi-hole would keep answering tailnet clients (quote in the ADR-001 update). Accepted trade-off: no automatic failover; `DnsDown` and Gatus alert, rollback is one admin console change back to .14.
- Rollback (replaces the phase 2 line under Rollback): global nameserver and `ixphat.xyz` split DNS back to .14 in the admin console; CT 116 needs nothing, .14 is its second resolver.
- B-84 starts at the switch (time in E-176) and lasts 7 days. Exit to B-85: no `DnsDown` or Gatus failure caused by AdGuard, no Pi-hole query from client .13 (the tailnet) after the switch apart from the agent's test digs recorded in E-176 (its blackbox and Gatus probes from .16 and .17 and CT 116's fallback lookups continue by design), and no missing or wrongly blocked name seen by the owner.

## Phase 2 done (2026-12-12, part 59)

- B-84 exit met (E-196): the AdGuard DNS probe never failed in the 7 days and `DnsDown` never fired; Pi-hole's query database since the switch held only its own lookups, the probes from .16 and .17, and the 13 known .13 queries from E-176.
- B-85: Pi-hole removed as code (`3fc8f53`), CT 114 destroyed by OpenTofu (`65de0f9`), its vzdump archives and secrets disposed of (CIS 3.5). R-005 closed; R-055 keeps only the PVE webhook.
- Rollback from here is a rebuild, not a switch: revert `3fc8f53` (the code as of `ec00942`), `tofu apply`, run `services.yml`, paste the tailnet policy with the .14 grant again, then switch DNS as in the Rollback line above. DNS break-glass stays in [incident-response.md](../incident-response.md).

## Revisit when

- AdGuard Home stops shipping releases with checksums, or the 0.107 line stops getting security fixes;
- A need for per-client policies or a second user appears (both would favour keeping AdGuard; a need for an authoritative zone would favour Technitium).
