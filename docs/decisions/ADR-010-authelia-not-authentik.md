# ADR-010: Authelia, not Authentik, for SSO

- Status: superseded by [ADR-033](ADR-033-authentik-trial.md) (owner, 2026-12-26): authentik runs next to Authelia, for Grafana only, for 14 days. Authelia stays for every other app. None of the reasons under "Revisit when" was met; ADR-033 names the real ones. Was: accepted (owner and advisor, 2026-11-23). Records a choice made when Authelia was built (B-17b, E-063); nothing changes
- Date: 2026-11-23
- Related: CT 118 (`roles/authelia`), B-17b, E-063, E-066, E-068, E-110, R-023, CIS 5.4, 6.3, 6.5

## Context

- One user (the owner) signs in to every app; the household uses none of them.
- What the lab needs from an identity provider: forward-auth for apps without their own login (Caddy `forward_auth`, `auth: true` in `caddy_proxies`) and OIDC for apps that have one (Grafana, both Immich instances, ezBookkeeping), each with two factors.
- One pve host with 24 GB RAM runs every service, Immich's two instances and their ML containers included.
- Everything else here is configuration as code: reviewed as a git diff, applied with `--check --diff` first (ADR-002, portfolio goal).

## Options

| | Authelia | Authentik |
|---|---|---|
| Parts | One Go binary (Debian package, pinned) | Server + worker + PostgreSQL (Redis too in older releases) |
| Memory | Tens of MB | Vendor minimum 2 GB RAM, 2 CPU cores for the stack |
| Config | One YAML file + secret files, rendered by Ansible (`roles/authelia/templates/configuration.yml.j2`), every change a reviewable diff | Mostly in its database via the admin UI; blueprints (YAML) exist but the running state lives in PostgreSQL |
| Backup of state | Small SQLite DB (2FA devices, consent), vzdump | PostgreSQL dump + media |
| Features | Forward-auth, OIDC provider, TOTP/WebAuthn, file or LDAP user backend | All of that plus SAML, LDAP/RADIUS outposts, enrollment and recovery flows, multi-tenant UI |

## Decision

**Authelia.** It covers both needs (forward-auth and OIDC with two factors), costs tens of MB instead of about 2 GB, and its whole config is in git where a change is reviewed as a diff. Authentik's extra features (SAML, LDAP outposts, self-service enrollment, user management in a UI) serve many users; this lab has one.

## Consequences

- Users live in `users.yml`, rendered from ansible-vault; password reset in the portal is off, so a password change is a vault edit and a `--limit authelia` run (done this way in E-110).
- No admin UI: every setting is a commit. The audit trail is git history plus the evidence log.
- File backend and SQLite tie Authelia to one instance; fine for one user, not for high availability.

## Revisit when

- A second real user needs their own account, groups or self-service password reset;
- An app needs SAML or LDAP that Authelia can't provide;
- Authelia stops shipping security fixes for the pinned major version.

## Alternatives also considered (2026-11-27)

| Option | What it is | Why not here |
|---|---|---|
| Keycloak | Full IAM server (Java) | Needs GB-level RAM; config lives in its database, so it is hard to keep as code |
| Ory Kratos | Headless identity API | No login UI and no forward-auth on its own; needs Oathkeeper and Hydra next to it |
| SuperTokens | Auth SDK for apps you write | Not SSO in front of existing apps like Immich or Grafana |
| Zitadel | Go identity server with OIDC, SAML and passkeys | Needs Postgres, built for multi-tenant use, and forward-auth to Caddy needs a helper |

Decision unchanged: Authelia. Caddy's forward_auth works with it natively, its file config is managed by Ansible, and it is small.

## Update 2026-12-05 (part 42 comment audit, E-172): app login through Authelia OIDC, password login break-glass

Moved here from a code comment in `roles/ezbookkeeping/defaults/main.yml`. ezBookkeeping and both Immich instances (B-17b) log in through Authelia OIDC. ezBookkeeping matches the account by username (phat) and asks its own password once, at the first OIDC login, to link it; Immich's daily account was linked by hand. Their password login stays off and is break-glass only: rerun the app's role with `-e ezbookkeeping_password_login=true` or `-e immich_password_login=true`. Grafana differs: its break-glass is the local `admin` account (Vaultwarden).
