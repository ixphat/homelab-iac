# CIS Controls v8.1, IG1 self-assessment

Assessor and owner: Phat. Date: 2026-11-15. Next review: 2027-02-15, together with the [risk register](risk-register.md).

## Scope

- **In scope**: Proxmox host `pve`; every guest (CT 113 Tailscale, CT 114 Pi-hole, CT 115 Caddy, CT 116 monitoring, CT 117 Gatus, CT 118 Authelia, VM 120 Docker apps); the two admin PCs, ExpertBook (Windows 11 + Fedora WSL) and Fedora PC ([inventory.md](inventory.md), ADR-002, E-058); the home router (192.168.1.1); the tailnet
- **Out of scope**: phones and other household devices (no app accounts or admin access; they use the router's DNS, not Pi-hole, which serves only the owner's tailnet devices, [ADR-001](decisions/ADR-001-pihole-tailscale-dns.md)), and third-party SaaS internals (listed under 15.1)
- **Source**: the 56 IG1 safeguards of [CIS Controls v8.1](https://www.cisecurity.org/controls/implementation-groups/ig1). The titles below are shortened; see CIS for the full wording
- **Source check**: IDs and titles were first taken from a third-party list (myctrl.tools, 56 items). verified against the official CIS v8.1.2 spreadsheet on 2026-11-15: 56/56 match; see [Source verification](#source-verification)

## Rating rules

- **Implemented**: in place across the whole scope, **with evidence** (a repo path, a commit, a CI run, or a dated test-log entry)
- **Partial**: evidence for part of the scope, or the control exists but is not complete
- **Not implemented**: no control, **or no evidence**. A setting I believe is on (e.g. on a PC or the router) counts as not implemented until its evidence is recorded
- **Not applicable**: does not apply, with the reason given

Evidence shorthand: `E-xxx` = [evidence log](evidence-log.md); `CI` = the security workflow's [first green run](https://github.com/ixphat/homelab-iac/actions/runs/43622776278) (6125bcc); `BP` = [backup-policy.md](backup-policy.md) and its restore test log; `R-xxx` = [risk register](risk-register.md); `B-xx` = backlog item below.

## Scorecard

### Progress

One row per update; the baseline is never changed. Percent = implemented / applicable.

| Date | Change | Impl. | Partial | Not impl. | N/A | Implemented % |
|---|---|---|---|---|---|---|
| 2026-11-15 | Baseline | 6 | 25 | 16 | 9 | 13% |
| 2026-11-15 | B-01 MFA: 6.4 ❌→✅, 6.5 ❌→🟡 | 7 | 26 | 14 | 9 | 15% |
| 2026-11-15 | B-02 ExpertBook evidence: 4.3, 4.5, 9.1, 10.1–10.3 ❌→🟡 (Fedora PC pending) | 7 | 32 | 8 | 9 | 15% |
| 2026-11-15 | B-03 router evidence; no status change (6.3 N/A now evidenced; router default password accepted as R-026) | 7 | 32 | 8 | 9 | 15% |
| 2026-11-15 | Health checks: monitoring CT 116 added, Tailscale now tested in `--check` (E-012); no status change | 7 | 32 | 8 | 9 | 15% |
| 2026-11-15 | R-023: Vaultwarden `/admin` off by default (E-014); no status change (6.5 still 🟡) | 7 | 32 | 8 | 9 | 15% |
| 2026-11-15 | B-06 incident response (E-015): 17.1, 17.2 🟡→✅, 17.3 ❌→✅ | 10 | 30 | 7 | 9 | 21% |
| 2026-11-15 | B-05 pve security auto-updates (E-013); no status change (7.3 still 🟡, Fedora PC pending) | 10 | 30 | 7 | 9 | 21% |
| 2026-11-15 | B-04 inventory (E-016): 1.1, 5.1, 6.1 🟡→✅; 5.3, 6.2 ❌→✅; 1.2 ❌→🟡 | 15 | 28 | 4 | 9 | 32% |
| 2026-11-15 | Asset discovery (E-017): 1.1 ✅→🟡 (LAN devices were from memory; 3 of 4 DHCP hosts unidentified, router lease table blocked by E-011) | 14 | 29 | 4 | 9 | 30% |
| 2026-11-15 | B-07 log management (E-018): 8.1 ❌→✅ (8.2, 8.3 still 🟡) | 15 | 29 | 3 | 9 | 32% |
| 2026-11-15 | B-10 pve firewall, Tailscale-only admin (E-020–E-022); no status change (4.4 still 🟡: CTs 113–115) | 15 | 29 | 3 | 9 | 32% |
| 2026-11-15 | Round 4: CT 113–115 firewalls (E-025), .16 → pve:22 drop proven (E-024), Funnel guard (E-023), Tailscale auto-updates (R-029): 4.4 🟡→✅ (4.5 still 🟡, Fedora PC pending) | 16 | 28 | 3 | 9 | 34% |
| 2026-11-17 | ISP router swap: new router reviewed and hardened, lease table read (E-042–E-045, [router-baseline.md](router-baseline.md)); no status change (1.2, 4.2, 4.7, 9.2, 12.1 still 🟡: IPv6 DNS bypass R-032, clients in static range R-033, admin password pending R-026) | 16 | 28 | 3 | 9 | 34% |
| 2026-11-17 | IPv6 check (E-046): every guest has public IPv6; VM 120 has no host input filter, its SSH and LLMNR listen on IPv6: 4.4 ✅→🟡 until B-16 | 15 | 29 | 3 | 9 | 32% |
| 2026-11-17 | B-16 VM 120 IPv6 and LLMNR off (E-059, E-060): 4.4 🟡→✅ | 16 | 28 | 3 | 9 | 34% |
| 2026-11-18 | ExpertBook BitLocker (E-071), Fedora PC LUKS (E-050, E-070): 3.6 ❌→✅ | 17 | 28 | 2 | 9 | 36% |
| 2026-11-20 | Password pattern rotated, every in-scope account unique with 2FA (E-083, R-037): 5.2 🟡→✅ | 18 | 27 | 2 | 9 | 38% |
| 2026-11-20 | Rerate from existing evidence: 1.1, 1.2 🟡→✅ (B-15, E-079); 11.3 🟡→✅ (PC copies encrypted, E-071, E-050, E-070); 4.5 stays 🟡 (Fedora G1 fixed by E-054, rest of B-02 pending) | 21 | 24 | 2 | 9 | 45% |
| 2026-11-21 | 3.5 ❌→🟡: disposal procedure written ([data-disposal.md](data-disposal.md)), not yet used | 21 | 25 | 1 | 9 | 45% |
| 2026-11-21 | Inventory from code and vulnerability process (E-090): 7.1 🟡→✅; 2.1, 2.2 stay 🟡 (B-31, PCs); 7.2 stays 🟡 until the Grype baseline is triaged (B-32) | 22 | 24 | 1 | 9 | 47% |
| 2026-11-21 | B-32 Grype baseline triaged (E-091): 7.2 🟡→✅ (SLAs, dated triage, KEV check, exceptions R-040–R-042 expiring 2026-12-21) | 23 | 23 | 1 | 9 | 49% |
| 2026-11-21 | Data management process and data inventory ([data-management.md](data-management.md), [data-inventory.md](data-inventory.md)): 3.1, 3.2 🟡→✅; 3.4 ✅→🟡 (retention of several stores left to defaults, B-33). EOL check in CI (`software-inventory.py --eol`): 2.2 stays 🟡 (PostgreSQL 14 past EOL, R-044, B-35) | 24 | 22 | 1 | 9 | 51% |
| 2026-11-21 | 2.3 ❌→🟡: monthly unauthorized-software review and read-only drift check written ([inventory.md](inventory.md#23-unauthorized-software-monthly), `ansible/software-drift.yml`); ✅ after the first real run | 24 | 23 | 0 | 9 | 51% |
| 2026-11-23 | First software drift run, baseline for all 8 managed hosts (E-101): 2.3 🟡→✅ (admin PCs still listed only, B-02) | 25 | 22 | 0 | 9 | 53% |
| 2026-11-23 | B-33 and B-38 deployed on VM 120 and pve (E-113): 3.4, 8.2, 8.3 🟡→✅ (every in-scope server ships to Loki; admin PCs not part of central logging) | 28 | 19 | 0 | 9 | 60% |

### Baseline 2026-11-15 (per control)

| Control | Impl. | Partial | Not impl. | N/A | Total |
|---|---|---|---|---|---|
| 1 Asset inventory | 0 | 1 | 1 | 0 | 2 |
| 2 Software inventory | 0 | 2 | 1 | 0 | 3 |
| 3 Data protection | 1 | 3 | 2 | 0 | 6 |
| 4 Secure configuration | 2 | 3 | 2 | 0 | 7 |
| 5 Account management | 0 | 3 | 1 | 0 | 4 |
| 6 Access control | 0 | 1 | 3 | 1 | 5 |
| 7 Vulnerability management | 0 | 4 | 0 | 0 | 4 |
| 8 Audit logs | 0 | 2 | 1 | 0 | 3 |
| 9 Browser and email | 0 | 1 | 1 | 0 | 2 |
| 10 Malware defenses | 0 | 0 | 3 | 0 | 3 |
| 11 Data recovery | 2 | 2 | 0 | 0 | 4 |
| 12 Network infrastructure | 0 | 1 | 0 | 0 | 1 |
| 14 Security awareness | 0 | 0 | 0 | 8 | 8 |
| 15 Service providers | 1 | 0 | 0 | 0 | 1 |
| 17 Incident response | 0 | 2 | 1 | 0 | 3 |
| **Total** | **6** | **25** | **16** | **9** | **56** |

Of the 47 applicable safeguards: **6 implemented (13%)**, 25 partial, 16 not implemented. Controls 13 and 16 have no IG1 safeguards.

The strength is in what the repo can prove: configuration as code, backups, recovery. The weak spots are mostly outside the repo (PCs, router, MFA). Many of them are probably on but unproven, so collecting evidence (B-02, B-03) is the cheapest way to raise the score.

## Prioritized backlog

| ID | Gap | Safeguards | Why first |
|---|---|---|---|
| ~~B-16~~ | **Done 2026-11-17** (E-059, E-060): VM 120 has no IPv6 address and LLMNR is off (roles/docker: drop-in for netplan's `10-netplan-eth0.network` with `IPv6AcceptRA=no`, `LinkLocalAddressing=no`, `LLMNR=no`, resolved `LLMNR=no`). Outside reachability test not possible before or after (phone carrier and the off-site network have no IPv6). Left: test the router's inbound IPv6 filtering from an IPv6-capable outside network when one is available (R-032) | 4.4, 12.1, R-032 | — |
| ~~B-01~~ | **Done 2026-11-15** (E-001–E-008). Left over: admin web UIs without MFA (R-023); Vaultwarden `/admin` now off by default (E-014) | 6.4, 6.5 | — |
| B-02 | PC baseline evidence. **ExpertBook done 2026-11-15** (E-009). Left: run `scripts/pc-evidence.sh` on the Fedora PC (off-site now) | 4.3, 4.5, 7.3, 9.1, 10.1–10.3 | Turns these 🟡 into ✅ |
| ~~B-03~~ | **Done 2026-11-15** (E-010, E-011). Router replaced by the ISP 2026-11-17 and re-reviewed (E-042–E-045, [router-baseline.md](router-baseline.md)). Left: set and test a unique admin password (R-026). User remote management is not exposed to this account (ISP-managed, accepted in R-034) | 4.2, 4.7, 6.3, 12.1 | — |
| ~~B-04~~ | **Done 2026-11-15** ([inventory.md](inventory.md), E-016). Router lease table read 2026-11-17 (E-044); left: B-15 | 1.1, 1.2, 5.1, 5.3, 6.1, 6.2 | — |
| ~~B-05~~ | **Done 2026-11-15** (E-013). PVE packages stay manual (`host.yml`, tag `upgrade`) | 7.3 | — |
| ~~B-06~~ | **Done 2026-11-15** ([incident-response.md](incident-response.md), E-015) | 17.1–17.3 | — |
| ~~B-07~~ | **Done 2026-11-15** ([log-management.md](log-management.md)). Caddy access log on. Left: pveproxy access log 7 days; central store in progress as B-23 (Loki on CT 116, E-073; no host ships logs yet) | 8.1–8.3 | — |
| B-09 | Off-site copy on the Fedora PC (kept off-site). Design 2026-11-21: [ADR-006](decisions/ADR-006-offsite-backup.md), restic to an append-only rest-server over Tailscale (proposed); build is B-29 | 11.4, R-009 | Only fire/theft protection; planned by owner |
| ~~B-10~~ | pve management-plane firewall. Design in [pve-firewall-plan.md](pve-firewall-plan.md): recommended B (Tailscale on pve, 8006/22 only via `tailscale0` + .16 for monitoring, Caddy `proxmox` site removed, Tailscale ACLs); A (LAN IP allowlist, needs the router) rejected as weak against a LAN attacker (R-027). B approved and **done 2026-11-15** (E-020–E-022). CTs 113–115 firewalled and Tailscale auto-updated in round 4 (E-025, R-029) | 4.4, R-001–R-003, R-007, R-027, R-029 | — |
| B-11 | Tailnet Lock: new tailnet devices need a signature from the ExpertBook or Fedora PC, so a compromised Tailscale account or control plane can't add a device. Plan: check current docs (iPhone as signer, pre-signed auth keys for pve/CT 113 rejoin), `tailscale lock init` with both PCs, disablement secrets in Vaultwarden + offline, update R-029. Do on a weekend with the ExpertBook at home | 6.4, R-029 | Not urgent: R-029 residual 5, pve still needs TOTP or the SSH key |
| B-08 | Disk encryption on PCs (reverses the R-017 acceptance) and secure disposal procedure | 3.5, 3.6, 11.3 | Encryption done 2026-11-18 (E-071, R-017 mitigated); disposal procedure written 2026-11-20 ([data-disposal.md](data-disposal.md)), first real use = 3.5 evidence |
| B-12 | CI rebuild-and-compare for self-built binaries: a clean GitHub runner rebuilds Gatus from the pins in `roles/gatus/defaults` and fails if the SHA-256 differs from `gatus_sha256`; same job can later build Caddy with xcaddy (R-004). 2026-11-21: Caddy part built as job `caddy-build` ([ADR-008](decisions/ADR-008-pinned-caddy-build.md), no xcaddy, report-only until two runner builds match); Gatus part still open | 2.1, 16.x, R-031, R-004 | Only independent check of the build chain |
| B-13 | Renew the Grafana `homepage` service-account token before it expires on 2027-11-16 (Grafana → Service accounts; new token into `vault_homepage_grafana_token`, run `services.yml --limit docker`, then the new date in `homelab-check` in `ansible/host.yml`). homelab-check warns from 30 days before | 5.4 | Homepage's Proxmox/Grafana cards stop working on expiry |
| ~~B-14~~ | **Done 2026-11-17** (E-053): Pi-hole serves the owner's devices via Tailscale DNS (global nameserver 192.168.1.14 only, override on; [ADR-001](decisions/ADR-001-pihole-tailscale-dns.md)); router DHCP DNS 1.1.1.1, 1.0.0.1, checked by a DHCPOFFER from pve. Pi-hole is the only global nameserver on purpose (no fallback: parallel queries would leak blocked domains). Household IPv6 RA DNS accepted (R-032). Left over (optional): `Resolve-DnsName doubleclick.net` on the ExpertBook → 0.0.0.0 | 9.2, R-032 | — |
| ~~B-15~~ | Clients at .35 and .41 (randomized MACs `fe:82:12:…`, `6e:33:07:…`): identify, rejoin Wi-Fi or reserve them in .50+; check the lease list is clear of .11–.49 | 1.1, 1.2, R-033 | **Done 2026-11-19** (E-079): owner's iPad and iPhone, now .55 and .61; nothing else in .11–.49 |
| B-17a | Fable 5.2 audit fixes for the 2026-11-18 off-site run. Only these three items were written down; the audit's other findings were never captured in the repo and are not reconstructed here (B-19). (a) Syncthing DOCKER-USER exception: destination narrowed to the VM's own IP (`--ctorigdst`); source stays the LAN subnet, since home PCs may sync directly and Tailscale's subnet route may not capture LAN traffic. Applied (E-062); PC sync proven at the home visit (E-080). (b) Vaultwarden as non-root: **deferred**. The image (1.37.5) has no `USER`, so it runs as root, listening on 80 (`ROCKET_PORT=80`), and `/opt/vaultwarden/data` has been written by root since install. The change means chowning the live vault data and adding `user:` + a new `ROCKET_PORT` to compose, on the only password vault, from off-site. The gain is only against a container escape: no docker.sock, default capabilities and seccomp, port reachable only from Caddy. Revisit at a home visit together with a Vaultwarden restore test, or sooner if a Vaultwarden advisory allows code execution in the container. (c) R-027: ARP-spoofing / MITM scenario added; fix planned as B-20 | 4.4, R-027 | Planned |
| ~~B-17b~~ | **Done 2026-11-18**: Authelia round. Grafana daily login via Authelia OIDC, local `admin` break-glass (E-061, E-063); Grafana built-in alerting off (E-064); HTTP/3 off, udp/443 closed, Authelia branding (E-065); Immich family + camellia login only via Authelia OIDC, password login break-glass only, session 5 min / 1 h (E-066); passkey wording in R-030 | 5.4, 6.5, R-023 | — |
| ~~B-18~~ | Home visit Thursday 2026-11-19 (physical access): BIOS AC Recovery = Power On and no POST halts, power-cut test, pve upgrade (pending PVE packages) with reboot, B-15, R-026. Checklist: [runbooks/home-visit-2026-11-19.md](runbooks/home-visit-2026-11-19.md) | 7.3, 7.4, R-026, R-033 | **Done 2026-11-19** (E-075–E-082, INC-003); R-026 deferred to B-25 |
| B-19 | Re-run an independent security audit and track every finding in the repo (backlog row or risk) the day it is reported | — | B-17a: most of the Fable 5.2 audit was lost because it lived only outside the repo |
| B-20 | Internal-only bridge (`vmbr1`, no physical port) for guests that need no LAN exposure; VLANs instead once an own router exists (R-034 fix). Plan only. Candidates: CTs 116, 117, 118 (reached only via Caddy). Needs: second NIC on Caddy, NAT on pve for their updates, Ansible via a jump host, monitoring/Gatus paths re-checked. VM 120: second NIC on `vmbr1` with the app ports bound there; only Syncthing 22000 and SSH stay on the LAN NIC | 4.4, R-027 | Takes the Caddy → backend HTTP legs off the household L2 (ARP spoofing) |
| B-21 | TLS on the Caddy → backend legs that are still plain HTTP, same pattern as Authelia: self-signed cert made on the backend (IP SAN), Caddy trusts only that cert (`backend_cert`, `https://` backend). Plan only. VM 120: one cert for the VM and one small TLS front on VM 120 (e.g. Caddy on the VM host serving that cert) in front of Vaultwarden, both Immich, ezBookkeeping, Homepage; app ports then bind 127.0.0.1 and DOCKER-USER rules move to the front's ports. Grafana and Gatus can serve TLS natively; Pi-hole v6 serves HTTPS natively but its cert has no IP SAN (needs `tls_server_name`). Needs: the Caddyfile `https://` branch to keep the `authelia_session` cookie strip; each app's trusted-proxy setting (Vaultwarden `IP_HEADER`, ezBookkeeping, Immich) re-checked so client IPs stay right; Immich upload size/timeouts on the second hop. Gain vs B-20: B-21 stops reading or changing traffic on every leg (cookies, photos, vault sync) and can be done leg by leg from off-site with a one-line rollback (backend back to `http://`); it does not stop an ARP spoofer posing as Caddy's IP (.15) to reach app ports, or IoT reaching guest SSH/UIs. B-20 removes the guests from the household L2 (covers both) but changes networking on pve and VM 120: home visit with console only | 3.10, 4.4, R-027 | Recommended before B-20: most of R-027's MITM impact for less effort and no lockout risk; B-20 after, at a home visit |
| B-22 | SSH with FIDO2 hardware keys instead of key passphrases. Plan only, no purchase decided. Two YubiKeys (primary + backup); per admin PC one `ssh-keygen -t ed25519-sk -O verify-required` key per YubiKey (PIN + touch), non-resident so the key handle stays on that PC and a lost YubiKey alone is useless: 4 public keys in `phat_ssh_keys`, each PC still revocable on its own. Fedora PC: native libfido2 + udev rules. ExpertBook WSL: WSL2 has no USB and Windows OpenSSH's FIDO support would need interop (kept off, E-026), so usbipd-win (bind once as admin, `usbipd attach --wsl` per session; Windows loses the key while attached). One touch per new host connection (ControlPersist reuses them). Replaces the passphrase + `ssh-add -t 30m` step; the agent can't use the key without a touch. `pam_u2f` (a key touch for sudo and the lock screen) stays out until the owner actually buys the two YubiKeys | 5.2, 6.5, R-028 | Planned |
| ~~B-23~~ | **Done 2026-11-23 for the CTs and pve** (stage 2: CTs 113–118 E-093, E-104; pve E-108; stage 3 rules live E-094, E-096, pve rules now have input). VM 120 (Docker log driver → journald) and the pveproxy access-log file moved to B-38; log-management.md updated 2026-11-23. Original scope: Central logs per [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md) (design approved 2026-11-18). Stages, each `--check --diff` first and its own evidence: (1) Loki 3.7.x pinned on CT 116 (`roles/monitoring`): RAM 2 → 3 GB and disk 16 → 24 GB via OpenTofu, TLS on 3100 (self-signed, IP SAN .16), firewall 3100 only from pve and CTs/VM 120, 30-day retention, Grafana datasource provisioned (`editable: false`); (2) role `alloy` per host, CT 117 first, then the other CTs, pve, VM 120 (journald; pveproxy access log; Docker log driver → journald last), redaction in Alloy; (3) Loki ruler rules (AutheliaLoginFailures, PveSshNotFromTailnet, SudoUnexpected) → Alertmanager → Discord, each proven with its safe trigger from ADR-004; (4) evidence; (5) rewrite log-management.md and recalculate CIS 8.2/8.3 | 8.1–8.3, R-035 | Stage 1 done 2026-11-18 (E-073); stage 2: role `alloy` written and render-tested 2026-11-20, not deployed (plan in [log-management.md](log-management.md#central-shipping-b-23-stage-2)); stage 3 rules written and tested 2026-11-20, not deployed; deploy after senders exist (CT 117 first; PveSshNotFromTailnet and SudoUnexpected only fire once pve ships logs) ([log-management.md](log-management.md#alert-rules-b-23-stage-3)); stages 2–5 open. Order: Alloy on CT 117 must run before (or with) the next `host.yml` run, else homelab-check posts a daily false alarm ("could not read user alloy's groups", `host.yml:315-322`) 2026-11-22: stage 2 started (CT 117, E-093). 2026-11-22: stage 3 deployed, SudoUnexpected proven (E-094, E-096). 2026-11-23: stage 2 on CTs 113–116 and 118 (E-104); left: pve (`host.yml` play written, pve not yet in group `alloy`), VM 120 (Docker log driver), pveproxy access log |
| ~~B-24~~ | R-023 MFA gaps (decision in R-023, 2026-11-18): Pi-hole v6 built-in TOTP via `roles/pihole` (seed in ansible-vault `vault_pihole_totp_secret` and Ente Auth; set only when `pihole-FTL --config webserver.api.totp_secret` is empty; no app password; test UI login and that the uptime probe `/admin/` still passes); Syncthing GUI stays tunnel-only (docs note only, no code) | 6.5, R-023 | **Done 2026-11-18** (E-072) |
| B-25 | Own router (GL.iNet) behind the ISP CPE, ideally with the ONT in bridge mode: unique admin password in Vaultwarden (closes R-026), firmware the owner patches, VLANs for IoT (R-027, replaces B-20). Plan only, no purchase yet | 4.2, 4.7, 12.1, R-026, R-027, R-034 | Planned; R-026 accepted until then |
| ~~B-26~~ | Loki readiness probe: blackbox `loki_ready` on `https://<CT 116>:3100/ready` with Loki's pinned cert, alert `LokiNotReady` after 20 min (covers the ~14–16 min cold boot); until now only health.yml checked it during a run | 8.2, ADR-004 | **Done 2026-11-20** (E-088) |
| B-28 | Ansible logs in to the CTs as a sudo user instead of root over SSH, then `PermitRootLogin no` on every CT (VM 120 already uses phat). Plan: [ADR-007](decisions/ADR-007-ct-sudo-user.md), code behind `base_sudo_user` (off), not deployed. 2026-11-23: phase 1 step 1a done on CT 117 only (`base_sudo_user: true` in inventory, E-111); root login unchanged. Before phase 2 there: add `gatus: [phat]` to `monitoring_loki_sudo_allowed`. Other CTs not started | 4.7, 5.4 | Risky: a wrong step locks Ansible out of every CT; needs a home visit with console access. ADR-007: rescue is `pct enter` from pve over the tailnet, so one CT at a time works off-site |
| B-29 | Build the off-site copy per [ADR-006](decisions/ADR-006-offsite-backup.md): rest-server `--append-only` on the Fedora PC, Tailscale grant `tag:pve` → `fedora:8000`, `offsite_copy_enabled` + two vault keys, weekly `offsite-copy` timer on pve (code in `ansible/host.yml`, off by default), healthchecks check `offsite-copy`; then a delete from pve proven refused and a first restore from the off-site copy ([restore-test.md](runbooks/restore-test.md)). Planned, not started | 11.4, R-009 | Closes the single-site gap once the restore is proven; open questions in ADR-006 first |
| ~~B-30~~ | **Done 2026-11-23** (E-102): grant narrowed to tcp/udp 22000 at 00:23. Follow-up 2026-11-23: grant removed from the repo policy (dead: the PCs dial VM 120, no LAN route to the tailnet); removed in the console 2026-11-23, Syncthing still connected and 100% (E-103). Narrow the Tailscale grant `192.168.1.0/24 → expertbook, fedora` from `*` to Syncthing (tcp/udp 22000): today any home LAN device reaches every port of both PCs through CT 113, incl. rest-server :8000 ([threat-model.md](threat-model.md) gap 5, ADR-006 update). Console first, then docs/tailscale-policy.hujson; tested by hand from VM 120 before and after (policy tests can't take a LAN source). Steps: [admin-pc-session-2026-11-24.md](runbooks/admin-pc-session-2026-11-24.md) B-30. Opened 2026-11-21, not started | 4.4, 4.5, R-027 | Removes the LAN → PC path except Syncthing |
| B-31 | Fix the [software inventory](software-inventory.md) findings: digest pins for vaultwarden and syncthing (tag only today); exact versions for the three Ansible collections (`requirements.yml`, `>=` today) and the OpenTofu CLI (`>= 1.10`); the unpinned installers/upgrades: Pi-hole installer from `master` and `pihole -up` (R-005), Caddy `add-package`/`caddy upgrade` (R-004, ADR-008 rollout), Docker CE and the caddy/tailscale apt packages (newest in repo). Each fix regenerates the inventory, so the list shrinks in CI 2026-11-21: vaultwarden 1.37.5 and syncthing 2.1.7 pinned to their registry digests for the **same** tags (Docker Hub `tag_last_pushed` 2026-11-01 and 2026-10-21, before their 2026-11-13/14 deploys, so unchanged since deploy). Monday, expected recreate: vaultwarden and syncthing only (same image, digest pin; Compose hashes the image string, and `--check` cannot show it because compose.yml is not written in check mode). Any OTHER container recreated or any image pulled with a different digest = stop. After the real run: Vaultwarden web login, `rbw sync` on ExpertBook, Syncthing UI shows peers connected; log the result in the Monday evidence entry. ADR-008 rollout (Caddy) at the next home visit after 2026-11-26, steps in [ADR-008](decisions/ADR-008-pinned-caddy-build.md#rollout-owner-next-home-visit-after-thu-2026-11-26). 2026-11-21 (round 4): Ansible collections pinned exact to what CI resolved (ansible.posix 2.2.2, community.docker 5.4.0, community.general 14.0.1) and OpenTofu `= 1.13.9` (= CI `tofu_version`); no host changes. Renovate prepared, not enabled ([ADR-009](decisions/ADR-009-dependency-updates.md)). Left: Docker CE (4 packages), the caddy and tailscale apt packages, the Pi-hole installer and `pihole -up`: the versions on the hosts are unknown from the repo, so they are not pinned yet. Plan: at the next home visit read them read-only, then pin to exactly those in a later commit (apt `name=version` plus a preferences.d hold, as for Grafana; Pi-hole installer from the matching release tag with a checksum), `--check --diff` first. Read-only command (from `ansible/`, inside the usual rbw/ssh-agent wrapper): `ansible pve,docker,caddy,tailscale,pihole -m ansible.builtin.shell -a "dpkg-query -W docker-ce docker-ce-cli containerd.io docker-compose-plugin caddy tailscale 2>/dev/null; command -v caddy >/dev/null && caddy version; command -v pihole >/dev/null && pihole -v; true" --vault-password-file ../scripts/rbw-vault-pass` 2026-11-22: versions read on the hosts: docker (VM 120) docker-ce and docker-ce-cli 5:29.9.3-1~debian.13~trixie, containerd.io 2.4.2-4~debian.13~trixie, docker-compose-plugin 5.7.1-1~debian.13~trixie; caddy (CT 115) apt package caddy 2.11.9, running binary v2.11.9; tailscale 1.104.7 on pve and CT 113; pihole (CT 114) Core v6.6, Web v6.6.1, FTL v6.9 (each = latest that day); pin in a later commit, --check --diff first 2026-11-23: Docker CE (4 packages) and the caddy apt package pinned exactly with apt holds. **Accepted exception (owner, 2026-11-23): tailscale stays unpinned** on pve and CT 113: it is the only admin path, so its security fixes arrive at once through unattended-upgrades (Tailscale origin, signed repo) instead of waiting for a manual bump; the inventory keeps listing it as unpinned on purpose. Pi-hole installer and `pihole -up` stay open (pinning the installer does not pin FTL/web, R-005) | 2.1, 2.2, R-004, R-005 | Inventory exists (2026-11-21); these are the items it flagged 2026-11-22: vaultwarden and syncthing digest pins deployed to VM 120, same images, only those two recreated (E-098) |
| ~~B-32~~ | Triage the Grype baseline ([vulnerability-management.md](vulnerability-management.md)): per image, reachable or internal per [threat-model.md](threat-model.md); fixed-by-upgrade vs base-image noise; a target date per SLA; anything not fixed within its SLA becomes a risk-register exception **Done 2026-11-21** ([vuln-triage/2026-11-21.md](vuln-triage/2026-11-21.md), E-091): 105 criticals classified, 3 exceptions R-040–R-042 expiring 2026-12-21, internal items due 2026-12-21 | 7.2 | 7.2 stays 🟡 until done: the baseline has ~100 untriaged criticals, and the 7-day SLA would be breached on day one |
| ~~B-33~~ | **Done 2026-11-23** (E-106: CTs and pve; E-113: VM 120, then `retention_enforce: true` in group_vars, host vars removed). Original: Retention values in the repo ([data-inventory.md](data-inventory.md#findings) findings 2, 4). **Decision 2026-11-21**: Pi-hole DNS history 30 days (data minimisation). **Repo part done 2026-11-21**, behind `retention_enforce: false` (`ansible/group_vars/all/main.yml`), so no run changes a host until it is turned on: journald drop-in `MaxRetentionSec=90day`, size cap unchanged (`roles/base/tasks/retention.yml`, pve via `host.yml`); Pi-hole `database.maxDBdays` 30 (`pihole_retention_settings`, merged into the existing settings loop; [docs](https://docs.pi-hole.net/ftldns/configfile/#maxdbdays)); Docker `log-opts` 20m × 5 = the `local` driver's current default, written out (`roles/docker/templates/daemon.json.j2`); Immich `backup.database` = v3.4.1's documented default (14 dumps, 02:00), written out; Authelia 4.39.28 has no retention setting (not supported, noted in the inventory). Test `roles/base/tests/retention.yml` (CI): flag off renders every file byte-identical to before and skips the journald tasks; flag on adds the limits. **Rollout**: the next home visit after 2026-11-26, together with ADR-008 and B-34 (CT 115). Host by host with `-e retention_enforce=true --limit <host>`, `--check --diff` first, then the real run, each checked before the next: (1) CT 117 gatus, then the other CTs (journald restart only); (2) CT 114 pihole: FTL restart, and **queries older than 30 days are deleted** (irreversible by design; older copies stay in vzdump for up to 3 months); (3) pve via `host.yml --skip-tags upgrade`; (4) VM 120 last, in a quiet window: **a `daemon.json` change restarts dockerd, which restarts every container** (none is recreated by it; log-opts only apply to containers created later, and the values equal today's defaults), and the Immich config change **recreates both immich-server containers**; then Gatus all green and `rbw sync`. After all hosts: set `retention_enforce: true` in group_vars (commit), one evidence entry. CIS 3.4 stays 🟡 until then. Opened 2026-11-21 2026-11-23: deployed on CTs 113–118 and pve, Pi-hole 30 days (E-106); VM 120 left (snapshot first, quiet window), then the group_vars flag | 3.4, 8.1 | — |
| ~~B-34~~ | **Done 2026-11-23** without ADR-008: rendered Caddyfile validated with Caddy 2.11.6–2.11.9, CT 115 runs 2.11.9, deployed alone (reload only), redaction proven in Loki (E-107). Original plan: Strip query values from the Caddy access log (Immich share-link keys and other tokens in query strings; [data-inventory.md](data-inventory.md#findings) finding 3): a `log` filter in `Caddyfile.j2` that deletes query values, keeping Caddy's Authorization/Cookie redaction. Deploy in the **same home visit as the ADR-008 rollout**: both change CT 115, one snapshot `pre-adr008` covers both ([ADR-008](decisions/ADR-008-pinned-caddy-build.md#rollout-owner-next-home-visit-after-thu-2026-11-26)). Opened 2026-11-21. 2026-11-23: filter written and tested with the pinned Caddy (`request>uri`), extended to `request>headers>Referer` after E-104 showed full query strings there; not deployed | 3.1, 8.2 | Secret values in a Personal-class log |
| B-35 | Move Immich's Postgres off 14 (past EOL 2026-11-12, R-044). Plan only: follow Immich's official upgrade path for the database major version (release notes / docs, the `ghcr.io/immich-app/postgres` tag Immich names), per instance (family, then camellia). Before anything: a fresh `pg_dump` backup of each instance and a restore test of it into a throwaway container; snapshot VM 120 (update.yml pattern). Not started; upstream v3.4.2 still ships 14. Opened 2026-11-21. Runbook (blocked on upstream, what to watch, fallback): [runbooks/immich-postgres-upgrade.md](runbooks/immich-postgres-upgrade.md) | 2.2, 7.4, R-044 | Closes R-044 |
| B-36 | Refactor duplicated tasks (2026-11-21 audit findings 4–6); no change to what hosts run, so `--check` must show no diff. (4) Alert plumbing in two places: `/etc/healthchecks.env` (`host.yml:263-268`, `roles/docker/tasks/main.yml:105-111`), `/etc/homelab-discord-webhook` (`host.yml:255-260`, `roles/syncthing/tasks/main.yml:120-125`), homelab-check service + timer (`host.yml:328-362`) next to the generic `roles/docker/tasks/timer.yml`: move both into `roles/base` as `tasks_from` files. (5) Grafana apt key + repo copied in `roles/monitoring/tasks/main.yml:174-192` and `roles/alloy/tasks/main.yml:4-22`: one shared task file; the key (B53AE77B…0458545) **expires 2027-08-22**, update both pins before then. (6) VMID formula `100 + last octet` in `update.yml:7`, `host.yml:305`, `host.yml:316`: one `vmid` var in group_vars. Opened 2026-11-21 | 4.1 | Deferred until after 2026-11-26 (Monday deploys keep clean `--check` diffs) |
| B-37 | Syncthing GUI login on VM 120: on 2026-11-22 none of the owner's saved passwords worked, though the bcrypt hash in ansible-vault was unchanged (E-098). Find the Vaultwarden item whose password matches `vault_syncthing_gui_password_hash` (test it through the SSH tunnel), or rotate on purpose: new password generated in Vaultwarden, `htpasswd -nBC 12` hash into vault.yml, `services.yml --limit docker` `--check --diff`, then real run; peers are watched by `syncthing-check` meanwhile | 5.2 | Done 2026-11-22: rotated, login proven (E-099) |
| ~~B-38~~ | **Done 2026-11-23** (E-113): VM 120 ships every container to Loki by name (`identifier`), pveproxy access log ships from pve (job `pveproxy`), homelab-check reads alloy's groups on VM 120. Original: Rest of central logging (from B-23): (1) VM 120 joins group `alloy` with Docker's log driver `local` → `journald`, rolled out together with B-33's `daemon.json` (one dockerd restart, every container restarts; snapshot first, quiet window), and a homelab-check alloy-group check for VMs (today CTs and pve only, `host.yml` shortcut comment); (2) pve's pveproxy access log (`/var/log/pveproxy/access.log`, file, 7 days) as an Alloy file source on pve, which needs read access for user alloy without widening it to `adm`/`www-data`. Opened 2026-11-23. **Repo part written 2026-11-23, not deployed**: (1) `docker` in group `alloy` → `daemon.json` `journald` (tag = container name, no `log-opts` size keys), dockerd restarted before the apps and each compose app recreated once; homelab-check reads user alloy's groups on VMs through `qm guest exec`; (2) `alloy_files` on pve, read by an ACL for user alloy (file + default ACL on the folder), no group. Owner runs (1) with `-e retention_enforce=true` in a quiet window | 8.2, 8.3, R-035 | — |
| ~~B-39~~ | **Done 2026-11-23** (E-112): 1 day idle, 7 days max, deployed on CT 116. Original: Shorter Grafana sessions so a break-glass `admin` sign-in can't stay open for days (E-109): set `GF_AUTH_LOGIN_MAXIMUM_INACTIVE_LIFETIME_DURATION` / `..._MAXIMUM_LIFETIME_DURATION` in `roles/monitoring` (decided 2026-11-23: 1 day idle, 7 days max; repo written, not deployed); `services.yml --limit monitoring` `--check --diff`, then real run (Grafana restart signs everyone out). Opened 2026-11-23 | 5.4, 6.5 | Break-glass session outlives its use |
| ~~B-40~~ | **Done 2026-11-23** (E-114): deployed on CT 116, 39 panels, screenshots in docs/evidence; six display fixes after the first look. Original: One main Grafana dashboard "Homelab" (`roles/monitoring/files/dashboards/overview.json`, uid `homelab-overview` kept) replacing the overview and storage dashboards: rows Overview, Storage, Network and services, Security and logs; variable `$host` (Loki `host` values = pve-exporter guest names). Every query was run against live Prometheus and Loki before commit; panels only for metrics that exist (no SMART, Pi-hole, Caddy-metrics, restic, Syncthing or backup-age metric: smartd log counts, blackbox probes, Caddy access-log counts and the backup/check unit states instead). The three log-alert panels run the rendered Loki rule query; `roles/monitoring/tests/dashboards.yml` (CI) fails if they drift (e.g. a new host in `monitoring_loki_sudo_allowed`: copy the rendered rule into the panel) or if any panel uses a datasource uid that is not provisioned. `storage.json` removed from the repo and from CT 116 (`state: absent`). Opened 2026-11-23 | 8.2 | — |
| B-41 | VM 120's `serial-getty@ttyS0` restarts in a loop (found by B-40's panels, E-114): the Debian cloud image boots with `console=ttyS0` but the VM has no serial port, so agetty fails ("failed to get terminal attributes", "could not get terminal name") about every 3 s: ~350 journal lines per 30 min, 9,224 of the 9,273 error/warning lines VM 120 sent to Loki in 24 h (2026-11-23 19:22), hiding the real ones in the dashboard and in any future error alert. Decision 2026-11-23 (advisor): (a) mask `serial-getty@ttyS0.service` in `roles/docker` (VM 120 only; the Proxmox noVNC console on tty1 stays). Rejected for now: (b) a `serial0` socket in OpenTofu, which needs a VM stop/start; can be revisited with B-42's QEMU restart. Opened 2026-11-23 | 8.2 | — |

## Assessment

Status key: ✅ Implemented · 🟡 Partial · ❌ Not implemented · ➖ Not applicable

### 1 Inventory and control of enterprise assets

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 1.1 | Detailed asset inventory | ✅ | [inventory.md](inventory.md) (servers from code, PCs, router, tailnet), E-016; LAN ping sweep E-017; router lease table 2026-11-17 (E-044); every LAN client identified from the router's client list, .35/.41 = owner's iPad/iPhone (E-079) | — |
| 1.2 | Address unauthorized assets | ✅ | Quarterly check in [inventory.md](inventory.md); tailnet checked (E-016); LAN ping sweep from pve (E-017); router lease table read after the swap (E-044); the two unknown clients identified and moved into .50+, static range holds only pve's guests (B-15, E-079) | — |

### 2 Inventory and control of software assets

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 2.1 | Software inventory | 🟡 | [software-inventory.md](software-inventory.md), generated from the code by `scripts/software-inventory.py`; CI fails if it drifts (E-090). Images with digest, apt/pip versions, downloads with checksum, self-built Gatus and Caddy (R-031, ADR-008), OpenTofu lock, CI tools | PC software not inventoried; packages that come with base images not listed; findings in B-31 |
| 2.2 | Authorized software is supported | 🟡 | `ansible/host.yml` asserts PVE 9; Debian 13 guests and packages on Debian security updates (`distro` rows in [software-inventory.md](software-inventory.md)); image bumps deliberate; ExpertBook Windows 11 26H2 (E-009); EOL check `scripts/software-inventory.py --eol` against endoflife.date in CI on every push and the Monday schedule (report-only, job summary) | PostgreSQL 14 in Immich past EOL since 2026-11-12 (R-044, B-35); rolling-release apps (Immich, Vaultwarden, Authelia, Pi-hole …) not on endoflife.date, so `unknown`; Fedora PC pending → B-02 |
| 2.3 | Address unauthorized software | ✅ | Monthly review process in [inventory.md](inventory.md#23-unauthorized-software-monthly); read-only drift check `ansible/software-drift.yml` (apt manual packages, running services, VM 120 containers) against `ansible/software-baseline/`; first run 2026-11-23 on all 8 managed hosts, baseline reviewed against the roles and apt history, one leftover (`nmap-common` on pve) removed, compare passed (E-101) | Admin PCs not compared (their apps are only listed by `scripts/pc-evidence.*`, B-02) |

### 3 Data protection

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 3.1 | Data management process | ✅ | [data-management.md](data-management.md): four classes, handling per class (location, at rest, in transit, access, backup, off-site per ADR-006, retention, disposal), owner, quarterly review; BP | — |
| 3.2 | Data inventory | ✅ | [data-inventory.md](data-inventory.md): every store with class, path (file:line), encryption, backup and retention, incl. homelab data on both PCs and paper | "unverified" markers are scope notes (host defaults, settings made by hand on the PCs), checked at the next home visit / admin PC session; the owner's other PC files are out of scope |
| 3.3 | Data access control lists | 🟡 | One uid and 0700 folder per app (`roles/immich`, `roles/ezbookkeeping`, `roles/syncthing`); secrets files 0600 root; `:ro` mounts; signups off | PCs not evidenced; virtiofs has no uid mapping (R-008) |
| 3.4 | Enforce data retention | ✅ | `backup_keep: 14` (`ansible/inventory.yml`); vzdump keep 7/4/3 (`backup_job_opts`); BP; retention as code on every host, `retention_enforce: true` in group_vars: journald 90 days, Pi-hole 30 days, Docker logs in the journal, Immich dumps 14 (E-106, E-113) | PCs keep everything on purpose (R-016); 4 cold archives of old CTs sit outside the prune, reviewed quarterly (R-013, E-029, E-030). 2026-11-21: 🟡 because several stores run on retention defaults not set in the repo (journald age, Docker logs, Pi-hole query DB, Authelia login history, Immich dumps; [data-inventory.md](data-inventory.md#findings)) → B-33; ✅ again once B-33 is deployed. 2026-11-23: B-33 deployed on every host (E-113): ✅ |
| 3.5 | Securely dispose of data | 🟡 | [data-disposal.md](data-disposal.md) (procedure, 2026-11-20) | Procedure written 2026-11-20 ([data-disposal.md](data-disposal.md): crypto-erase for the PCs, disk-level erase for pve, hard rule for the data disk) but never used, so no evidence yet; routine deletes are plain `rm` (E-029 used a checksummed keep list) → B-08. 2026-11-21: rated 🟡: the written procedure is a partial control; ✅ once its first real use is logged as evidence |
| 3.6 | Encrypt data on end-user devices | ✅ | ExpertBook: BitLocker on C:, XTS-AES 128, TPM + recovery password, 100 % (E-071); Fedora PC: LUKS2 on / and /home (E-050, E-070) | Neither has a pre-boot PIN or TPM2/FIDO2 token beyond the default (ExpertBook TPM-only, Fedora passphrase-only) |

### 4 Secure configuration of enterprise assets and software

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 4.1 | Secure configuration process | ✅ | Everything in git (OpenTofu + Ansible); `--check --diff` / `tofu plan` before apply (CLAUDE.md); CI lint and scans (CI) | — |
| 4.2 | Secure config for network infrastructure | 🟡 | Pi-hole, Caddy, Tailscale managed as code (`roles/pihole`, `roles/caddy`, `roles/tailscale`) | Router (ISP-replaced 2026-11-17): reviewed and hardened (UPnP off, firewall + DoS on, DHCP DNS = Pi-hole, DHCPv6 off, no forwards/DMZ; E-042, E-043), target in [router-baseline.md](router-baseline.md), not managed as code; IPv6 RA still hands out ISP DNS (R-032); WPS not visible (R-034) |
| 4.3 | Automatic session locking | 🟡 | ExpertBook: display off 5 min (3 on battery), Modern Standby, sign-in required every time (E-009); Fedora PC: DMS lock after 15 min and before suspend (E-050) | No SSH idle timeout on servers. TMOUT covers interactive shells; non-shell SSH sessions such as ssh -N rely on key-only auth and ClientAlive, no ChannelTimeout by design, 2026-11-21; accepted as R-045 2026-11-22: key-only SSH and readonly `TMOUT=900` on pve and every guest (E-095, E-097); ✅ once the Fedora PC idle lock is shown (B-02, 2026-11-24 to 11-26) |
| 4.4 | Firewall on servers | ✅ | pve firewall: 22/8006 only via the tailnet and from CT 116, default drop (`ansible/host.yml` step 9, E-022, E-024); DOCKER-USER (`roles/docker/templates/docker-user-firewall.service.j2`); CTs 113–118 nftables default drop, per-host rules in `inventory.yml` (`roles/firewall`, E-025; CT 116 moved off its allow-all ruleset, E-040); node_exporter `IPAddressAllow` | SSH on the CTs is open to the whole LAN (key-only; needed for Ansible from home and via the tailnet), R-027; VM 120 has no host input filter, but no IPv6 address and no LLMNR since B-16 (E-060), so only SSH (key-only, LAN) and Docker ports behind DOCKER-USER are reachable; CTs' `inet` tables cover IPv6 |
| 4.5 | Firewall on end-user devices | 🟡 | ExpertBook: Windows Firewall on for all profiles, inbound default (block) (E-009) | Fedora PC: G1 closed, Wi-Fi now in zone `public` and nothing on 5355 (E-054); its full baseline evidence still pending → B-02 |
| 4.6 | Securely manage assets and software | ✅ | SSH key-only, root login off on pve (`ansible/host.yml`, Step 6); keys managed exclusively (`roles/base`); admin GUIs over HTTPS or SSH tunnel only (Syncthing, Prometheus); CI hardened (6125bcc) | — |
| 4.7 | Manage default accounts | 🟡 | pve root SSH off, root GUI with TOTP (E-002); Grafana/Pi-hole/Syncthing admin passwords from vault; router remote admin off and refuses the default password from WAN (E-010) | Router admin still on the default password, accepted (R-026, E-011); new router's password change pending, its remote-admin setting is not exposed to this account (R-034); PC built-in accounts not evidenced |

### 5 Account management

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 5.1 | Inventory of accounts | ✅ | [inventory.md](inventory.md) (pve, guests, apps, router, SaaS), E-016 | — |
| 5.2 | Unique passwords | ✅ | Vaultwarden in use; every service secret is separate in ansible-vault; shared password pattern rotated out of every account the homelab depends on, all with 2FA (E-083, R-037); admin SSH key passphrases and pve sudo kept in the `ops` vault, typed only as fallback (ADR-005, R-038) | — |
| 5.3 | Disable dormant accounts | ✅ | Quarterly review in [inventory.md](inventory.md), first done 2026-11-15 (E-016) | — |
| 5.4 | Dedicated admin accounts | 🟡 | pve: phat uses sudo, root SSH off; tofu and prometheus have separate least-privilege tokens; Homepage uses read-only keys (Immich `server.statistics`, Grafana Viewer service account, E-033); Grafana daily account `phat` (Editor via Authelia) separate from the local `admin` (E-063) | ExpertBook daily account is a local admin (E-009), accepted as R-024; Fedora pending |

### 6 Access control management

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 6.1 | Access granting process | ✅ | Self-signup off (Vaultwarden `SIGNUPS_ALLOWED`, ezBookkeeping registration off), so only the admin creates accounts; written in [inventory.md](inventory.md) (E-016) | — |
| 6.2 | Access revoking process | ✅ | [inventory.md](inventory.md) (E-016) | — |
| 6.3 | MFA for externally-exposed apps | ➖ | No app is internet-facing: router has no port forwards, DMZ off, UPnP off, remote admin off (E-010); remote use goes through Tailscale | — |
| 6.4 | MFA for remote network access | ✅ | Tailscale is the only remote path; it logs in via GitHub with passkey + TOTP (E-006, E-007) | — |
| 6.5 | MFA for administrative access | 🟡 | pve GUI: TOTP + recovery keys for admin user and root (E-001–E-003); Vaultwarden account TOTP (E-004); GitHub and Cloudflare MFA (E-007, E-008); SSH key-only | No MFA on Vaultwarden `/admin`, Grafana `admin` (break-glass; daily login has MFA via Authelia, E-063) (R-023); Pi-hole has TOTP since E-072; Syncthing GUI tunnel-only (SSH key + bcrypt password, compensating control in R-023); router admin still on the default password, accepted until B-25 (R-026) |

### 7 Continuous vulnerability management

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 7.1 | Vulnerability management process | ✅ | [vulnerability-management.md](vulnerability-management.md): sources, cadence, SLAs, exceptions, evidence pattern; security auto-updates (`roles/base`); `update.yml` with snapshot, health check and rollback; Grype image scan in CI weekly and per push (E-090) | — |
| 7.2 | Remediation process | ✅ | SLAs by severity and exposure, exceptions as risk-register entries ([vulnerability-management.md](vulnerability-management.md)); first dated triage with KEV check ([vuln-triage/2026-11-21.md](vuln-triage/2026-11-21.md), E-091); time-boxed exceptions R-040–R-042 (expire 2026-12-21) | — |
| 7.3 | Automated OS patching | 🟡 | Guests: unattended-upgrades, Debian security, daily (`roles/base/files/52homelab-security`); pve: same, no PVE repo, no reboot (`ansible/host.yml`, E-013); ExpertBook: Windows Update searched today, installed yesterday (E-009) | Fedora PC pending (B-02) |
| 7.4 | Automated application patching | 🟡 | `update.yml` updates apps in one command, with digest checks (`roles/immich/tasks/update.yml`) | Manual on purpose (versions pinned); Caddy/Pi-hole supply chain R-004, R-005 |

### 8 Audit log management

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 8.1 | Audit log management process | ✅ | [log-management.md](log-management.md), E-018: sources, retention, quarterly review, incident step | — |
| 8.2 | Collect audit logs | ✅ | Persistent journald on all hosts; PVE task and access logs; Caddy access log (`roles/caddy`); Pi-hole query DB; app logs with real client IP (23d6d6d); central in Loki for pve and every CT (E-104, E-108), VM 120 (every container by name) and pve's pveproxy access log (E-113) | tailnet clients all show as .13 (R-006); PCs not reviewed. Was 🟡 until B-38 (decision 2026-11-23); ✅ since it was deployed: all 8 in-scope servers ship to Loki (E-113) |
| 8.3 | Adequate log storage | ✅ | Retention per source measured (E-018) and documented in [log-management.md](log-management.md); journald size-capped, Docker `local` rotation; journald 90 days and Pi-hole 30 days on pve and the CTs (E-106), VM 120 too, container logs now in its journal (E-113); 30-day copy in Loki of every server incl. the pveproxy access log (E-113) | pveproxy file on pve still 7 days (PVE-owned logrotate), its 30-day copy is in Loki; Loki sits on the same pve host (R-035). Was 🟡 until B-38 (decision 2026-11-23); ✅ since (E-113) |

### 9 Email and web browser protections

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 9.1 | Supported browsers and email clients | 🟡 | ExpertBook: Brave 157, Edge 157 (E-009) | Fedora PC pending → B-02 |
| 9.2 | DNS filtering | 🟡 | Pi-hole for the owner's devices via Tailscale DNS, override on, on any network (`roles/pihole`, [ADR-001](decisions/ADR-001-pihole-tailscale-dns.md), E-052) | Browser secure DNS (DoH) bypasses the filter; when CT 113/114 is down the break-glass (`tailscale set --accept-dns=false`, ADR-001) is unfiltered; household devices are out of scope (router DHCP DNS 1.1.1.1, IPv6 RA DNS from the ISP, R-032) |

### 10 Malware defenses

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 10.1 | Anti-malware software | 🟡 | ExpertBook: Defender on, real-time + tamper protection on (E-009) | Fedora PC pending → B-02 |
| 10.2 | Automatic signature updates | 🟡 | ExpertBook: signatures 0 days old (E-009) | Fedora PC pending → B-02 |
| 10.3 | Autorun/autoplay off | 🟡 | ExpertBook: AutoPlay turned off 2026-11-15 (E-009) | Fedora PC pending → B-02 |

### 11 Data recovery

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 11.1 | Data recovery process | ✅ | BP (scope, RPO/RTO, restore methods, quarterly review) | — |
| 11.2 | Automated backups | ✅ | Nightly vzdump, `app-backup` timers, Immich DB dumps; age checked daily by `homelab-check` (18276ac); dead man's switch (bebedfc); BP restore log 2026-11-14 | — |
| 11.3 | Protect recovery data | ✅ | Backups root-only or `:ro` to Syncthing; Syncthing TLS; secrets in vault; state encrypted (`terraform/versions.tf`); both PCs that hold copies ([inventory.md](inventory.md)) are disk-encrypted: ExpertBook BitLocker (E-071, its sync proven E-080), Fedora PC LUKS2 (E-050, E-070); R-017 mitigated | — |
| 11.4 | Isolated recovery data | 🟡 | PC copies the server can't modify or delete (receive-only, ignoreDelete, versioning); offline hard copy of family photos | No offsite copy yet (R-009); planned: B-29 per ADR-006 (append-only off-site copy, 2026-11-21); PCs are online |

### 12 Network infrastructure management

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 12.1 | Network infrastructure up to date | 🟡 | Pi-hole, Tailscale, Caddy updated via `update.yml`; router firmware recorded (E-010) | New router (2026-11-17) firmware V1.0.12, ISP-managed, no user update path; version recorded each quarter ([router-baseline.md](router-baseline.md), R-034) |

### 14 Security awareness and skills training

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 14.1–14.8 | Awareness program; social engineering; authentication; data handling; unintentional exposure; reporting incidents; missing updates; insecure networks | ➖ | Single-operator homelab: no workforce. Household members have no app accounts and use the router's DNS (ADR-001) | Revisit if anyone else gets admin access |

### 15 Service provider management

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 15.1 | Inventory of service providers | ✅ | Table below; reviewed with the risk register | — |

| Provider | Used for | Data it sees | Risk |
|---|---|---|---|
| GitHub | Repo, CI | Config (secrets encrypted) | R-021 |
| Cloudflare | DNS, DNS-01 cert challenges | DNS records, scoped API token | — |
| Tailscale | Remote access | Device list, connection metadata | R-006, R-007 |
| healthchecks.io (+ ntfy, email) | Dead man's switch | Job names, ping times | R-018, R-019 |
| Discord | Alerts | Alert text | — |
| caddyserver.com build service | Caddy with plugin | — (supplies the binary) | R-004 |
| Docker Hub / ghcr.io, Debian, Proxmox, Grafana, Pi-hole (GitHub) | Software sources | — | R-004, R-005 |

### 17 Incident response management

| ID | Safeguard | Status | Evidence | Gap / link |
|---|---|---|---|---|
| 17.1 | Personnel for incident handling | ✅ | Owner as handler, written in [incident-response.md](incident-response.md) (E-015) | No backup person (R-012) |
| 17.2 | Contacts for reporting incidents | ✅ | Alert channels (`ansible/host.yml`, `roles/monitoring`); provider contact list in [incident-response.md](incident-response.md) (E-015) | — |
| 17.3 | Process for reporting incidents | ✅ | Process and three playbooks in [incident-response.md](incident-response.md) (E-015); used for [INC-001](incidents/INC-001-vault-password-loss.md) and [INC-002](incidents/INC-002-immich-db-passwords-in-chat.md); alert path tested end to end (E-034) | — |

## Source verification

Each check of the safeguard IDs and titles against the official CIS document. No CIS text is copied here; only the result.

| Date | Document (file name, version) | SHA-256 of the file | Result | Differences fixed |
|---|---|---|---|---|
| 2026-11-15 | `CIS_Controls_Version_8.1.2___March_2025.xlsx` (v8.1.2, March 2025, from cisecurity.org) | `56ee1b73be5d80fa933332f9c5810da35b9d279e7e5ea1c8d67c9faed8a7ef5d` | IG1 rows filtered by script: 56 safeguards; IDs and titles identical to this assessment, none missing or extra | None needed |
