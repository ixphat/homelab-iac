# ADR-030: Pocket ID next to Authelia, a 14-day trial with Grafana only

- Status: **rejected before the install** (owner, 2026-12-26). The owner also wants a place to practise IAM, and Pocket ID has too few parts for that: [ADR-033](ADR-033-authentik-trial.md) tries authentik instead. Nothing was installed on a host. The code is gone from main; the runbook link below shows its last version. Was: proposed (round part 93, 2026-12-24); the trial ends by 2027-01-10
- Date: 2026-12-24
- Related: ADR-009, ADR-010, B-129, R-023, R-050, R-077, CIS 2.2, 4.4, 7.4; [runbook](https://github.com/ixphat/homelab-iac/blob/837a1f1/docs/runbooks/pocket-id.md)

## Context

- Authelia (CT 118, ADR-010) does OIDC for Grafana, Immich, ezBookkeeping and Seafile, and forward auth for five sites. It works, but it has no page that shows and ends sessions.
- The owner likes Pocket ID's pages and may later replace Authelia with Pocket ID plus a forward-auth helper. This trial answers only: does the owner like it, and is it safe and easy enough to run?
- Pocket ID is one Go program with SQLite. v3.0.0 came out on 2026-12-10, v3.4.0 on 2026-12-24 08:12 UTC. The project published 18 advisories in 2026, one critical and six high. The two that matter most here: CVE-2026-115770 (faked verified email, fixed in 2.12.0) and CVE-2026-62662 (tokens for any audience, fixed in 2.10.0).

## Options

| | Restyle Authelia | Local throwaway or the public demo | This trial |
|---|---|---|---|
| Shows the pages and session control | No | Yes | Yes |
| Shows daily use and upkeep | Yes | No | Yes |
| New risk | None | None | A second login system (R-077) |

The owner tried the demo first and then chose the trial.

## Decision

| # | Decision | Reason |
|---|---|---|
| 1 | Own unprivileged LXC, CT 123, 192.168.1.23, `id.ixphat.xyz`, 512 MB, LAN and tailnet only behind Caddy | On VM 120 a hole in it would sit next to Vaultwarden and the B2 key |
| 2 | Release binary, pinned by SHA-256. A release is at least 3 days old when it is installed (ADR-009), so 3.4.0 not before 2026-12-27 15:12 Bangkok | GitHub's build attestation of the 3.4.0 binary was verified on 2026-12-24: the project's `release.yml` on its main branch, on a self-hosted runner |
| 3 | Settings only from Ansible (`UI_CONFIG_DISABLED`). User, group, client, passkeys and audit log live only in the database | One client does not justify the OpenTofu provider: it needs a standing admin key and writes the client secret into our state |
| 4 | Ansible creates the first admin from inside CT 123, before Caddy has the route. `roles/caddy` adds the route only after CT 123 says that `/setup` is closed | The first caller of `/setup` becomes admin |
| 5 | One switch, `monitoring_grafana_idp`, picks Grafana's login provider. The local Grafana admin stays the break-glass (R-023) | Grafana takes one generic OAuth provider at a time |
| 6 | A second Grafana user, `phat@id.ixphat.xyz`, built from the username. No email scope, no match by email | Grafana refuses a new user whose login or email exists; matching by email would trust the claim that CVE-2026-115770 faked |
| 7 | Egress: Pocket ID opens no connection. Only apt, root (the GitHub download), DNS and the log shipper get out | It needs none; analytics, version check, icon and passkey-name downloads are off |
| 8 | No Discord alert for a Grafana login during the trial | Owner's choice. **Login alerts come first if Pocket ID stays or a second app moves to it** |

## End of the trial

14 days after the install, so by 2027-01-10 when it is installed on 2026-12-27 (B-129). A later install moves the date in B-129 and R-077. **Without a decision by then, the default is: Grafana back to Authelia and CT 123 deleted.**

Keep only if all five hold: the owner likes it in daily use; both passkeys work on the owner's devices; the switch works in both directions; the one-time login code works; updates need at most one short run a week.

## Consequences

- One more system to update. Pocket ID made five releases in the two weeks before this ADR.
- The weekly image scan reads container images only, so it does not see this binary. The owner watches the project's advisories on GitHub during the trial.
- Caddy to CT 123 is plain HTTP on pve's bridge, as for most apps. TLS as with Authelia comes if Pocket ID stays.
- "Sign out everywhere" in Pocket ID may leave a Grafana session open, at most 7 days (B-39). Tested on install day.
- The database has no way back to an older version; `update.yml` takes a snapshot first.

## Rollback

The [runbook](https://github.com/ixphat/homelab-iac/blob/837a1f1/docs/runbooks/pocket-id.md#delete-everything) lists the steps.

Sources, read 2026-12-24: [releases](https://github.com/pocket-id/pocket-id/releases), [advisories](https://github.com/pocket-id/pocket-id/security/advisories), the source of v3.4.0 and of Grafana v13.3.1 (`user_sync.go`, `generic_oauth.go`).
