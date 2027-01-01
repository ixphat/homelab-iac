# Incident response (homelab)

Covers CIS 17.1–17.3. Risks and their accepted gaps are in the [risk register](risk-register.md); backup scope and restore methods in the [backup policy](policies/backup-policy.md). Reviewed with the risk register (next 2027-02-15).

## 17.1 Who handles incidents

- **Owner and only handler**: me (no backup person, see R-012). I decide, act and write it down.
- **Hands at pve**: a person on site may power-cycle pve and report the LED code or screen, only when I ask, using the [on-site card](runbooks/on-site-card.md); no credentials, no decisions (R-036).
- **If I'm unreachable**: nothing is internet-facing (E-010) and the guests keep running. Every app has a single user (the owner); the household uses the router's DNS, not AdGuard Home (ADR-001, ADR-017).
- **Roles**: the owner is incident lead, handler, scribe and approver in one person. External parties are named by role only (provider support, ISP, bank; table in 17.2), never by person.

### Severity levels

| Level | Meaning | Examples | Start within | Write-up |
|---|---|---|---|---|
| SEV1 | Confirmed compromise of a crown jewel, or data lost | pve, Vaultwarden, an admin PC, GitHub/Tailscale/Cloudflare account taken over; photos or finances lost | At once (same hour), drop everything | INC file + evidence |
| SEV2 | Suspected compromise, leaked secret, or a core service down > 1 h | Secret in chat or git (INC-002), vault password lost (INC-001), pve down at POST (INC-003) | Same day | INC file + evidence |
| SEV3 | One non-core service down, a failed backup or check | `vzdump/fail`, SiteDown for one app, JobFailed | Within 2 days | Evidence entry |
| SEV4 | Near miss or process slip, no impact | Unreviewed `upgrade` tag run (E-086) | Next review | Evidence entry |

Start at the higher level when unsure; lower it once facts are in. Core services: AdGuard Home DNS (CTs 113/119), Vaultwarden, Authelia, Caddy.

### Yearly tabletop exercise

Once a year (first by 2027-02-15, with the quarterly review), walk one playbook below on paper against a made-up scenario, without touching hosts: does each step still match the code, are the named credentials and consoles where the doc says? Rotate the playbook each year. Log it as an evidence entry (scenario, playbook, steps that were wrong, fixes committed); fix the playbook in the same round.

## 17.2 Contacts

No personal data here; account details are in Vaultwarden.

| Who | When | How |
|---|---|---|
| Alerts to me | Any alert | Discord, channels Urgent and Read later ([format](#alert-format)), email + ntfy (healthchecks.io dead man's switch; also Discord delivery failure: DiscordNotifyFailing fails the Watchdog check, which flips back up within 5 min, repeating hourly) |
| Household members | Their data (family photos) exposed, or DNS/internet affected | In person or by phone; the household never depends on pve for internet (router DHCP DNS) |
| Cloudflare | DNS or API token misuse | dash.cloudflare.com → support; revoke the token there |
| Tailscale | Unknown device or login on the tailnet | login.tailscale.com admin console; support form |
| GitHub | Repo, CI or login misuse | github.com/settings/security-log; support form |
| ISP | Router or line compromise (R-025, R-026) | Support hotline from the contract |
| Bank | ezBookkeeping data leaked or account misuse | Hotline on the card |

### Alert format

Every message has one look and goes to one of two channels (B-134). Never secrets or personal content.

```text
🔴 Vaultwarden is down
> New passwords won't save until it's back. [See what's wrong](https://status.ixphat.xyz)

✅ Vaultwarden is back
> It was gone for about 12 minutes.
```

- **Title**: an emoji and what happened, the way a person says it. 🔴 urgent, 🟡 later, 🔵 information, ✅ over, 🧪 test
- **Text**: after `> `, one short sentence and a link inside the words. No labels, no list of facts. The logo of the app stands beside it
- **Long details** stay out: the message gives a number and a link to the list. Commands are in [alert help](runbooks/alert-help.md)
- **Is back**: every alert that can end has its own sentence for that, once, in the same channel, only after a real alert. Events never get it: logins, changes in authentik, trap ports, disk warnings, unexpected sudo or SSH, dropped or refused Hermes traffic, dropped Polka traffic, a failed security update, a killed program, and everything Proxmox sends
- One problem per message; a check that finds several guests lists them in one message. A dead guest holds back the alerts of its own sites

| Channel | What | Repeats |
|---|---|---|
| Urgent | Site or guest down, failed backup, disk problem, security. Also every alert that fits no rule | Every 12 h; the daily checks once a day |
| Read later | Everything else, and your own logins | Once a day |

| Sender | Code | Channels |
|---|---|---|
| Alertmanager | `alertmanager-discord.tmpl`, `alertmanager.yml` | Both; `severity` `warning` or `info` = Read later |
| `homelab-check` (pve) | `homelab_checks` in group_vars, `ansible/files/homelab_discord.py` | Both; `later: true` = Read later |
| `syncthing-check` (VM 120) | The script, same sender file | Both |
| Proxmox | Webhook target in host.yml | Urgent |
| GitHub Actions: a stuck automerge update, a failed Monday check, a test by hand ([ADR-024](decisions/ADR-024-renovate-automerge-ci-alert.md)) | `renovate-alert.yml`, secret `DISCORD_WEBHOOK_CI` | Read later |

- **No webhook for Read later**: Ansible writes the Urgent one in its place. The two check scripts also fall back to Urgent when Discord refuses Read later. Alertmanager cannot; `DiscordNotifyFailing` then reports it through healthchecks.io
- **Slack format**: Alertmanager posts to Discord's own `<webhook>/slack` address, because its Discord sender has no logo and only two colours. Nothing goes to Slack
- **Colours**: red `0xE74C3C`, yellow `0xF1C40F`, blue `0x3498DB`, green `0x2ECC71`, grey `0x95A5A6`
- **Logos** come from jsDelivr (`homarr-labs/dashboard-icons`); Discord loads them. If that site is gone, the message only misses its picture
- **Rules** carry `title`, `summary`, `action`, `fixed`, `icon` and sometimes `logs`, a log search that becomes a Grafana link. Site and guest names are in `monitoring_sites` and `monitoring_hosts`. Values such as a login name are escaped, so they cannot become a link
- **Test**: `scripts/test-alert-look.py` checks all five senders in CI

## 17.3 Process

1. **Detect**: an alert, a log entry or something odd. Write the time and what I saw.
2. **Contain**: stop the affected guest or service, or remove its `caddy_sites` entry. Before changing anything, take a snapshot (`qm snapshot` / `pct snapshot`) so the evidence stays.
3. **Eradicate**: rotate what may be exposed (ansible-vault values, tokens, SSH keys in `phat_ssh_keys`), then rebuild from code (OpenTofu + Ansible).
4. **Recover**: restore data per the [backup policy](policies/backup-policy.md) and run `update.yml` health checks.
5. **Learn**: add or change the risk in the [risk register](risk-register.md); add an evidence entry if a control changed.

Notify: alerts reach the owner by Discord and healthchecks.io (17.2). The homelab holds only the owner's and the household's own data, no third-party customer data, so no regulator report is expected; if household data is exposed, tell the people it belongs to. Provider support is contacted for account takeovers (17.2).

### Incident write-up template

SEV1 and SEV2 get a file `incidents/INC-<nnn>-<slug>.md` (next free number: grep `INC-` in docs/), blameless, same headings as INC-001..003. Its links (`../evidence-log.md`) are right once the file sits in docs/incidents/:

```markdown
# INC-nnn: <title>

Blameless postmortem. Date: YYYY-MM-DD. Severity: SEVn. Handler: owner. Evidence: E-xxx in the [evidence log](../evidence-log.md).

## Summary
## Timeline (YYYY-MM-DD, Asia/Bangkok)
## Impact
## Detection
## Containment, eradication, recovery
## Root cause
## Corrective actions (R-/B-/E- IDs)
## What went well
```

Plus one evidence-log row: `| E-xxx | date | safeguards, INC-nnn | what | how it was observed | result |`.

## Incidents

| ID | Date | Title |
|---|---|---|
| [INC-001](incidents/INC-001-vault-password-loss.md) | 2026-11-15 | Ansible vault password lost (first real use of this process) |
| [INC-002](incidents/INC-002-immich-db-passwords-in-chat.md) | 2026-11-16 | Immich DB passwords pasted into an AI chat, rotated the same day |
| [INC-003](incidents/INC-003-pve-post-failure-ram.md) | 2026-11-19 | pve stopped at POST after a headless reboot (memory stage), 76 min outage |
| [INC-005](incidents/INC-005-gate-fixtures-pushed-to-pr-branch.md) | 2026-11-30 | Pre-push gate's test commits pushed to a pull request branch; nothing merged |
| [INC-006](incidents/INC-006-image-scan-filled-ct-121-memory.md) | 2026-12-23 | An image scan filled CT 121's memory and slowed every guest for about 21 minutes |

Worked examples: INC-001 (SEV2, recovery of a lost secret, led to R-030), INC-002 (SEV2, leaked secret: rotate first, same day; the pattern for the leaked-secret playbook below), INC-003 (SEV2, availability, hands-on recovery at home, led to R-036).

## Playbooks

### Vaultwarden compromise (suspected login, token or data misuse)

1. Contain: stop the container (`sudo docker stop vaultwarden` on VM 120) after a disk-only `qm snapshot 120`.
2. Rotate the server key: delete `/opt/vaultwarden/data/rsa_key*` (logs everyone out, R-017).
3. Change the `/admin` token (new argon2 hash in vault) and the master password; rotate the account encryption key in the web vault.
4. Change the passwords of every important login stored in the vault, starting with email, bank, GitHub, Cloudflare.
5. If items were deleted: restore the newest good `/opt/backups/vaultwarden/<date>` ([backup policy](policies/backup-policy.md), restore test method).

### Authelia down or locked out (break-glass)

Every site with `auth: true` in `caddy_proxies` answers only after an Authelia login, so if Authelia (CT 118) is down, broken or bans you, those sites are locked. pve (tailnet GUI and SSH), Gatus and Vaultwarden (main and `ops` account) are not behind Authelia and keep working. Work from an admin PC with Tailscale on, never from CT 121. The PC needs `build/caddy` only if CT 115 does not run the pinned build (ADR-027 A13): then the Caddy run stops before it changes the Caddyfile, and `scripts/build-caddy.sh` makes the file. The run also needs the internet (apt).

The app runs in the table get a check run first, like any other. Immich and ezBookkeeping are on the same host: to open both, put both `-e` in one run, because a run without a flag closes that app's password login again.

| Service | Without Authelia |
|---|---|
| `term`, `admin` (CT 121) | Closed, also in the break-glass: ttyd has no login of its own (ADR-027 A11). Work on an admin PC. In a tab that was already open, the shell lives on until step 3 runs or its limit ends it (1 h, 15 min) |
| `hermes` (VM 122) | Closed, also in the break-glass (ADR-028 A18). The bot keeps answering on Discord |
| `n8n` (VM 125) | Closed, also in the break-glass (ADR-015 #8). The weekly report still comes |
| AdGuard Home | After step 3, with its own password |
| Homepage | After step 3, open to LAN and tailnet without a login, read-only |
| Grafana | While `monitoring_grafana_idp` is `authentik` it needs that server, not Authelia: [authentik is down](runbooks/authentik.md#authentik-is-down). Otherwise wait, or `scripts/play services monitoring --apply -e monitoring_grafana_password_login=true` (restarts Grafana), then the local `admin` (password-only break-glass from Vaultwarden, R-023) |
| Immich, both instances | Wait, or `scripts/play services docker --apply -e immich_password_login=true` (recreates the containers), then the admin account. `immich-admin enable-password-login` does not help: Immich reads its settings only from the config file |
| ezBookkeeping | Wait, or `scripts/play services docker --apply -e ezbookkeeping_password_login=true` (recreates the container) |
| Seafile | The daily account waits; the local break-glass admin still logs in with its own password and TOTP |

Grafana, Immich, ezBookkeeping and Seafile keep working where you are already signed in: their own sessions outlive Authelia's (R-050).

1. Check first: status.ixphat.xyz (`auth` and `authelia` rows), then a root shell on CT 118 with `systemctl status authelia` and `journalctl -u authelia -n 50`:

   ```bash
   cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh root@192.168.1.18'; rbw lock
   ```

   This shell closes after 15 minutes without input, so press Enter now and then to keep it. A ban lifts by itself after 1 h, or now with these lines on CT 118; nothing else is needed then:

   ```bash
   export AUTHELIA_STORAGE_ENCRYPTION_KEY_FILE=/etc/authelia/secrets/storage_key
   authelia storage bans user revoke phat --sqlite.path /var/lib/authelia/db.sqlite3
   ```

2. Check run on the admin PC. The diff may only remove the `import authelia` lines and the whole `term`, `admin`, `hermes` and `n8n` sites:

   ```bash
   cd ~/homelab-iac && scripts/play services caddy -e authelia_forward_auth=false
   ```

3. Unlock: the same line with `--apply`. Caddy reloads, which also closes open terminal tabs, and then the run checks that `term`, `admin`, `hermes` and `n8n` are refused and that Vaultwarden answers. Red means a real problem. Until step 4, SiteDown alerts and red rows in Gatus for `term`, `admin`, `hermes`, `n8n` and `auth` are expected.
4. Fix Authelia, then run `scripts/play services caddy --apply` without the `-e`, and log in once to confirm. If you opened a password login from the table, rerun `monitoring` or `docker` without its `-e` too. The overrides are only on the command line, so the next normal run of each host ends them.
5. Log it here as an incident if it wasn't a test.

Steps 2 to 4 without `scripts/play`, when GitHub can't be reached or `scripts/play` refuses the hour:

```bash
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit caddy --vault-password-file ../scripts/rbw-vault-pass --diff -e authelia_forward_auth=false -e cm01_override=authelia-down'; rbw lock
```

- Check run: add `--check`. Back to normal: leave out `-e authelia_forward_auth=false`.
- Leave out `-e cm01_override=authelia-down` when GitHub answers and the clock is outside 02:00–03:30 and 04:15–04:50. Each use is a CM-01-E entry ([emergency path](runbooks/run-a-playbook.md#emergency-path-without-scriptsplay)).

Tested 2026-12-23 with `term` and `admin` live (E-223), and 2026-11-16 with Homepage only (E-038). Measured from `systemctl stop authelia`: every site behind Authelia refused (502) after 5 s, AdGuard and Homepage open after 2 min, passkey login on `term` and `admin` back after 13 min, of which Authelia was down 10. Each Caddy run took a little over a minute. Not tested: whether an open terminal tab closes at the reload, CT 118 switched off, the line without `scripts/play`, and the Grafana, Immich, ezBookkeeping and Seafile rows of the table.

#### Passkeys lost

The password plus a one-time code from CT 118 is enough to register a new passkey, so TOTP stays off and no playbook runs ([ADR-027](decisions/ADR-027-workplace-on-ct-121.md) A11). Every site behind Authelia stays closed until the new passkey has logged in. Needed: an admin PC with Tailscale on, and the Authelia password ([it is on paper too](policies/backup-policy.md#secrets-recovery-test)). Tested on CT 118 on 2026-12-23 (E-223): about 10 minutes from the start to the login with the new passkey. The new passkey was a virtual one in the browser, and the two real ones stayed registered, so registering a real device this way is not tested.

1. Open a root shell on CT 118 (step 1 above).
2. Log in at `https://auth.ixphat.xyz` with the password and cancel the passkey prompt. Open `https://auth.ixphat.xyz/settings/two-factor-authentication` and add a WebAuthn credential. With one passkey left it works the same way.
3. Authelia asks for a one-time code: 8 characters between two dashed lines, valid for 5 minutes, usable once. Read it only in that shell, never in a chat or a saved log: `cat /var/lib/authelia/notification.txt`. A new request overwrites the old code; the limit is 3 requests in 5 minutes.
4. Register the passkey, log out at `https://auth.ixphat.xyz/logout`, and log in with it. If a login with the Vaultwarden passkey ends with "An unknown error occurred" (seen once, cause not proven, E-223), unlock the password extension, reload and try again.
5. On CT 118, empty the code file, list the passkeys and delete each lost one by its description. Never use `--all`: it also deletes the new one.

   ```bash
   truncate -s 0 /var/lib/authelia/notification.txt
   export AUTHELIA_STORAGE_ENCRYPTION_KEY_FILE=/etc/authelia/secrets/storage_key
   authelia storage user webauthn list phat --sqlite.path /var/lib/authelia/db.sqlite3
   authelia storage user webauthn delete phat --description '<lost passkey>' --sqlite.path /var/lib/authelia/db.sqlite3
   ```

**A device was stolen, not just lost**: delete its passkey first (step 5), then end every Authelia session and every open web terminal.

- On CT 118: `systemctl restart authelia`. Sessions live only in its memory. Tested on a throwaway Authelia 4.39.28 (the session was gone after the restart), and on CT 118 on 2026-12-29 (E-247). The daily restart at 05:00 does the same; do not wait for it.
- On CT 115 (`root@192.168.1.15`): `systemctl restart caddy`, which closes open web terminals. Not tested. It does not stop what was started in them: if the thief could have opened `term` or `admin`, follow "CT 121 compromised" below (R-060).
- The passkey in Vaultwarden is shared by every device signed in to the main account, so deleting it affects them all. For the device's other access, app sessions included, follow [lost or stolen admin PC](#lost-or-stolen-admin-pc-expertbook-or-fedora-pc).

### CT 113 (subnet router) down

Since B-58 (E-148) every guest accepts SSH only from CT 113 (`192.168.1.13`) and, since E-220 (VM 122: ADR-027 A14), from CT 121 (user `phat`); pve drops LAN 22/8006 (B-10). With CT 113 down there is no SSH from a PC to any guest and no LAN path to pve. `admin.ixphat.xyz` is normally reached through CT 113 too, so don't count on it. Turning Tailscale off does not help: it brings back only the PC's LAN web access and cuts pve's tailnet path too.

1. Keep Tailscale on (at home "use subnet routes" may be off for LAN web access). Reach pve over its own tailnet node: GUI `https://pve.tail35e118.ts.net`, or `ssh -t phat@pve.tail35e118.ts.net 'sudo …'`.
2. Guests from pve: `sudo pct enter <id>` or `sudo pct exec <id> -- <cmd>`; VM 120: `sudo qm guest exec 120 -- <cmd>` (no shell; the GUI console is the interactive fallback).
3. Fix CT 113: `sudo pct start 113`, then `sudo pct exec 113 -- tailscale status`.
4. If pve's own tailnet node is down too: console at pve, `pve-firewall stop`, then SSH from the LAN (guests still need CT 113 or `pct`).

### Lost or stolen admin PC (ExpertBook or Fedora PC)

SEV1. Both PCs hold the same kinds of credentials, each its own copy (ADR-002, [ADR-005](decisions/ADR-005-ssh-and-pve-sudo-from-rbw.md), R-038): an SSH key, a PVE token, a Tailscale node, an rbw cache of the `ops` items, the repo with the encrypted vault and state, and Syncthing backup copies (both disk-encrypted, E-071, E-050). Work from the other PC.

1. Tailscale admin console: remove the device.
2. Remove its key from `phat_ssh_keys`, run `services.yml` and `host.yml` so `roles/base` drops it everywhere. Delete its PVE token (`tofu@pve!expertbook` or `tofu@pve!fedora`; remove it from `tofu_token_ids`).
3. Rotate the Vaultwarden server key (R-017 steps) and sign out other sessions in GitHub, Cloudflare and Vaultwarden.
4. The PC held the ansible-vault and tfstate passphrases and app backups: rekey the vault with a new random passphrase, change `TF_VAR_state_passphrase`, rotate the vault secrets (tokens, webhook, admin hashes).
5. Remove the PC from Syncthing's devices on VM 120 (GUI via SSH tunnel; devices are not managed by Ansible).
6. Either admin PC (R-038): its rbw copy holds every `ops` item, its SSH passphrase included, behind the master password only. Change the `ops` master, delete the PC's PVE token, change phat's sudo password on pve and update every `homelab-*` item that step 4 changed.
7. Fedora PC only, once B-29 is built: it also holds the off-site restic repo. The data is restic-encrypted and the repo password is not stored there (ADR-006), so the copy is only lost, not exposed: start a new repo on a new disk and run the first copy.
8. Sign out every app session the PC held: they outlive the Authelia login (R-050). Immich (both instances), ezBookkeeping and Grafana from each app's own session list, Seafile with [`seafile-sign-out`](runbooks/seafile-lost-device.md).

**CT 121 compromised** (the third workplace, [ADR-027](decisions/ADR-027-workplace-on-ct-121.md)): work from a PC. Not tested yet (B-119).

1. Run `sudo pct stop 121` on pve, then revoke both GitHub tokens made for it and sign out its claude.ai session (R-063).
2. Before any host run: `scripts/host-run-check.sh <last approved SHA>`, and read every commit since then on `main` and the recent ones in `claude-memory`. The intruder may have pushed (R-064).
3. Steps 1–4 and 6 above with CT 121's own credentials: tailnet device `terminal`, key list `terminal_ssh_keys`, PVE token `tofu@pve!terminal`, item `homelab-ssh-terminal`.
4. If the way in was the Authelia login (R-060): end its sessions, change the password and the second factor, then do step 8 above.

### Hermes page or agent compromised

The page at `hermes.ixphat.xyz` and the bot are one container on VM 122, so one command stops both ([ADR-028](decisions/ADR-028-hermes-agent-vm-122.md) A18, R-067, R-075). Signs: a second login form, a page that asks for the Authelia password, answers or approvals the owner did not give. Not tested yet.

1. Close it, from an admin PC or `admin.ixphat.xyz`. It stays stopped after a reboot, but the next `services` or `update` run on `hermes` starts it again:

   ```bash
   cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh phat@192.168.1.22 sudo docker stop hermes'; rbw lock
   ```

2. Revoke its four credentials: reset the bot token in the Discord developer portal, revoke the OpenCode Go key at the provider and the Hermes PAT in GitHub, and delete the [wiki's deploy key](#hermes-wiki).
3. In every browser that had the page open, delete the cookies of `ixphat.xyz` and all its sites. Then restart Authelia on CT 118, which ends its sessions.
4. If the Authelia password was typed on the page, change it. The passkey cannot be typed away.
5. Before a restart: new tokens in the vault, a new page password, and a look at `/opt/hermes/data` or a restore from before the first sign.

To close only the page and keep the bot, take the `hermes` entry out of `caddy_sites` and the name out of the tests that list it, commit, push, wait for CI, and run `services` on `caddy,adguard,authelia,monitoring,gatus,docker`. In a hurry, step 1 is the way.

**The page's own password**: random, kept in Vaultwarden and used nowhere else, because the agent can read what is typed there. Set or change it with the line below, then `sudo docker restart hermes`, which also ends sign-ins made with the old one. VM 122 rebuilt from zero has no password, and the page stays off, with a SiteDown alert, until it is set again.

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.22 sudo docker exec -it hermes hermes webapp password --username owner'; rbw lock
```

**VM 122 rebuilt from zero**: the run makes the `API_SERVER_KEY` that scheduled jobs need (ADR-028 A27). It also makes a new deploy key for the wiki and prints its public half once (later: `sudo cat /opt/hermes/managed/wiki_key.pub`): add that one on GitHub with write access and delete the old one.

### Hermes wiki

The wiki is `/opt/data/workspace/llm-wiki` in the container and the private repo `ixphat/hermes-llm-wiki`, branch `wiki` (ADR-028 A22, R-076). Not tested yet.

- **Revoke the credential**: delete the key at <https://github.com/ixphat/hermes-llm-wiki/settings/keys>. Pushes stop at once, the bot keeps running. For a new key: delete `wiki_key` and `wiki_key.pub` in `/opt/hermes/managed` on VM 122, run `services` on `hermes`, and add the public key from the run's output on GitHub with write access.
- **Undo a bad page**: find the commit on GitHub, tell Hermes to `git revert` it and push, and start a new chat, because the old one still holds the text. A revert leaves the text in the history.
- **Rebuild the wiki from GitHub**: tell Hermes to move the old folder aside and run `git clone -b wiki git@github.com:ixphat/hermes-llm-wiki.git /opt/data/workspace/llm-wiki`.
- **History rewritten on GitHub** (a force push asks in chat and is refused in a cron job, but a script can do it): delete the key first, then take the folder from a nightly backup of VM 122 from before that day.

### pve compromise or ransomware

SEV1. Assume everything pve can write is untrusted: every guest, `backup-hdd` on `/mnt/data1tb`, the Syncthing copies newer than the first sign of compromise.

1. Contain: at home, unplug pve's network cable (keep power on, the RAM is evidence). Off-site: remove pve and CT 113 from the tailnet in the admin console (cuts every remote path, the owner's included). The [on-site card](runbooks/on-site-card.md) forbids touching cables and covers only power actions, so if encryption is still running, direct the person on site to one short press of the power button while pve is on (clean shutdown; not a step on the card; RAM evidence is lost, data is kept).
2. Rotate from a clean admin PC, before rebuilding: ansible-vault rekey with a new random password, every `vault_*` value, PVE tokens, Cloudflare token, Discord webhook, healthchecks ping key, Tailscale auth keys; Vaultwarden server key and master passwords (Vaultwarden playbook above).
3. Rebuild: fresh PVE install from the official ISO on the system disk only. **Never format or wipe `/mnt/data1tb`** (hard rule): leave it unplugged, decide its fate later on a new disk. Then `host.yml`, `tofu apply`, `services.yml` from git (the code is not on pve, so it is trusted if GitHub and the PCs are).
4. Restore data from outside pve: the off-site restic copy on the Fedora PC ([ADR-006](decisions/ADR-006-offsite-backup.md), append-only, so pve could not delete or change it; steps in [restore-test.md](runbooks/restore-test.md)), picking a snapshot from **before** the first sign of compromise; app backups and photos from the PCs' Syncthing copies (receive-only, versioned). Until B-29 is built, only the PC copies exist (R-009).
5. Learn: how they got in; INC file; risk register.

### Leaked secret in git

SEV2. Found by the `gitleaks` CI job (full history on every push), the local gitleaks run before a push, or by eye. Rotation comes first: the repo is cloned on GitHub and on both PCs, so removing it from history does not un-leak it.

1. Identify which secret, without printing it: `gitleaks git --redact --verbose .` (shows file, line, rule, commit).
2. Rotate it now, at its source (Vaultwarden, provider console or a new random value), store the new value in ansible-vault, run the playbook that uses it (`--check --diff` first). Same pattern as INC-002.
3. Check use of the old value while it was valid (provider audit log, app logs).
4. Remove it from the tree in a normal commit. Rewrite history only if the owner decides to (force push, both PCs re-clone); the rotation already made it worthless.
5. False positive only: add the fingerprint to `.gitleaksignore` with a reason in the commit.

### Cloud account takeover (GitHub, Tailscale, Cloudflare, healthchecks.io, Discord)

SEV1 for GitHub, Tailscale, Cloudflare; SEV2 for healthchecks.io, Discord. Recovery codes are on paper (E-083), passwords in the main vault.

1. Recover the account (password reset, recovery code or provider support, 17.2), then sign out every other session and replace 2FA.
2. Per provider, check and undo:
   - **GitHub**: security log; new SSH/deploy keys, tokens, OAuth apps; commits and workflow changes on `main` compared with a PC clone (`git log origin/main` vs local); the Tailscale login goes through GitHub, so do Tailscale next.
   - **Tailscale**: unknown devices (remove), ACL changes (compare with [tailscale-policy.hujson](tailscale-policy.hujson)), Funnel/serve, DNS settings (global nameserver and `ixphat.xyz` split DNS both .19 only, ADR-001 update), auth keys (revoke all, new `vault_tailscale_*`).
   - **Cloudflare**: DNS records (a changed A record could send names to an attacker), new API tokens (revoke `vault_cloudflare_api_token` and make a new one), certificates issued for the zone (crt.sh, baseline E-036).
   - **healthchecks.io**: checks deleted or paused (the dead man's switch would go silent), new ping key.
   - **Discord**: webhook deleted or changed; new webhook URL into ansible-vault.
3. Rotate any secret the account could see, run the playbooks that use them, write the INC file.

### Trap port touched

Alert `TrapTouched`: something tried a port on VM 120 or VM 122 that nothing here uses ([ADR-031](decisions/ADR-031-trap-ports.md), R-078). The port is closed, so nothing got in. The question is what that device is doing. Not tested yet.

1. Was it you? A scan or a network app on your own device also counts. Then nothing is wrong. Not for the home PC of E-234: no exception was made for it, so a later hit from it, with ESET Network Inspector off, is looked into as a real alert.
2. The message names the source, or gives the address of an unknown device:
   - **.13**: one of the two PCs through Tailscale, or CT 113 itself. The alert cannot tell which one. Not you: treat it as a [stolen or hijacked PC](#lost-or-stolen-admin-pc-expertbook-or-fedora-pc).
   - **.42**: pve itself. Do not switch it off; follow [pve compromise](#pve-compromise-or-ransomware).
   - **Another address from .10 to .49, or 172.x**: a server of this lab, or a container on VM 120. Stop it and follow [the next playbook](#compromised-or-corrupted-guest--restore).
   - **Anything else**: a device in the house. Find the address in the router's device list and take it off the Wi-Fi. Reset it before it comes back.
3. What else did it try? Grafana Explore, `{host=~"docker|hermes", identifier="kernel"} |= "nft-trap "`. The line also holds its MAC address.
4. The same harmless device again and again: except that one address and port in `trap_rule`, with the reason in ADR-031. Do not switch the trap off.

Test it from an admin PC, also at the quarterly review. One message must come, with four ports on each VM. It names .13, or the PC's own address when the PC is at home and does not use Tailscale's subnet routes:

```bash
bash -c 'for h in 20 22; do for p in 23 445 3389 5900; do timeout 2 bash -c "</dev/tcp/192.168.1.$h/$p"; done; done' 2>/dev/null
```

### Compromised or corrupted guest → restore

1. Contain: stop the guest; keep a snapshot or the disk as evidence if compromise is suspected.
2. Pick the newest vzdump from **before** the incident (`backup-hdd`, keep 7/4/3).
3. Restore: `pct restore <id> <file> --force` or `qmrestore <file> <id> --force` (VM 120: turn `protection` off first; virtiofs data is not in the dump and stays as is).
4. If compromise is suspected, rebuild from code instead and restore only app data ([backup policy](policies/backup-policy.md)).
5. Run `update.yml` with `--limit <guest>` and check its health check passes.
