# Evidence log

Dated evidence for the [CIS IG1 self-assessment](cis-ig1-assessment.md) and the [risk register](risk-register.md), for anything that can't be shown by a file or commit in this repo.

Rules: no secrets, QR codes, recovery codes, account names or e-mail addresses. "Owner-observed" means the owner checked it in the UI and reported the result. Command output is quoted only after removing anything identifying.

| ID | Date | Safeguard / risk | Check | Method | Result |
|---|---|---|---|---|---|
| E-001 | 2026-11-15 | 6.5 | Proxmox 2FA, admin user (pam realm) | `pvesh get /access/tfa` on pve | TOTP (created 2026-11-13) + recovery keys (2026-11-15) |
| E-002 | 2026-11-15 | 6.5 | Proxmox 2FA, root@pam | `pvesh get /access/tfa` on pve; owner logged in again with TOTP | TOTP + recovery keys (both 2026-11-15); TOTP login works |
| E-003 | 2026-11-15 | 6.5 | Proxmox recovery keys stored offline | Owner-observed | Yes, on paper, not in Vaultwarden |
| E-004 | 2026-11-15 | 6.5 | Vaultwarden account two-step login | Owner-observed (Settings → Security → Two-step login) | Authenticator app (TOTP) only; recovery code on paper, not in Vaultwarden |
| E-005 | 2026-11-15 | 6.5, R-023 | Vaultwarden `/admin` page | Repo: `roles/vaultwarden` asserts the token is an argon2 hash; Caddy is the only path (DOCKER-USER) | No MFA available in Vaultwarden; compensating controls in R-023. Since 2026-11-15 the page is off by default (E-014) |
| E-006 | 2026-11-15 | 6.4 | Tailscale identity provider | Owner-observed | Logs in with GitHub (see E-007) |
| E-007 | 2026-11-15 | 6.4, 6.5 | GitHub 2FA (repo, CI, Tailscale login) | Owner-observed (Settings → Password and authentication) | On: passkey + TOTP |
| E-008 | 2026-11-15 | 6.5 | Cloudflare 2FA (DNS, cert challenges) | Owner-observed (My Profile → Authentication) | On: TOTP + passkey |
| E-009 | 2026-11-15 | 2.2, 4.3, 4.5, 5.4, 7.3, 9.1, 10.1–10.3 | ExpertBook (Windows) baseline | `scripts/pc-evidence.ps1`, output in [evidence/pc-expertbook-2026-11-15.txt](evidence/pc-expertbook-2026-11-15.txt). Owner turned AutoPlay off and set sleep on AC to 15 min before the second run | Defender, firewall, updates, browsers current; locks after 5 min; AutoPlay off; daily account is local admin (R-024); BitLocker off (R-017) |
| E-010 | 2026-11-15 | 4.2, 6.3, 12.1, R-025 | Router (ISP fiber ONT, Skyworth GN542VF) settings | Read-only review of the admin UI via browser, owner logged in; nothing changed | Firmware V2.1.0.20 compiled 2022-03-24, ISP-managed (TR-069); remote web access off; UPnP off; port forwards empty; DMZ off; admin UI HTTP only; WPS and Wi-Fi mode not shown to this account; login page shows the device serial without login |
| E-011 | 2026-11-15 | 4.7, R-026 | Router admin password | Owner-observed | Owner changed it, but the saved value did not work (likely truncated by the form) and the owner was locked out. ISP asked to reset it; owner will keep the default afterwards (R-026) |
| E-012 | 2026-11-15 | 7.1 | Health checks run in `--check` | Owner ran `update.yml --check --diff`; output reviewed | All guests healthy, 0 failed. New CT 116 check: 5 services active, Prometheus/Alertmanager/Grafana ready. Tailscale check now runs in check mode (ok, was skipped); Pi-hole DNS check given the same fix after this run |
| E-013 | 2026-11-15 | 7.3 | Automatic security updates on pve | `host.yml` real run changed=5, failed=0; `apt-config dump` on pve: Origins-Pattern cleared, then only `origin=Debian,codename=${distro_codename}-security,label=Debian-Security`; `Automatic-Reboot "false"`; `apt-daily-upgrade.timer` active (asserted by `host.yml`, checked daily by `homelab-check`); healthchecks.io check `apt-daily-upgrade` created | Debian security only, no PVE repo, no reboot; missed run alerts via healthchecks.io (email + ntfy) |
| E-014 | 2026-11-15 | 6.5, R-023 | Vaultwarden `/admin` off by default | Owner sent wrong tokens from the ExpertBook: Vaultwarden logged `192.168.1.50` (LAN, DHCP pool) and `192.168.1.13` (Tailscale), so an IP allowlist can't single out the PC. `ADMIN_TOKEN` then removed (`vaultwarden_admin_enabled: false`), real run changed=2, failed=0; `grep -c ADMIN_TOKEN vaultwarden.env` = 0, container restarted 08:14 UTC; `/admin` opened from the phone (Tailscale off) | Page shows "The admin panel is disabled"; vault login unaffected |
| E-015 | 2026-11-15 | 17.1–17.3 | Incident response written | Repo: [incident-response.md](incident-response.md) | Owner role, contact list, process, playbooks for Vaultwarden compromise, lost ExpertBook, guest restore |
