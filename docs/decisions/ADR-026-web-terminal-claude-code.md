# ADR-026: Web terminal with Claude Code on CT 121, egress allow-list in roles/firewall

- Status: accepted (owner, 2026-12-18, round part 72); built 2026-12-18, acceptance tests passed 2026-12-19 (E-210). Extended by [ADR-027](ADR-027-workplace-on-ct-121.md), whose A9 replaces #4 and #5 (Claude Code now updates itself through apt) and narrows #14, and whose A16 replaces the session times in #9 and in the consequences
- Date: 2026-12-18
- Related: R-060, R-061, R-062, R-063, R-028, R-050, ADR-004, ADR-010, ADR-011, B-63, HL-04, HL-06, CIS 4.4, 4.8, 12.2, 13.4

## Context

- The owner wants a browser terminal with Claude Code that is reachable from any owner device on the tailnet, without an admin PC.
- Claude Code acts with the rights of the shell it runs in. A shell in the lab that is reachable from a browser is a new path to the lab, so it must sit behind the same 2FA as every admin site. Its reach must also be smaller than an admin PC's: no SSH key, no rbw, no tofu token, no vault password.
- `roles/firewall` had only an input chain (B-63 already noted that egress control would need an output chain).
- Anthropic publishes fixed inbound address ranges for the Claude API, Console and claude.ai ([IP addresses](https://platform.claude.com/docs/en/api/ip-addresses): IPv4 `160.79.104.0/23`, `153.61.224.0/22`, IPv6 `2607:6bc0::/48`; "these addresses don't change without notice"). Claude Code's own host list is in [network access requirements](https://code.claude.com/docs/en/network-config#network-access-requirements).

## Decision

One line of reason each.

| # | Decision | Reason |
|---|---|---|
| 1 | Unprivileged CT 121 (`terraform/terminal.tf`), 192.168.1.21, 2 cores / 2 GB / 8 GB, Debian 13, `protection` on, no mount points | Same pattern as the other LXCs (HL-04); no data disk path, so no photo or backup can be read (HL-06, R-008) |
| 2 | `nesting = true` | ttyd's systemd sandbox (`ProtectSystem`, `PrivateTmp`, namespaces) needs it in an unprivileged CT, like every other CT here; Claude Code itself needs no nesting, keyctl or user namespaces (it runs no containers) |
| 3 | ttyd 1.7.7 release binary, SHA-256 from the release's `SHA256SUMS` | Debian 13 has no ttyd package (only forky/sid, checked on sources.debian.org) |
| 4 | Claude Code from npm's `@anthropic-ai/claude-code-linux-x64` package, pinned by version and npm's sha512 integrity, unpacked on the controller | The package is the native binary: no Node.js on the CT (Debian 13 ships Node 20, past its end of life) and no npm egress |
| 5 | Version 2.1.347 (2026-12-14), `DISABLE_UPDATES=1` in `/etc/claude-code/managed-settings.json` | Manual pins wait 3 days (B-96); `DISABLE_UPDATES` also blocks `claude update` ([env-vars](https://code.claude.com/docs/en/env-vars), unlike `DISABLE_AUTOUPDATER`), so the role is the only update path, and the binary is root-owned |
| 6 | Sign-in: subscription (claude.ai) login in `~claude/.claude/.credentials.json` (0600), `forceLoginMethod: claudeai` | Owner's choice 2026-12-18. Alternative kept below |
| 7 | User `claude`: no sudo, password locked, no SSH key, home 0700 | The shell can do only what user `claude` can do on CT 121 |
| 8 | ttyd behind Caddy `term.ixphat.xyz` with `auth: true` (Authelia `two_factor`, group admins), input 7681 only from Caddy (.15), `--check-origin`, `--max-clients 1` | Same forward-auth path as Homepage and AdGuard; the origin check stops a cross-site websocket |
| 9 | Caddy `stream_timeout 1h` on `term` | An open websocket outlives the Authelia session (5 min idle, 1 h max); Caddy closes each websocket 1 h after it opens, so a shell lives at most ~2 h after the last login (socket opened just before the session ends) |
| 10 | Probe `/token` | A tiny static JSON answer (empty: no ttyd credential is set); the shell starts only on the `/ws` websocket, which the probe never opens |
| 11 | Egress: output policy drop; allow DNS to AdGuard .19 (tcp+udp 53), TCP 443 to the named sets `anthropic4`/`anthropic6`, IPv6 neighbour discovery, TCP 3100 to CT 116 only for user `alloy` (no forged log lines from the shell), and TCP 80/443 only for user `_apt` | The API, claude.ai and console sign-in and OAuth refresh all resolve into the published ranges (checked 2026-12-18), so a static set is enough and nothing drifts: no DNS-refresh helper |
| 12 | Telemetry off: `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, `disableClaudeAiConnectors: true` | Removes the Datadog, connector and update traffic the allow-list would block anyway ([data-usage](https://code.claude.com/docs/en/data-usage), [settings-reference](https://code.claude.com/docs/en/settings-reference#disableclaudeaiconnectors), fetched 2026-12-18) |
| 13 | NTP: none needed | An LXC uses the host's clock (pve); timesyncd does not run in a CT |
| 14 | apt: user `_apt` may reach any address on 80/443; user `claude` and root may not (names resolved by nft at load) | Keeps unattended-upgrades and `update.yml` working (security updates, B-77) without opening the shell; apt mirrors are CDN addresses with no stable range |
| 15 | CT 121 in group `alloy` (logs to Loki) | SudoUnexpected, LogsMissing and the login trail cover the new shell host |
| 16 | vzdump excludes CT 121 (`backup_exclude`), homelab-check skips it | It holds a login token and nothing that is not rebuilt from code; a backup would copy the token onto the data disk and off-site |
| 17 | First `services.yml` run with `-e terminal_egress_open=true`, then at once a second run without it, before `/login` | Alloy's apt key is fetched by root with `get_url`, and the `alloy` rule needs user `alloy` to exist; the second run turns the drop policy on. The same flag is needed when the Grafana key pin is renewed (by 2027-08-22) |
| 18 | host.yml before the first tofu apply; CT 121's software baseline written after its first services.yml run | The vzdump exclude is in place before CT 121 exists, so no backup ever holds its token; host.yml copies only baselines that exist |

### Sign-in options

| | (a) API key with a spending limit | (b) Subscription login (chosen) |
|---|---|---|
| Where | `/home/claude/.config/claude/env` 0600, pasted from Vaultwarden, never on a command line | `~claude/.claude/.credentials.json` 0600, written by `/login` |
| Cost | Per token, capped by the key's spending limit | Inside the owner's claude.ai plan |
| If stolen | Spends up to the cap; revoke the one key in the Console | Speaks for the owner's claude.ai account until revoked (Settings → Claude Code sessions / log out everywhere); no cap |
| Evidence | Console usage per key | claude.ai session list |

To switch to (a): set `forceLoginMethod: console` (or remove it), put `ANTHROPIC_API_KEY` in the env file, source it from `~claude/.bashrc`, and `/logout`. The egress allow-list is the same for both.

## Consequences

- A stolen Authelia session (password + 2FA within 1 h) gives a shell as `claude` in the lab (R-060). That shell reaches nothing on the LAN except DNS on .19 and the Loki relay on .16, so no service, pve or guest SSH.
- The allow-list holds only while Anthropic's ranges stay the same (R-061); a change shows as Claude Code failing to connect, never as wider access.
- DNS to AdGuard stays open, so data can leave through DNS queries (R-062).
- The login token sits on CT 121's disk; it is left out of backups (R-063).
- `roles/firewall` hosts with the defaults render byte-identical (proved for all 7 existing hosts).
- `apt` by `_apt` is a hole in the egress list for any process that runs as `_apt`: only root can switch to it.
- The `alloy` and `_apt` rules make nft resolve both names when it loads the file: a run without the flag on a CT where user `alloy` does not exist yet fails at `nft -c` (validate) and changes nothing.

## Rollback

1. Remove `term` from `caddy_proxies` and `homepage_cards`; `services.yml --limit caddy,adguard,authelia,monitoring,gatus,docker`.
2. Remove host `terminal` from `inventory.yml` (containers and alloy) and its play from `services.yml`; restore the dashboard queries; empty `backup_exclude` and run host.yml, then `pvesh set /cluster/backup/nightly --delete exclude` on pve (`pvesh set` never removes an option by itself).
3. Unset `protection` in `terraform/terminal.tf`, owner applies; then delete `terminal.tf`, owner applies (destroys CT 121) and commits the state.
4. Revoke the Claude Code session in claude.ai settings (or the API key in the Console, option a).
5. `roles/firewall` output support stays: with the defaults it renders nothing new.
