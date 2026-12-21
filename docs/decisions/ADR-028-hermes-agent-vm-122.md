# ADR-028: Hermes Agent on VM 122, a personal assistant with no way into the lab

- Status: proposed (round part 74, 2026-12-19, docs only, E-211); built in one later round (B-109)
- Date: 2026-12-19
- Related: ADR-026, ADR-027, ADR-004, ADR-009, R-028, R-067, R-068, R-069, R-070, R-071, B-96, B-109, CIS 2.2, 4.4, 4.8, 5.4, 8.2, 11.2, 12.2, 13.4; ADR-006

## Context

- The owner wants a general personal agent: research, summaries, drafts, scheduled routines and several bots. It is not a lab admin tool: it gets no lab credential, no SSH key, no vault or rbw, no LAN or tailnet access and no live lab data (the owner pastes reports into chat when needed).
- Its one lab role is a read-only researcher of this repo through GitHub: explain code, research upgrades, draft findings into Discord. It never writes to git or GitHub.
- A first candidate (OpenBot) was dropped in research: it has no self-hosted web client, and a vendor account plus vendor relays would have been the only gate to a shell. Nothing of it entered the repo.
- Hermes Agent: <https://github.com/NousResearch/hermes-agent>, MIT. Read at tag `v1.0.7`, commit `364f6582025d4c9c85690e1030924699f175b02d` (tagged 2026-12-18, read 2026-12-19): `SECURITY.md`, `LICENSE` and the docs under `apps/docs/content/en/`. `pyproject.toml` at that tag still says 1.0.6 (low: the image tag and digest are what we pin).
- Upstream's trust model (`SECURITY.md` §2.2): "the only security boundary against an adversarial LLM is the operating system". The approval gate, output redaction and skill scanning are aids, not boundaries. Running the whole agent in Hermes's own container is the posture upstream supports when the agent reads the open web.
- Published advisories (read 2026-12-19), all fixed before 1.0.7: GHSA-p22p-9ph6-gmrh (terminal backend env file, fixed 0.23.2), GHSA-8hwc-9vw4-p6q9 (any allowed chat user could run host commands via `/goal gate add`, fixed 0.21.1), GHSA-jhq9-2fj9-wjvq (dashboard git review routes, fixed 1.0.1), GHSA-rfch-f32v-386j (plugin enable gate, fixed 0.23.4). Releases come several times a day, with no stated backport policy.
- The repo is private today, so reading it needs a credential.

## Decision

One line of reason each.

| # | Decision | Reason |
|---|---|---|
| 1 | VM 122 (`terraform/hermes.tf`), 192.168.1.22, like VM 120: `protection` on, Debian 13 cloud image, no virtiofs or data-disk mapping, cloud-init user `phat` with UID/GID 1001, cloud-init DNS server 192.168.1.19, no IPv6 (as VM 120, B-16). 122 is added to `tofu_vm_ids` and host.yml runs before the first apply | Separate from CT 121 (own credentials, own egress); a VM is a kernel boundary around an agent with a shell; UID 10000 is the agent and nothing else; DNS goes only to AdGuard (#9) |
| 2 | 2 cores, memory balloon 4 GiB minimum / 6 GiB maximum, 32 GB disk; pve's available memory is re-checked in B-109 before apply | Upstream: 2–4 GB recommended and at least 2 GB with the browser tool. pve had 10.31 GiB available before CT 121 (7-day minimum 7.68 GiB, E-210); CT 121 takes 2 GiB, so the 4 GiB floor leaves about 1.7 GiB at the worst point; the disk holds two images during an upgrade plus data |
| 3 | Upstream image `nousresearch/hermes-agent:v1.0.7@sha256:23c880e74ba785f7a6a39455a712bf2a1d4c798d63aa29034919a1464383c68f` in a compose file we write; usable from 2026-12-21 (B-96). At build: re-check that the digest is unchanged and that no new GHSA affects 1.0.7 | Whole-process sandbox (`SECURITY.md` §2.2): shell, code execution, MCP, plugins and skills all run in the container; `/opt/hermes` is root-owned and read-only to the agent |
| 4 | Local terminal backend inside the container; no Docker socket mounted; the Docker daemon stays root-only | The docker backend would need the root socket (= root on the VM), confines only shell and file tools, and skips the dangerous-command approval |
| 5 | Container: `network_mode: host`, `cap_drop: ALL`, `no-new-privileges`, `/opt/data` on a host folder owned by 10000. If s6 cannot drop to UID 10000, add back only the caps it needs (expected SETUID, SETGID), test and record which (B-109) | Host network makes the agent host UID 10000, so nft can match it exactly (#9); least privilege for what remains |
| 6 | Docker as on VM 120 (pinned packages, `no-new-privileges` default, log driver journald); qemu-guest-agent | Same hardening and recovery path as the other VM |
| 7 | Control surface: Discord only. `DISCORD_ALLOWED_USERS=<owner ID>`, `DISCORD_ALLOWED_CHANNELS=<one private channel>`, `DISCORD_ALLOW_BOTS=none`, `unauthorized_dm_behavior: ignore`; a private server with only the owner and the bot; bot permissions `117760` (View Channels, Send Messages, Embed Links, Attach Files, Read Message History); Message Content intent on, Presence off, Server Members off unless a test shows it is needed (record the result) | Default deny with one allowed ID; `ignore` gives strangers no pairing code; least privilege for the bot |
| 8 | The Webapp/dashboard is not published: loopback only, no Caddy site, no Authelia OIDC client. The owner reaches it by SSH tunnel when needed | Whoever signs in to it has full control (`.env`, terminal, cron, skills); publishing it behind Authelia OIDC would be a later addendum |
| 9 | Egress (`roles/firewall` output chain), v4 and v6: every UID dropped to 192.168.1.0/24, the tailnet (100.64.0.0/10, fd7a:115c:a1e0::/48), other RFC 1918, ULA, link-local and 169.254.169.254, except DNS to .19 and TCP 3100 to .16 for user `alloy`. DNS (53 and 853, TCP and UDP) only to .19 for every UID. UID 10000 may reach any other public address; root and `_apt` only TCP 80/443 to public addresses; user `systemd-timesync` UDP 123 to public addresses. Every drop to an internal range is logged with a rate-limited prefix, whatever the UID | Open internet is what a general agent needs; containment comes from isolation, not a short allow-list; the log shows any attempt to reach the lab; a VM keeps its own clock (unlike an LXC, ADR-026 #13), and TLS needs it |
| 10 | Inbound: SSH from .13, node_exporter 9100 from .16; nothing else | Same admin and scrape path as every guest; no published Hermes port |
| 11 | `approvals.mode: manual`; `cron_mode`, `unattended_mode`, `single_query_mode` stay `deny`; `approvals.deny`: `git push*`, `gh *`, `*api.github.com*`; the tool-loop hard stop stays on (default for gateway and cron) | Every dangerous command waits for the owner; routines never run one; the deny rules are defence in depth behind the read-only token (#12) |
| 12 | GitHub: one fine-grained PAT, this repo only, Contents read + Metadata read, 90-day expiry, generated by the owner in GitHub and stored in Vaultwarden, in `/opt/data/.env`, passed through to the terminal on purpose. No GitHub MCP server, no SSH keys, no git credential helper | GitHub's permission tables: writing contents or refs needs Contents write, comments and issues need Issues write, pull requests need Pull requests write; a leak exposes only the repo, which is treated as public (R-069) |
| 13 | Model provider: OpenCode Go (`opencode-go`, `opencode.ai/zen/go/v1`), key in `.env`. No Hermes spend cap (none found); the plan's limits are the cap | Owner's choice 2026-12-19; R-070 |
| 14 | Browser tool on (local headless Chromium from the image); built-in SSRF guard kept; the LAN drop (#9) is the backstop | Core to general work |
| 15 | `telemetry.shared_metrics.enabled: false` and `send: false` written explicitly; `updates.check: false` | Both already default off or harmless, but written down they cannot drift with an upstream default |
| 16 | No third-party skills, plugins, MCP servers or catalog installs in this build; a later install needs the owner's review of its code first | Skills and plugins run as Python inside the agent with its credentials (`SECURITY.md` §2.4–2.5) |
| 17 | Logs: Alloy ships the journal (container output, nft drop log) and `/opt/data/logs/*.log`; Loki alerts for "Unauthorized user" from the gateway and for LAN-bound drops; VM 122 in group `alloy` (LogsMissing); `state.db` stays local | Who tried to command it and what it tried to reach are visible off the VM |
| 18 | vzdump: VM 122 in the nightly job (no exclude), snapshot mode with the guest agent's fs-freeze | vzdump runs on pve, so it needs no guest network; fs-freeze is enough for SQLite in WAL mode |
| 19 | Updates: Renovate PR on the image digest, no automerge, B-96 three-day wait, then a manual run after reading the release notes | Fast release pace (R-071); config migrations back up `config.yaml` and `.env` first |

## Consequences

- The agent can run any command inside its container and reach the public internet. A prompt injection can misuse its keys, the read-only token and its memory, but cannot reach a lab host (R-067).
- Whoever controls the owner's Discord account controls the bot (R-068). Discord 2FA is an owner step in B-109.
- The vzdump copy holds `.env` (model key, bot token, PAT) on the backup disk on pve. The off-site restic copy takes only VM 120's app folders, so these tokens stay in the lab until the off-site vzdump copy of ADR-006 is turned on.
- Clients inside VM 122 can still use DNS over HTTPS to a public resolver on port 443; the DNS rule stops only plain DNS and DoT.
- Approvals in `manual` mode make unattended work slower: a routine that needs a dangerous command fails instead of running it.
- Three secrets live on VM 122: the OpenCode Go key, the Discord bot token and the PAT. Nothing else of value is connected; mail, calendar, drive or any financial account would each need an addendum.

## Rollback

1. Stop and remove the container; revoke the PAT in GitHub, reset the bot token in the Discord developer portal and revoke the OpenCode Go key.
2. Remove host `hermes` from `inventory.yml` (vms and alloy) and its play from `services.yml`.
3. Unset `protection` in `terraform/hermes.tf`, owner applies; then delete the file, owner applies (destroys VM 122) and commits the state.
4. Old vzdump copies of VM 122 age out with the job's prune settings, or the owner deletes them on pve.

## Addendum 2026-12-19 (round part 75, B-109 build): Discord kept, upstream findings

Written while the code was built (part 75). A2–A7 were decided by the owner's homelab advisor in chat 2026-12-19; A1 by the owner the same day. The decision table above stays as written; these rows amend it where they say so.

| # | Decision | Reason |
|---|---|---|
| A1 | Amends #7, Discord stays: on the owner's own account with 2FA, in a private server with only the owner and the bot, apart from the server of the lab alert channel. `DISCORD_ALLOWED_USERS`, `DISCORD_ALLOWED_CHANNELS`, `DISCORD_ALLOW_BOTS=none`, `DISCORD_ALLOW_ALL_USERS=false`, `GATEWAY_ALLOW_ALL_USERS=false` and `unauthorized_dm_behavior: ignore` are pinned in the managed scope (A2). `DISCORD_ALLOWED_CHANNELS` limits only server channels: a DM from the allowed user ID is answered too (v1.0.7 `plugins/platforms/discord/adapter.py` checks channels only outside DMs; no switch turns DMs off). Allow-lists use numeric IDs, so Server Members intent should stay off (Hermes needs it for usernames or roles); B-109 records it. Slack in a workspace of its own was considered (one stolen account would then not give both the bot and the alert channel) and dropped | The owner found Slack's app setup too much for a one-person bot. Accepted gap: whoever takes over the owner's Discord account controls the bot and can also read or mute the alert channel (R-068) |
| A2 | Policy lives in Hermes's managed scope: `/opt/hermes/managed` on the VM, root-owned, mounted read-only at `/etc/hermes` (`config.yaml` and `.env`). It holds #7/A1, #11 (with `command_allowlist: []`), #13's provider, #15, the loopback Webapp and the PAT passthrough; `/opt/data/config.yaml` is only a seed | The agent's own `config.yaml` is writable by UID 10000, so an injected command could switch approvals off; managed values win over it and the agent cannot write the folder |
| A3 | Amends #12. The PAT is `HOMELAB_REPO_PAT` in `/opt/data/.env`, passed through by `terminal.env_passthrough` | Hermes always strips `GITHUB_TOKEN` and `GH_TOKEN` from the terminal and refuses them in `env_passthrough` (`terminal_backends/local_env_policy.py` at v1.0.7) |
| A4 | Amends #8. The deprecated dashboard is replaced by the gateway's Webapp on `127.0.0.1:9120` (`webapp.host` pinned in A2). The owner reaches it only by SSH tunnel and the one-use link `hermes webapp` prints; never published, no Caddy site | At v1.0.7 the standalone dashboard is deprecated; on loopback the Webapp has no sign-in and its pages carry no session token |
| A5 | Amends #5. `cap_add: [SETUID, SETGID]` from the start; B-109 records whether s6 needs anything more | s6 starts as root and drops to UID 10000 with `s6-setuidgid`; its chown steps fail without stopping the start, so Ansible creates `/opt/hermes/data` already owned by 10000 |
| A6 | Amends #17. Alloy ships `/opt/hermes/data/logs/agent.log` (INFO and above), not every `*.log` | `errors.log` and `gateway.log` repeat lines `agent.log` already has |
| A7 | Amends #1 and the Rollback. `prevent_destroy` as on VM 120, removed in rollback step 3 together with `protection`. No fixed UID for `phat`: cloud-init assigns it and B-109 records it | `protection` alone can be cleared by the tofu token (A-24); nothing on VM 122 depends on phat's UID, only the agent's 10000 is matched by nftables |
| A8 | Amends #12 and #13. The PAT also reads the owner's private `claude-memory` repo (same token, Contents read + Metadata read, no write), decided by the owner 2026-12-20; the token expires 2027-01-19 (30 days, shorter than #12's 90). Model calls go only to OpenCode Go's subscription relay (`opencode-go` pinned in A2, `https://opencode.ai/zen/go/v1`); the key from opencode.ai/auth is its only sign-in at v1.0.7, the owner's Zen balance stays 0 with auto-reload off so a Zen-only model cannot bill | Hermes needs the owner's project notes as context; reading them adds no write path. Hermes has no other sign-in for the Go plan |
| A9 | 2026-12-21. Amends A5. `cap_add` also CHOWN and DAC_OVERRIDE (B-109 first start); FOWNER not added until a log line needs it | Root in the container could not `cd /opt/data` (0750, owner 10000) and s6's chown and chgrp steps failed, so no service ran; A5's "chown steps fail without stopping the start" was wrong. DAC_OVERRIDE, not DAC_READ_SEARCH: s6 also writes there. The caps stay on the root s6 processes: the agent runs as 10000 after `s6-setuidgid`, `no-new-privileges` stays, and `managed/` stays `:ro`, so the policy cannot be written even by root |

New acceptance tests for B-109 (with A8: a push and a new branch are refused in both repos; after one message, Go usage at opencode.ai rises and the Zen balance stays 0): (a) from the agent's terminal (UID 10000), try to change the approval mode and the Discord allow-list through the Webapp API on `127.0.0.1:9120` and by editing `/opt/data/config.yaml` and `/opt/data/.env`; pass = the managed values still apply after a restart. (b) a Discord message from a second, non-allowed account (in the private server and by DM) is refused and fires `HermesUnauthorizedUser`.

Rollback step 3 now also unsets `prevent_destroy`.
