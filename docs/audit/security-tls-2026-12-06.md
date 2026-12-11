# Security audit: TLS of Caddy and the pve GUI (2026-12-06)

Round part 49 of the [audit method](method.md) (ADR-018): L1 testssl.sh, L2 review of the Caddy role's TLS settings and the pve `tailscale serve` setup, disprove pass, L3 mapping. Compared with the [crypto inventory](../inventories/crypto-inventory.md) (M2, M3); only disagreements are reported again.

| | |
|---|---|
| Scope | CT 115 Caddy TLS for `*.ixphat.xyz` (`ansible/roles/caddy`, `caddy_proxies`), the pve GUI on 443 (`tailscale serve`, `ansible/host.yml:792`) and pveproxy on 8006 (`ansible/host.yml:828`, `docs/tailscale-policy.hujson`). Out of scope: the apps behind Caddy, the Caddy → backend legs (B-21), DNS (B-84 watch) |
| Layers run | L1 testssl.sh (owner), L2, L3. L4 none |
| Baseline | HEAD `f9b9942` (local; last CI run 47619112943 green on `3d2efe1`); testssl.sh 3.2.5 default checks and ratings |
| Method | [method.md](method.md); [rules of engagement](../security/rules-of-engagement.md) signed 2026-12-06 14:04 +07 (see the engagement below) |
| Cost | L1 runs 4 × about 1 min. Disprove pass: one `disprover` subagent, 60,092 tokens, 23 tool calls, 109 s, 11 files read. Main agent's review not metered |
| Result | 7 candidates: 5 confirmed (1 Low, 4 Info), 0 unverified, 2 disproved |

Finding IDs are local to this report (`TS-<n>`, TLS; the Docker report of the same round uses `DS-<n>`).

**Agreement with the crypto inventory.** testssl agrees with M2 and M3 on every point they measured: TLS 1.3 and 1.2 only (SSLv2, SSLv3, TLS 1.0 and 1.1 not offered), X25519MLKEM768 offered, x25519 accepted, Let's Encrypt YE1 ECDSA P-256 certificates expiring 2027-02-11 (Caddy) and 2027-02-13 (pve 443). New beyond M2/M3: Caddy's TLS 1.2 suites are all forward-secret AEAD and testssl rates both Caddy names and pve 443 **A+**; pve 443 (tailscaled) also offers SecP256r1MLKEM768 and SecP384r1MLKEM1024, and TLS 1.2 CBC suites (TS-4); pveproxy on 8006 was not in M3 (TS-5).

## Findings (confirmed)

| ID | Sev | Position | File:line | Finding | Impact | Fix | CIS / CSF / ISO | Proposal |
|---|---|---|---|---|---|---|---|---|
| TS-1 | Low | P1 | `roles/caddy/templates/Caddyfile.j2:23-64`; `inventory.yml:33` | No `Strict-Transport-Security` header on the Caddy names (status, grafana; one site block for all names). Caddy redirects port 80 to HTTPS, but a first `http://` visit can be intercepted before the redirect. The pve part of the candidate is disproved: 443 and 8006 are reachable only on `tailscale0` (`host.yml:828`) and have no HTTP listener to downgrade | Needs an ARP spoofer on the LAN (R-027) and the owner typing `http://` or a bare name; that attacker already reads the plain-HTTP backend legs (B-21), so HSTS adds little. Recorded as observation A-47 in the part 28 audit but never as a row | `header Strict-Transport-Security "max-age=31536000"` in the wildcard site block (no `includeSubDomains`, no preload) | 4.1 / PR.PS-01 / 8.9 | B-95 |
| TS-3 | Info | P1, P2 | `group_vars/all/main.yml:100-102`; `roles/caddy/templates/Caddyfile.j2:32-57` | `status.ixphat.xyz` (Gatus) sends no `X-Frame-Options`, CSP or `X-Content-Type-Options`; Caddy adds none for any site | None in practice: the status page is read-only, needs no login and has no state-changing action | Same header block as TS-1 | 4.1 / PR.PS-01 / 8.9 | B-95 |
| TS-4 | Info | P2 | `ansible/host.yml:792`; `docs/inventories/crypto-inventory.md:11,26` | pve 443 (tailscaled, vendor TLS defaults, no repo setting) offers TLS 1.2 CBC-SHA1 suites (ECDHE-ECDSA-AES128-SHA, ECDHE-ECDSA-AES256-SHA); testssl: LUCKY13 "potentially vulnerable". M3 recorded TLS 1.2 accepted, not the suites | Reachable only by the two PCs inside WireGuard; LUCKY13 needs an on-path attacker inside the tunnel and a client that picks CBC over TLS 1.3 | None in the repo (vendor default); add the suites to the crypto-inventory row | 4.1 / PR.PS-01 / 8.9 | Crypto-inventory note |
| TS-6 | Info | P0 + P1/P2 | `docs/inventories/asset-inventory.md:84-86`; `docs/incident-response.md:164` | No CAA record for the names: any public CA may issue for the domain | A mis-issued certificate is usable only from an on-path position, since the names point to a private address; the quarterly Certificate Transparency check on crt.sh (baseline E-036) detects issuance | Optional CAA record that must also allow the DNS provider's own CAs | 4.1 / PR.PS-01 / 8.9 | None (watch item) |
| TS-7 | Info | method | `docs/audit/method.md:35` | method.md and this report's engagement said `--ip` means no DNS query; testssl still looked up CAA (TS-6 shows the result) through the ExpertBook's resolver, possibly tailnet DNS to AdGuard (.19). If so, that is a minor deviation from rules of engagement section 4 (no test on a component under an open watch window, B-84), since the engagement lists CT 119 as not targeted | One ordinary query; no host risk. Accuracy of the record | Fixed in this round: method.md and the engagement's Targets row reworded; on the next TLS scan while a DNS watch is open, check where the CAA lookup goes first | — | Done |

CIS IG1 first; CSF 2.0 and ISO 27001 through the CIS links in the [CSF profile](../compliance/nist-csf-2.0-profile.md) and the [SoA](../compliance/iso27001-soa.md). TS-1's closest safeguard, CIS 3.10 (encrypt data in transit), is IG2 and outside the IG1 assessment.

## Unverified

None.

## Disproved

| ID | Claim | Disproved by |
|---|---|---|
| TS-2 | BREACH: HTTP compression on `/` (status, grafana, pve 443 and 8006) lets an observer extract secrets | BREACH needs an observer of the TLS traffic. On the LAN that attacker already reads the same bodies in clear on the Caddy → backend leg (R-027, B-21); for pve the only path is inside WireGuard from an owner PC (`host.yml:828`, `tailscale-policy.hujson:38-42`). No added exposure |
| TS-5 | pveproxy on 8006 is a redundant admin entry with an unverifiable certificate (testssl grade M: PVE Cluster Manager CA, RSA 2048, names = pve's install-time FQDN, localhost and 192.168.1.42, not the tailnet name; chain incomplete; no CRL/OCSP; 730 days; TLS 1.2 CBC suites) | It is the documented GUI fallback for when `tailscale serve` breaks, accepted with its click-through threat in R-001 (`risk-register.md:86-93`, `tailscale-policy.hujson:37-42`). Dropping it removes no surface: a PC that reaches 8006 reaches the same pveproxy through 443, and SSH on 22. Note for R-001: the certificate names do not match the tailnet name |

## Evidence

- **testssl.sh** 3.2.5 (pinned in [method.md](method.md#pinned-host-tools); tarball SHA-256 matched, `tssl.tgz: OK`), run by the owner from the ExpertBook over the tailnet: `./testssl.sh --quiet --color 0 --warnings batch --connect-timeout 10 --openssl-timeout 10 --jsonfile <out>.json [--ip 192.168.1.15] <url>`, one target at a time. Output screened for secrets: none.

| Target | Start–done (+07) | testssl grade | Not OK (severity) |
|---|---|---|---|
| `status.ixphat.xyz` via 192.168.1.15:443 | 14:13:23–14:14:21 | A+ | HSTS (Low), CAA (Low), wildcard trust (Low), security headers (Medium), BREACH (Medium) |
| `grafana.ixphat.xyz` via 192.168.1.15:443 | 14:14:23–14:15:24 | A+ | HSTS, CAA, wildcard trust (Low), BREACH (Medium) |
| `pve.tail35e118.ts.net:443` | 14:15:26–14:16:25 | A+ | obsolete CBC suites, LUCKY13, HSTS (Low), BREACH (Medium) |
| `pve.tail35e118.ts.net:8006` | 14:16:27–14:17:30 | M | certificate name mismatch, no revocation info (High), chain incomplete (Critical), 730-day lifespan, BREACH (Medium), CBC suites, LUCKY13, serial length, HSTS (Low) |

- **Aborted run**: a first run 14:11:51–14:12:16 +07 was stopped by an accidental Ctrl-C (not a stop condition); its partial files were set aside and not used, and the full run above followed.
- The Caddy wildcard certificate's "trust via wildcard" (Low) is by design (CLAUDE.md: one wildcard certificate, never per-name certificates, because of CT logs).

## Proposals for the owner

Owner decision 2026-12-11 (part 50b): [B-95](../cis-ig1-assessment.md#prioritized-backlog) created as proposed; the crypto-inventory and R-001 notes below are not yet made.

- **B-95** (TS-1, TS-3): a `header` block in the Caddy wildcard site: `Strict-Transport-Security "max-age=31536000"`, `X-Content-Type-Options nosniff`, `X-Frame-Options SAMEORIGIN` unless an app needs framing (check Homepage and Grafana); apps that set their own headers keep them.
- **Crypto inventory** (TS-4): add tailscaled's TLS 1.2 CBC-SHA1 suites and the extra hybrid groups to the pve row, with this report as the source.
- **R-001 note** (TS-5): the 8006 fallback's certificate names do not match the tailnet name; the asset field still refers to the tailnet IP as a placeholder.

## Engagement (rules of engagement section 8)

| | |
|---|---|
| Targets | `status.ixphat.xyz` and `grafana.ixphat.xyz` pinned to CT 115 (192.168.1.15) with `--ip` (no A-record lookup; testssl still looked up CAA, TS-7); `pve.tail35e118.ts.net` port 443 (`tailscale serve`) and port 8006 (pveproxy) |
| Techniques | [Rules of engagement](../security/rules-of-engagement.md) section 3, TLS scan: testssl.sh 3.2.5 as pinned in [method.md](method.md#pinned-host-tools), default checks, one target at a time, no `--parallel` or `--mass`, 10 s connect and OpenSSL timeouts |
| Not targeted | CT 113, 114, 119 (B-84 watch until 2026-12-12 20:02); traffic to .15 passes CT 113's subnet route like the owner's normal browsing |
| Window | 2026-12-06, 14:11:51–14:12:16 +07 (aborted run) and 14:13:23–14:17:30 +07 (full run), actual run times recorded instead of a planned window by owner decision; owner at the keyboard; outside the no-touch windows and scheduled jobs (rules of engagement section 4) |
| Stop conditions | Rules of engagement section 5. None occurred |
| Rollback | None needed (no state change); a service that stops answering: rules of engagement section 6 |
| Raw output | `~/audit-out/2026-12-06/` on the ExpertBook, deleted once the owner accepts this report |

Sign-off: Phat (owner), entered by the agent on the owner's one-time written instruction in chat. Date and time 2026-12-06 14:04 +07

Amendment 2026-12-06, after the scans, by the agent on the owner's instruction: at sign-off the Window row was a placeholder (no planned window, a deviation from rules of engagement section 8); the owner chose to record the actual run times instead. Window, Stop conditions ("None occurred") and Raw output (date folder) were filled in after the scans, and Targets was reworded for TS-7 (it said "no DNS query"); the other rows are as signed.
