# Incident response (homelab)

Covers CIS 17.1–17.3. Risks and their accepted gaps are in the [risk register](risk-register.md); backup scope and restore methods in the [backup policy](backup-policy.md). Reviewed with the risk register (next 2027-02-15).

## 17.1 Who handles incidents

- **Owner and only handler**: me (no backup person, see R-012). I decide, act and write it down.
- **Hands at home**: a family member may power-cycle pve and report the LED code or screen when I ask, using the [home-helper card](runbooks/home-helper.md); no credentials, no decisions (R-036).
- **If I'm unreachable**: nothing is internet-facing (E-010) and the guests keep running. Every app has a single user (the owner); the household only uses Pi-hole DNS.

## 17.2 Contacts

No personal data here; account details are in Vaultwarden.

| Who | When | How |
|---|---|---|
| Alerts to me | Any alert | Discord (PVE, Alertmanager, daily checks), email + ntfy (healthchecks.io dead man's switch) |
| Cloudflare | DNS or API token misuse | dash.cloudflare.com → support; revoke the token there |
| Tailscale | Unknown device or login on the tailnet | login.tailscale.com admin console; support form |
| GitHub | Repo, CI or login misuse | github.com/settings/security-log; support form |
| ISP | Router or line compromise (R-025, R-026) | Support hotline from the contract |
| Bank | ezBookkeeping data leaked or account misuse | Hotline on the card |

## 17.3 Process

1. **Detect**: an alert, a log entry or something odd. Write the time and what I saw.
2. **Contain**: stop the affected guest or service, or remove its `caddy_proxies` entry. Before changing anything, take a snapshot (`qm snapshot` / `pct snapshot`) so the evidence stays.
3. **Eradicate**: rotate what may be exposed (ansible-vault values, tokens, SSH keys in `phat_ssh_keys`), then rebuild from code (OpenTofu + Ansible).
4. **Recover**: restore data per the [backup policy](backup-policy.md) and run `update.yml` health checks.
5. **Learn**: add or change the risk in the [risk register](risk-register.md); add an evidence entry if a control changed.

## Incidents

| ID | Date | Title |
|---|---|---|
| [INC-001](incidents/INC-001-vault-password-loss.md) | 2026-11-15 | Ansible vault password lost (first real use of this process) |
| [INC-002](incidents/INC-002-immich-db-passwords-in-chat.md) | 2026-11-16 | Immich DB passwords pasted into an AI chat, rotated the same day |

## Playbooks

### Vaultwarden compromise (suspected login, token or data misuse)

1. Contain: stop the container (`sudo docker stop vaultwarden` on VM 120) after a disk-only `qm snapshot 120`.
2. Rotate the server key: delete `/opt/vaultwarden/data/rsa_key*` (logs everyone out, R-017).
3. Change the `/admin` token (new argon2 hash in vault) and the master password; rotate the account encryption key in the web vault.
4. Change the passwords of every important login stored in the vault, starting with email, bank, GitHub, Cloudflare.
5. If items were deleted: restore the newest good `/opt/backups/vaultwarden/<date>` ([backup policy](backup-policy.md), restore test method).

### Authelia down or locked out (break-glass)

Every site with `auth: true` in `caddy_proxies` answers only after an Authelia login, so if Authelia (CT 118) is down, broken or bans you, those sites are locked. pve (tailnet GUI and SSH), Gatus and Vaultwarden's vault are not behind Authelia and keep working.

1. Check first: status.ixphat.xyz (`auth` and `authelia` rows); on CT 118 `systemctl status authelia` and `journalctl -u authelia -n 50`. A ban lifts by itself after 1 h, or now with `authelia storage bans` on CT 118.
2. Unlock: in Fedora WSL, from `ansible/`, run `services.yml --limit caddy` with `-e authelia_forward_auth=false` (`--check --diff` first; the diff must only remove the `import authelia` lines). The apps then answer with only their own logins. Tested 2026-11-16 (E-038): Homepage answered with its own sign-in page, and the normal run restored the Authelia check.
   Immich is not behind forward_auth but logs in through Authelia (OIDC). Once password login is off: `services.yml --limit docker` with `-e immich_password_login=true` turns it back on for both instances (recreates their containers). `immich-admin enable-password-login` does not help: Immich reads its settings only from the config file
   ezBookkeeping also logs in through Authelia (OIDC): `services.yml --limit docker` with `-e ezbookkeeping_password_login=true` turns its password login back on (recreates the container)
3. Fix Authelia, then run the same command without the `-e` and log in once to confirm. The override is only on the command line, so the next normal run turns the check back on by itself.
4. Log it here as an incident if it wasn't a test.

### Lost or stolen ExpertBook

1. Tailscale admin console: remove the device.
2. Remove its key from `phat_ssh_keys`, run `services.yml` and `host.yml` so `roles/base` drops it everywhere.
3. Rotate the Vaultwarden server key (R-017 steps) and sign out other sessions in GitHub, Cloudflare and Vaultwarden.
4. The PC held the ansible-vault and tfstate passphrases and app backups: rekey the vault with a new random passphrase, change `TF_VAR_state_passphrase`, rotate the vault secrets (tokens, webhook, admin hashes).
5. Remove the PC from Syncthing's devices on VM 120 (GUI via SSH tunnel; devices are not managed by Ansible).
6. Either admin PC (R-038): its rbw copy holds every `ops` item, its SSH passphrase included, behind the master password only. Change the `ops` master, delete the PC's PVE token, change phat's sudo password on pve and update every `homelab-*` item that step 4 changed.

### Compromised or corrupted guest → restore

1. Contain: stop the guest; keep a snapshot or the disk as evidence if compromise is suspected.
2. Pick the newest vzdump from **before** the incident (`backup-hdd`, keep 7/4/3).
3. Restore: `pct restore <id> <file> --force` or `qmrestore <file> <id> --force` (VM 120: turn `protection` off first; virtiofs data is not in the dump and stays as is).
4. If compromise is suspected, rebuild from code instead and restore only app data ([backup policy](backup-policy.md)).
5. Run `update.yml` with `--limit <guest>` and check its health check passes.
