# Security audit method

How the `/audit` skill (`.claude/skills/audit/SKILL.md`, [ADR-018](../decisions/ADR-018-own-audit-skill.md)) audits one area of the homelab. Phases after NIST SP 800-115: planning (scope, [rules of engagement](../security/rules-of-engagement.md)), discovery (L1, L2), attack (L4, owner only), reporting (L3 and the report). Findings come first; everything else in a report supports them.

## Layers

| Layer | What | Who runs it |
|---|---|---|
| L1 tool scans | CI scanners on the area; Lynis on pve and the CTs, docker-bench-security on VM 120, testssl.sh on Caddy and the pve GUI | Agent: CI scanners locally. Owner: host tools, from commands the agent prints |
| L2 review | Attacker-minded read of the area against CIS Debian Linux, CIS Docker and OWASP ASVS 5.0, as fits; then a disprove pass by the read-only `disprover` subagent | Agent, read-only |
| L3 mapping | Each confirmed finding to CIS IG1, NIST CSF 2.0 and ISO 27001 Annex A; a proposed B- or R- row | Agent proposes, owner decides |
| L4 active tests | Only techniques the rules of engagement allow, with a signed engagement | Owner |

## Attacker positions

A finding names the position it needs: **P0** internet, **P1** device on the home LAN (household, R-032), **P2** a tailnet device (lost or compromised owner device), **P3** a compromised guest or app, **P4** the admin PC or the agent (R-028).

## Severity

| Severity | Meaning |
|---|---|
| High | From P0–P2, defeats a security control with real impact (auth bypass, secret disclosure, data loss, a backup or alert that fails silently) with no unusual precondition |
| Med | Weakens a control, or needs P3/P4 or a second fault to have impact |
| Low | Defence in depth or hardening gap with a narrow precondition |
| Info | No exposure today; watch item or hygiene |

Same scale as the part 28 audit, so results stay comparable. Scanner CVEs keep the scanner's severity and follow [vulnerability management](../vulnerability-management.md).

## L1 commands

The agent runs the CI scanners as pinned in `.github/workflows/security.yml` (gitleaks, checkov, `scripts/policy-check.sh`, ansible-lint, shellcheck, tflint) and reads the latest `image-scan` (grype) job summary with `gh run view`. Host tools are owner-run: download the tool's release, check it against the published checksum or the git tag, and record version and SHA-256 in the report. Raw output goes to a folder outside the repo on the owner's PC (`~/audit-out/<date>/`).

- Lynis (pve; a CT through `pct push` / `pct exec`), as root from a temporary folder: `./lynis audit system --quick --no-colors --report-file /tmp/lynis-report.dat --logfile /tmp/lynis.log`, then remove the folder.
- docker-bench-security (VM 120), as root from a clone at a tag: `sh docker-bench-security.sh -b -l /tmp/dbs.log` (JSON next to it as `/tmp/dbs.log.json`), then remove the clone.
- testssl.sh, from the owner's PC: `./testssl.sh --quiet --color 0 --warnings batch --jsonfile <out>.json <url>` for each `*.ixphat.xyz` name in scope and the pve GUI on its tailnet name, port 8006.

The skill prints these in the CLAUDE.md command forms (rbw, `scripts/rbw-pve-sudo`); the agent never runs ssh, scp or a host tool.

## L2 review and disprove

1. Read every tracked file of the area and what it depends on (inventory, group_vars, firewall role, Caddy and Authelia rules, OpenTofu).
2. Write each candidate: ID, position, attack path, precondition, impact, `file:line`, proposed severity.
3. Give all candidates to the `disprover` subagent in one run; wait until it finishes.
4. **Confirmed** goes in the findings table with the disprover's severity; **disproved** and **unverified** go in their own sections with its reason. Never drop a candidate silently.

## L4 test candidates

Owner-run, under a signed engagement in the [rules of engagement](../security/rules-of-engagement.md); none run yet.

1. [S-5](security-authelia-2026-12-06.md#unverified) of the Authelia dry run (2026-12-06): from a tailnet device, request an auth site's probe path with `X-Forwarded-For` set to CT 116's address; pass = a redirect to the Authelia login, not 200.

## L3 mapping

Map to the CIS IG1 safeguard first ([assessment](../cis-ig1-assessment.md)), then to CSF 2.0 and ISO 27001 through the CIS links already used in the [CSF profile](../compliance/nist-csf-2.0-profile.md) and the [SoA](../compliance/iso27001-soa.md) (owner decision 2026-11-23: CIS's links only). Each confirmed finding gets one proposal: a B- row (fix) or an R- row (accept or track) with the next free ID at the time. Proposals stay in the report until the owner says yes.

## Report template

File: `docs/audit/security-<area>-<YYYY-MM-DD>.md`. No secrets or their digests, no account e-mails, serials or MACs, no addresses beyond those already in the repo.

```markdown
# Security audit: <area> (<YYYY-MM-DD>)

| | |
|---|---|
| Scope | <paths or hosts>; out of scope: <...> |
| Layers run | L1 <tools or none>, L2, L3, L4 <engagement or none> |
| Baseline | HEAD `<sha>`, CI run <id> green; benchmarks <names and versions> |
| Method | docs/audit/method.md; RoE <signed date or n/a> |
| Cost | <subagents, tokens, wall time> |

## Findings (confirmed)
| ID | Sev | Position | File:line | Finding | Impact | Fix | CIS / CSF / ISO | Proposal |

## Unverified
| ID | Claim | Why not confirmed | What would confirm it |

## Disproved
| ID | Claim | Disproved by |

## Evidence
<commands, tool versions, times, redacted excerpts, CI runs>

## Proposals for the owner
<B-/R- rows to open, one line each; none created yet>
```

Finding IDs are local to the report (`S-<n>`); they become B- or R- IDs only when the owner opens the rows.
