# AI risk management (NIST AI RMF)

One page for the AI agents used in this homelab, in the four functions of NIST AI RMF 1.0 (Govern, Map, Measure, Manage). In the risk table, the part before the colon is a risk category of the NIST AI 600-1 Generative AI Profile; the part after it is the name used here. Risks themselves live in the [risk register](../risk-register.md); this page only points to them.

## Inventory (Map)

| System | Where | Acts as | Can reach | Cannot reach | Records |
|---|---|---|---|---|---|
| Claude Code on the admin PCs | ExpertBook and Fedora PC | the owner's user account | the repo, `tofu plan`, `--check` runs; Anthropic | SSH keys, rbw, tfvars, state, `tofu apply`, real playbooks, `git push` without asking (deny rules + guard hook) | [R-028](../risk-register.md#r-028), CLAUDE.md, `.claude/settings.json`, `.claude/hooks/guard-bash.py` |
| Claude Code on CT 121 | web terminal, `term.ixphat.xyz` | user `claude`, no sudo | public websites over HTTPS (IPv4); Context7; its GitHub token (this repo and `claude-memory`); DNS on .19 | the LAN, tailnet and every private range; any lab credential | [ADR-026](../decisions/ADR-026-web-terminal-claude-code.md), R-060–R-063; [ADR-027](../decisions/ADR-027-workplace-on-ct-121.md), R-064–R-066 |
| Hermes Agent on VM 122 | personal assistant, Discord and `hermes.ixphat.xyz` | UID 10000 in its container | the public internet; OpenCode Go (subscription relay); Discord; this repo and `claude-memory` read-only through GitHub; its own wiki repo, with write access | the LAN, tailnet and every private range; any lab credential; writing to any other repo | [ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md), R-067–R-071, R-074–R-076, B-109 |

No AI system here makes decisions about people, holds personal accounts (mail, calendar, drive) or any financial data. Adding one needs a new ADR or addendum.

## Govern

- One owner decides, approves and signs; the agents draft. Commits need the owner's OK on the shown message (CLAUDE.md), and the agent never enters a signature.
- A new AI system or a new reach (credential, network, account) gets an ADR before it is built, and its risks are signed in the register.
- On the lab hosts (CT 121, VM 122), the agent software is pinned by version and digest or checksum, and updated by hand on main after a Renovate PR and a three-day wait, never automerged (B-96, ADR-009, ADR-024).
- Quarterly review with the risk register (next 2027-02-15).

## Risks (Map)

| NIST AI 600-1 risk | Here | Register |
|---|---|---|
| Information security: prompt injection | a file, web page or tool result steers an agent into commands it was not asked for, at once or later through its own wiki | R-028, R-060, R-067, R-076 |
| Human-AI configuration: excessive agency | an agent acts without the owner: pushes, runs hosts, runs dangerous commands in routines | R-028, R-064, R-067 |
| Data privacy: leakage to providers | prompts, files and memory go to Anthropic or OpenCode Go, library questions to Context7 (CT 121); an agent sends data to an outside host | R-062, R-067, R-069, R-076 |
| Value chain and component integration | agent binaries, images, skills and plugins from upstream; fast release pace | R-061, R-071 |
| Information security: credential theft | tokens on agent hosts (claude.ai login, model key, bot token, PAT, deploy key) | R-063, R-068, R-069, R-076 |
| Confabulation | wrong facts in a summary or a change | maker-checker: `reviewer` subagent, CI, owner review before commit and before every host run |

## Manage: controls in place

| Control | Systems | Where |
|---|---|---|
| Deny rules and guard hook (no keys, no apply, no real runs, no push unasked) | PCs | `.claude/settings.json`, `.claude/hooks/guard-bash.py` |
| No secrets given to agents; secrets come from rbw per command, typed only by the owner | all | ADR-005, INC-001, INC-002 |
| Unprivileged user, no sudo, no SSH key to a host, no vault | CT 121, VM 122 | ADR-026, ADR-028 |
| Egress control: every private range blocked for the agent, public internet open (dropped and logged on VM 122; HTTPS only on CT 121) | CT 121, VM 122 | `roles/firewall`, ADR-027 A8.1, ADR-028 #9 |
| Who can command it: Authelia 2FA (CT 121); one Discord user ID (one server channel or DMs), pinned in a managed scope the agent cannot edit, and the web page behind an Authelia passkey plus its own password (VM 122) | CT 121, VM 122 | ADR-026 #8, ADR-028 #7, addendum A2, A18 |
| Human approval of dangerous actions: commit OK, `git push` asks (Claude Code), Hermes `approvals.mode: manual` with routines denied (typed commands only, not scripts or a normal push of its wiki) | all | CLAUDE.md, `.claude/settings.json`, ADR-028 #11, A22, A23 |
| Read-only scope for the repo role (fine-grained PAT, Contents read); a deploy key for the wiki repo only | VM 122 | ADR-028 #12, A22 |
| Whole-process container, no Docker socket, dropped capabilities | VM 122 | ADR-028 #3–#5 |
| No third-party skills, plugins or MCP servers without review | VM 122 | ADR-028 #16 |

## Measure

- Logs to Loki for every agent host in the lab (ADR-004): login trail, `SudoUnexpected`, `LogsMissing`; on VM 122 also unauthorized Discord users, LAN-bound drops and a crash loop of the bot (ADR-028 #17, A19, alerts `HermesUnauthorizedUser`, `HermesLanDrop`, `HermesRestarting`).
- Acceptance tests before an agent host counts as built: CT 121 (21 tests, E-210); VM 122 (B-109).
- Every round leaves an evidence entry (E-IDs) with what was checked and how.
