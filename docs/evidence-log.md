# Evidence log

Dated evidence for the [CIS IG1 self-assessment](cis-ig1-assessment.md) and the [risk register](risk-register.md), for anything that can't be shown by a file or commit in this repo.

Rules: no secrets, QR codes, recovery codes, account names or e-mail addresses. "Owner-observed" means the owner checked it in the UI and reported the result. Command output is quoted only after removing anything identifying.

| ID | Date | Safeguard / risk | Check | Method | Result |
|---|---|---|---|---|---|
| E-001 | 2026-11-15 | 6.5 | Proxmox 2FA, admin user (pam realm) | `pvesh get /access/tfa` on pve | TOTP (created 2026-11-13) + recovery keys (2026-11-15) |
| E-002 | 2026-11-15 | 6.5 | Proxmox 2FA, root@pam | `pvesh get /access/tfa` on pve; owner logged in again with TOTP | TOTP + recovery keys (both 2026-11-15); TOTP login works |
| E-003 | 2026-11-15 | 6.5 | Proxmox recovery keys stored offline | Owner-observed | Yes, on paper, not in Vaultwarden |
| E-004 | 2026-11-15 | 6.5 | Vaultwarden account two-step login | Owner-observed (Settings → Security → Two-step login) | Authenticator app (TOTP) only; recovery code on paper, not in Vaultwarden |
| E-005 | 2026-11-15 | 6.5, R-023 | Vaultwarden `/admin` page | Repo: `roles/vaultwarden` asserts the token is an argon2 hash; Caddy is the only path (DOCKER-USER) | No MFA available in Vaultwarden; compensating controls in R-023 |
| E-006 | 2026-11-15 | 6.4 | Tailscale identity provider | Owner-observed | Logs in with GitHub (see E-007) |
| E-007 | 2026-11-15 | 6.4, 6.5 | GitHub 2FA (repo, CI, Tailscale login) | Owner-observed (Settings → Password and authentication) | On: passkey + TOTP |
| E-008 | 2026-11-15 | 6.5 | Cloudflare 2FA (DNS, cert challenges) | Owner-observed (My Profile → Authentication) | On: TOTP + passkey |
| E-009 | 2026-11-15 | 2.2, 4.3, 4.5, 5.4, 7.3, 9.1, 10.1–10.3 | ExpertBook (Windows) baseline | `scripts/pc-evidence.ps1`, output in [evidence/pc-expertbook-2026-11-15.txt](evidence/pc-expertbook-2026-11-15.txt). Owner turned AutoPlay off and set sleep on AC to 15 min before the second run | Defender, firewall, updates, browsers current; locks after 5 min; AutoPlay off; daily account is local admin (R-024); BitLocker off (R-017) |
