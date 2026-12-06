# ADR-018: Own `/audit` skill, no third-party audit skills

- Status: accepted (owner, 2026-12-06, round part 48)
- Date: 2026-12-06
- Related: `docs/security/rules-of-engagement.md`, `docs/audit/method.md`, R-028, B-66, B-71, B-72, E-139, E-173, E-180, CIS 16.1, NIST SP 800-115

## Context

- Security audits of this repo so far were ad hoc agent rounds: part 12, 20, 26 and 28 (47 findings, B-66, closed in E-180). Parts 12 and 28 and the B-19 audit (E-139) used the third-party `ponytail:ponytail-audit` skill as their framework.
- Ponytail lesson (E-172, E-173, `103e882`): that skill's user-level plugin injected instructions through its session hooks that broke this repo's comment rule. A third-party skill or plugin is code and prompt text that runs with the owner's rights on the admin PC (R-028), and its text competes with CLAUDE.md.
- Skills are capped at 25 lines and 2,000 bytes per file (B-72); a skill only works here if it fits.
- What an audit needs here: host benchmarks (CIS Debian, CIS Docker), TLS checks, an attacker-minded review of Ansible and OpenTofu, mapping to CIS IG1, NIST CSF 2.0 and ISO 27001, and active tests only under written rules of engagement.

## Options

| | Own skill | cloudflare/security-audit-skill (MIT) as layer 2 | Keep ponytail-audit | No skill, ad hoc |
|---|---|---|---|---|
| Fit | Written for IaC, hosts and this repo's IDs and mappings | App security: web, RPC, memory safety, mobile, AI; little on hosts or IaC | General | Varies per round |
| Size | Within the B-72 cap; method in a doc | SKILL.md about 22 KB, folder about 190 KB (read at commit `c1c8a8c`, 2026-12-06) | — | — |
| Code run by the agent | None | Two Node.js validators (`.cjs`) | — | None |
| Supply chain | None | Pinned commit, full re-read at every update | Part of the plugin whose hook broke a rule; off in this repo since `103e882` | None |
| Repeatable | Same steps, template and severity scale each time | Yes, own JSON schema | Yes | No |

## Decision

**Own skill** (`.claude/skills/audit/SKILL.md`), method and report template in `docs/audit/method.md`, four layers after NIST SP 800-115: L1 tool scans (the owner runs host tools from printed commands), L2 repo review where every finding must survive a separate read-only `disprover` subagent, L3 mapping and B-/R- proposals for the owner, L4 active tests only under the rules of engagement (`docs/security/rules-of-engagement.md`), owner-run.

- No third-party skill or plugin is installed for audits. The one idea taken from the Cloudflare skill, an independent verifier that tries to refute each candidate, is written here in our own words; no text or code is copied.
- The Cloudflare skill is not installed, not even as an optional layer 2: it fails the size cap more than tenfold, brings code the agent would run, and covers application code this repo does not have.

## Consequences

- Audits cost the owner's time for L1 and L4 runs; the agent never runs host tools (CLAUDE.md block list).
- The method is ours to maintain; no upstream improvements arrive by themselves.
- Disproving costs a second agent run per area; unconfirmed findings are kept apart, not dropped.

## Observation (2026-12-06, round part 48)

During this round the agent's context also carried text injected by user-level hooks installed outside this repo: a generic coding-guidance text at session start and a task-contract text on each prompt. The project's settings did not load them and they did not change this round's work. Recorded as an observation only; user-level configuration is the owner's to review, the agent does not inspect or change it.

## Revisit when

- The repo gains application code (a web app or API of its own): read the Cloudflare skill again at a pinned commit; install it only project-level, pinned to one commit, after reading its SKILL.md and validators in full, with its output outside the repo.
- A skill from a vendor with a published signing or review process becomes available and fits the cap.
