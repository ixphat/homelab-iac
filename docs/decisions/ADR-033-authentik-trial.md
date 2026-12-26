# ADR-033: authentik next to Authelia, a 14-day trial with Grafana only

- Status: accepted (owner, 2026-12-27, before the build); proposed in round part 99, 2026-12-26. The trial ends 14 days after Grafana switches, with keep or delete (B-135)
- Date: 2026-12-26
- Related: replaces [ADR-010](ADR-010-authelia-not-authentik.md); ADR-009, ADR-028, ADR-030, B-135, R-023, R-050, R-080; CIS 5.3, 5.4, 6.1, 6.2, 6.8; [runbook](../runbooks/authentik.md)

## Context

- ADR-010 chose Authelia and names three reasons to look again: a second real user, an app that needs SAML or LDAP, or no more security fixes. **None of the three has happened.** This decision has other reasons, and they are the owner's: a login that is nicer to use every day, and a real place to practise identity and access management (joiner, mover, leaver, access review).
- ADR-010's facts still hold. authentik needs about 2 GB of memory where Authelia needs tens of MB, and most of its state is in PostgreSQL, not in git.
- ADR-030 (Pocket ID) had the first goal only. It was never installed.

## Decision

| # | Decision | Reason |
|---|---|---|
| 1 | Own VM 123, 192.168.1.23, 3 GB memory, 2 cores, Docker with the vendor's image, pinned by digest | On VM 120 a hole in it would sit next to Vaultwarden. The roles of VM 122 are used again |
| 2 | `iam.ixphat.xyz`, LAN and tailnet only, behind Caddy, with its own login page | A login server behind another login server cannot be judged |
| 3 | No Docker socket, no outposts, no email, no route out of the containers | The trial needs none of them. The socket is root on the VM |
| 4 | Only Caddy reaches port 9000, from the first start on. The first start runs without the web server until the setup page is off, so nobody can become the first admin | authentik's setup page belongs to whoever opens it first |
| 5 | First install 2026.11.0, then the update to 2026.11.1 by hand. Caddy gets the site only when 2026.11.1 runs | One update must be practised. 2026.11.1 renews Python, Go and the base image, so nobody else may reach the older one |
| 6 | Settings are a blueprint in this repo, applied by Ansible. People are made, moved and closed in the web page | Settings are reviewed as a diff. People are the exercise |
| 7 | Two layers of access: a person is in one department, and one table in `group_vars` gives each department its role per app | A new app or role is one line, and the access review reads one table |
| 8 | Passkeys only. No password exists for anyone, and the vendor's password login and setup flows are left out | A password would be the weak way in |
| 9 | A new person, and the owner after losing both passkeys, gets a one-time link. The page behind it refuses everyone without a valid link | [Lost passkeys](../runbooks/authentik.md#both-passkeys-are-lost) |
| 10 | One switch, `monitoring_grafana_idp`, picks Grafana's login. Grafana's local admin stays the break-glass (R-023) | Grafana takes one generic login provider at a time |
| 11 | In Grafana, authentik's users are new users, named `<name>@iam.ixphat.xyz`. Never matched by email | Grafana refuses a new user with a known login or email, and matching by email trusts a claim |
| 12 | Discord hears of every login, every change to a person and every changed setting from the first day on. Making a one-time link sends nothing, using it does | Condition from ADR-030, kept |
| 13 | No automatic updates. Renovate says when there is one, the owner installs it after a fresh backup | A login server that breaks at night locks the owner out |

## End of the trial

14 days after Grafana switches; the date is written into B-135 and R-080 on that day. **No decision by then means delete**: Grafana back to Authelia and VM 123 removed.

Keep only if all four hold: Grafana opens with one passkey step; a restore from a backup worked; one update worked; the staff exercise is done with evidence.

**If authentik is kept, an off-site copy of its database is a condition**, together with its own decision on which app moves next.

## Consequences

- One more system to update, and 3 GB of pve's memory.
- **When authentik is down, Grafana logs its users out** within about 5 minutes. Grafana asks authentik for a new token every 5 minutes; that is also what ends the session of someone who left. The way in is the [break-glass](../runbooks/authentik.md#authentik-is-down).
- **A new department does not reach an open Grafana session.** The order for a mover is: close the account, change the department, open it again.
- **Not every failed login leaves a trace.** An unknown passkey writes no log line, so it sends no message. A wrong name and a closed account do.
- **Accepted for the 14 days: if the whole server is lost, the staff, the passkeys and the history are lost.** Backups are on the same machine. The settings come back from this repo.
- Two login servers run side by side. Authelia still guards every other app.
- On VM 123 Docker loads the port rules itself before it starts a container, also after a reboot. When they do not load, Docker does not start. On VM 120 and VM 122 they load a moment after the containers.
- Caddy to VM 123 is plain HTTP on pve's bridge, as for most apps.

## Alternatives

- **Stay with Authelia and restyle its page**: simpler and safer, and enough for one user. It gives no place to practise joiner, mover and leaver.
- **Pocket ID** (ADR-030): small and nice to use, but with fewer parts to practise with: no login flows, policies or settings as files.
- **Keycloak**: the common name in job adverts, with the same memory need. Its settings are harder to keep in git.

## Rollback

`-e monitoring_grafana_idp=authelia` puts Grafana back in one run. "Delete everything" in the [runbook](../runbooks/authentik.md#delete-everything) removes the rest.
