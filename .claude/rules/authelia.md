---
paths:
  - "ansible/roles/authelia/**"
  - "terraform/authelia.tf"
---

# Authelia CT 118 (auth.ixphat.xyz, LAN/tailnet only)

Human doc: [ADR-010](../../docs/decisions/ADR-010-authelia-not-authentik.md), [incident-response](../../docs/incident-response.md), [inventory](../../docs/inventories/asset-inventory.md)

- Apt package, key pinned by sha256, version via /etc/apt/preferences.d (update: bump `authelia_version`, run update.yml).
- Own config /etc/authelia/homelab.yml via a unit drop-in (package sandbox kept, ProtectSystem=strict added); /etc/authelia root:authelia read-only (package tmpfiles masked); secrets in /etc/authelia/secrets (0440, `*_FILE` env), all from vault.
- File backend, single user phat (group admins, argon2id hash in vault), password reset off, notifier filesystem (`cat /var/lib/authelia/notification.txt` for 2FA registration codes); regulation per user only (tailnet = .13, R-006).
- Caddy → Authelia is TLS: self-signed cert made on CT 118, Caddy trusts only that cert (`backend_cert` in `caddy_proxies`, no skip-verify), so services.yml runs Authelia before Caddy.
- `auth: true` sites get Caddy forward_auth (two_factor, group admins); their `probe:` path is bypassed only for CT 116/117 (GET/HEAD, exact path). Caddy strips the `authelia_session` cookie from every upstream and closes idle connections to Authelia after 5 s (Authelia's read timeout is 6 s, else 408 noise).
- Break-glass: `-e authelia_forward_auth=false` on services.yml --limit caddy removes every forward_auth and the `shell: true` sites (`term`, `admin`, `hermes`, `n8n`; ADR-027 A11, ADR-028 A18, ADR-015); every reader uses `| bool`: -e passes a string; docs/incident-response.md, tested E-223.
- Passkeys lost: password + one-time code registers a new one, no TOTP and no run (docs/incident-response.md).
- Session: 1 h idle, 12 h max, no remember-me (owner's choice 2026-12-28, ADR-027 A16). The 12 h is renewed while in use; the hard limit is `authelia-restart.timer`, 05:00 daily (alert AutheliaRestartMissed). OIDC logins do not check the idle time. OIDC consent once per app (1y).
- OIDC clients (`authelia_oidc_clients`, policy admins_2fa, PKCE S256 unless `pkce: false`): Grafana, immich-family, immich-camellia, ezbookkeeping, seafile (no PKCE: Seahub cannot send it). Signing key made on CT 118 (/etc/authelia/oidc.key, vzdump only); HMAC secret and client digests from vault, read via the template filter (`X_AUTHELIA_CONFIG_FILTERS=template`).
- `authelia_passkey_only` (group_vars, ADR-027 A7): one switch, TOTP off for every site and `admin` and `hermes` on. Turn it only in one `--limit caddy,adguard,authelia,monitoring,gatus,docker` run. tests/render.yml renders both positions.
- 9091 only from Caddy, metrics 9959 only from CT 116. DB backup = vzdump only (lost DB = re-enrol 2FA; restore needs `storage_key`).
