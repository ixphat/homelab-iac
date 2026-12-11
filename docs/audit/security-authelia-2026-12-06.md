# Security audit: Authelia role (2026-12-06)

First run of the [audit method](method.md) (ADR-018), a dry run of layers 2 and 3 only, to measure cost and quality before a full round.

| | |
|---|---|
| Scope | `ansible/roles/authelia` (10 files, 391 lines incl. two image files), plus what it depends on: the Caddyfile, `caddy_proxies` and `caddy_auth_sources`, the CT 118 firewall rules, the Authelia alert rules. Out of scope: the apps behind Authelia, the live host |
| Layers run | L2 and L3. L1 none (no host commands this round), L4 none |
| Baseline | HEAD `feae2b7`, CI run 47610426434 green; benchmark OWASP ASVS 5.0 (authentication, session, OAuth/OIDC chapters) |
| Method | [method.md](method.md); rules of engagement not needed (no active test) |
| Cost | Review by the main agent: about 25,000 tokens of reading, about 10,000 of them wasted on two binary image files printed by mistake (next time: list file types first, skip binaries). Disprove pass: one read-only subagent with the draft `disprover` prompt (Read, Grep, Glob), 104,890 tokens, 16 tool calls, 81 s, 15 files read |
| Result | 7 candidates: 1 confirmed, 5 disproved, 1 unverified |

## Findings (confirmed)

| ID | Sev | Position | File:line | Finding | Impact | Fix | CIS / CSF / ISO | Proposal |
|---|---|---|---|---|---|---|---|---|
| S-1 | Low | P2, P3 | `roles/authelia/templates/users.yml.j2:3`; `roles/authelia/templates/configuration.yml.j2:59-64`; `roles/caddy/templates/Caddyfile.j2:36-38` | The only username is public, and regulation is per user (5 failures in 15 min, 1 h ban). `auth.*` still answers the tailnet (.13), CT 116, CT 117 and VM 120, so any tailnet device or a compromised guest can keep the owner banned, again every hour. A-28 shuts out only LAN (P1) devices; no R- row covers the rest | Availability only: no login to `home`, `adguard` or the OIDC apps (Grafana, Immich, ezBookkeeping) while banned. AuthFailures and AuthBanned alert (`roles/monitoring/files/rules.yml:99-121`); the break-glass ([incident response](../incident-response.md)) reopens `home` and `adguard` (forward_auth off), Immich and ezBookkeeping (password-login flags) and Grafana (local `admin`); pve and Vaultwarden are not behind Authelia | Accept with the existing controls, or shorten `ban_time` | 4.1 / PR.PS-01 / 8.9 (closest IG1 safeguard, via the CIS links in the CSF profile and the SoA) | R-057, accept (owner decides) |

## Unverified

| ID | Claim | Why not confirmed | What would confirm it |
|---|---|---|---|
| S-5 | The uptime-probe bypass rules (`configuration.yml.j2:38-43`) trust a spoofable X-Forwarded-For | The disprover found the defence in the repo: Caddy has no `trusted_proxies` (`Caddyfile.j2:2-8`), so forward_auth should replace the client's header with the real address (Caddy's documented default), and 9091 accepts only Caddy (`inventory.yml:50`). Kept here, not under Disproved, because the method counts only what the repo shows; the header handling is live behaviour | An L4 test under the RoE: from a tailnet device, request an auth site's probe path with `X-Forwarded-For` set to CT 116's address; expect a redirect to the login, not 200 |

Side points the disprover could not settle from the repo: whether Immich's server checks `state` and the PKCE verifier (S-3), whether Authelia asks for consent again when a client's scopes change (S-4), the live nftables rules on CT 118 (S-6).

## Disproved

| ID | Claim | Disproved by |
|---|---|---|
| S-2 | The OIDC signing key (RSA-2048, `roles/authelia/tasks/main.yml:96-101`) has no rotation; a leaked key forges ID tokens | Every client is confidential (`client_secret_basic`) and uses the code flow only, so apps take ID tokens straight from Authelia over TLS; a forged token needs a second fault on that channel. The vzdump copy is root-only on pve. Left as hygiene: no rotation step for this key in [self-signed-certs.md](../runbooks/self-signed-certs.md) |
| S-3 | `app.immich:///oauth-callback` can be claimed by another phone app that steals the code | Both Immich clients are confidential and need PKCE S256 (`configuration.yml.j2:88-99`): a stolen code cannot be redeemed without the client secret and the verifier. Needs a malicious app on the owner's phone |
| S-4 | Consent is remembered for 1 year (`configuration.yml.j2:90`) | Owner's documented choice (`.claude/rules/authelia.md`); client scopes are fixed in the repo, one user |
| S-6 | Authelia listens on 0.0.0.0, only nftables restricts it | The firewall role drops by default, checks the rules with `nft -c` and opens 9091 only to .15 and 9959 only to .16 (`inventory.yml:49-51`); a failed firewall is a second fault |
| S-7 | App sessions outlive the Authelia session or a disabled user (Med) | Already [R-050](../risk-register.md#r-050), accepted, residual 3 (Low); revoking app sessions is a step in the lost-admin-PC playbook. Gap: R-050's Asset line names ezBookkeeping and Immich but not Grafana |

## Evidence

- Files read by the agent: the whole role, `Caddyfile.j2:1-70`, `caddy_proxies` in `group_vars/all/main.yml`, `inventory.yml` CT 118 rules, Authelia rules in `roles/monitoring/files/rules.yml`, `docs/inventories/crypto-inventory.md`, `docs/risk-register.md` R-050.
- Disprover: draft prompt of `.claude/agents/disprover.md`, run as a read-only subagent because the agent file was not yet written; its verdict lines are summarised above with its `file:line` evidence.
- No host contact, no scanner run, no secret or vault file read.
- This round (ADR-018, skill, disprover, rules of engagement, this report) gets its evidence entry after the push, with the commits and CI run.

## Proposals for the owner

- **R-057** (S-1): accept tailnet and guest lockout of the only user; controls AuthBanned alert, `authelia storage bans` to lift, break-glass; review with the register.
- R-050 text: add Grafana to the Asset line (doc fix, no new ID).
- S-5: the L4 header test above, at the first L4 engagement.
- Optional **B-91**: a rotation step for the OIDC signing key in [self-signed-certs.md](../runbooks/self-signed-certs.md) (hygiene from S-2).

Owner decisions 2026-12-06 (part 48), all approved and created:

- S-1: [R-057](../risk-register.md#r-057), accepted and signed, review 2027-02-15.
- S-7: Grafana added to [R-050](../risk-register.md#r-050)'s Asset line as a dated update.
- S-2: [B-91](../cis-ig1-assessment.md#prioritized-backlog), Low, hygiene.
- S-5: listed as the first L4 test candidate in [method.md](method.md#l4-test-candidates); stays Unverified until that owner-run test.

## Dry-run notes

- Quality: the disprover rejected 5 of 7 candidates with line-level reasons, including one already-registered risk (S-7) and one control the reviewer had not opened (S-6, firewall role), and lowered S-7 from Med. It marked S-5 disproved on a vendor default; the `reviewer` pass moved it to Unverified, because the method counts only what the repo shows. Candidates were written before all defending files were read; reading Caddy, firewall and alert rules first would have dropped S-5 and S-6 before the disprove pass.
- Cost: about 130,000 tokens for one role of 391 lines, most of it in the disprove pass; a full-repo round should split by area and batch candidates per area.
