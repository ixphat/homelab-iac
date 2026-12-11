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

Same scale as the part 28 audit, so results stay comparable. Scanner CVEs keep the scanner's severity and follow [vulnerability management](../policies/vulnerability-management.md).

## L1 commands

The agent runs the CI scanners as pinned in `.github/workflows/security.yml` (gitleaks, checkov, `scripts/policy-check.sh`, ansible-lint, shellcheck, tflint) and reads the latest `image-scan` (grype) job summary with `gh run view`. Host tools are owner-run: download the tool's release, check it against the published checksum or the git tag, and record version and SHA-256 in the report. Raw output goes to a folder outside the repo on the owner's PC (`~/audit-out/<date>/`).

- Lynis (pve; a CT through `pct push` / `pct exec`), as root from a temporary folder: `./lynis audit system --quick --no-colors --report-file /tmp/lynis-report.dat --logfile /tmp/lynis.log`, then remove the folder.
- docker-bench-security (VM 120), as `phat` with sudo, from a `mktemp -d` folder on the VM, the only place it writes: download the pinned tarball, check its SHA-256, run `sudo sh docker-bench-security.sh -b -e check_5_7 -l <tmp>/dbs.log`, print `<tmp>/dbs.log.json` to stdout over the ssh session into `~/audit-out/<date>/`, remove the folder. Check 5.7 (sshd in containers) is excluded because it runs `docker exec … ps` in every container; L2 covers its intent from the compose templates.
- testssl.sh, from the owner's PC, one target at a time (no `--parallel` or `--mass`): `./testssl.sh --quiet --color 0 --warnings batch --connect-timeout 10 --openssl-timeout 10 --jsonfile <out>.json <target>`. Targets: each `*.ixphat.xyz` name in scope with `--ip 192.168.1.15` (no A-record lookup; testssl still looks up CAA through the PC's resolver); the pve GUI as served, `https://pve.tail35e118.ts.net/` (port 443, `tailscale serve`), and pveproxy behind it on the same name, port 8006 (open only on `tailscale0`, `ansible/host.yml:828`).

### Pinned host tools

Verified 2026-12-06 from the upstream tag; on a bump, verify the same way and replace the row. The owner's commands check the tarball SHA-256 before running it.

| Tool | Version | Source | How verified | SHA-256 of the tag tarball |
|---|---|---|---|---|
| docker-bench-security | v1.6.1 (2023-12-20); checks CIS Docker Benchmark 1.6.0 (June 2023, written for Docker Engine 20.10); its JSON still reports `1.6.0` | `https://github.com/docker/docker-bench-security/archive/refs/tags/v1.6.1.tar.gz`, tag commit `ba0b402` | all 15 files match the release's `docker-bench-security.sha256` | `736111db91d5c11808e015d3980c8cb199dce4d03bf35d897e23b7d87cc25844` |
| testssl.sh | 3.2.5 (2026-11-04) | `https://github.com/testssl/testssl.sh/archive/refs/tags/v3.2.5.tar.gz`, tag `711a07a`, commit `4f17be9` | tag GPG signature good, key `D834 2DA2 F504 1387 E17F 4CA1 4D9C A7F2 E2FA 20B3` (same fingerprint from GitHub's key list for the maintainer and from keyserver.ubuntu.com, valid to 2030-12-12); tarball files equal the signed tag's tree | `23bb53d50ae093b89631e9fff547c087f632bf35f7a3d7dc78dd4ffff56cd779` |

The skill prints these in the CLAUDE.md command forms (rbw, `scripts/rbw-pve-sudo`); the agent never runs ssh, scp or a host tool.

## L2 review and disprove

1. Read every tracked file of the area and what it depends on (inventory, group_vars, firewall role, Caddy and Authelia rules, OpenTofu).
2. Write each candidate: ID, position, attack path, precondition, impact, `file:line`, proposed severity.
3. Give all candidates to the `disprover` subagent in one run; wait until it finishes.
4. **Confirmed** goes in the findings table with the disprover's severity; **disproved** and **unverified** go in their own sections with its reason. Never drop a candidate silently.

## L4 test candidates

Owner-run, under a signed engagement in the [rules of engagement](../security/rules-of-engagement.md); none run yet.

1. [S-5](security-authelia-2026-12-06.md#unverified) of the Authelia dry run (2026-12-06): from a tailnet device, request an auth site's probe path with `X-Forwarded-For` set to CT 116's address; pass = a redirect to the Authelia login, not 200.
2. [DS-9](security-docker-2026-12-06.md#unverified) of the part 49 Docker audit (2026-12-06): from a container on VM 120, connect to `192.168.1.20:<published port>`; records whether local or hairpin traffic to published ports bypasses DOCKER-USER with userland-proxy on.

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

Finding IDs are local to the report (`S-<n>`; when one round has several reports, an area prefix such as `DS-<n>` or `TS-<n>`, never a prefix that is already an ID series like A-, B-, E- or R-); they become B- or R- IDs only when the owner opens the rows.
