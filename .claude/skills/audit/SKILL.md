---
name: audit
description: Security audit of one homelab area in four layers (NIST SP 800-115, ADR-018): tool scans, attacker-minded review with a disprove pass, control mapping, owner-run active tests. Use when the owner asks for an audit, security review or pen test.
---

# Audit, findings first

Method, severity, template: docs/audit/method.md. Active tests: docs/security/rules-of-engagement.md.

1. Scope one area or the changed paths, never the whole repo by default; note HEAD, CI run, date. Read-only; the agent never touches a host. Never read binary or image files (check with `git ls-files` and `file` first).
2. L1: run the CI-pinned scanners on the area. Host tools (Lynis, docker-bench-security, testssl.sh): only print the owner's commands from method.md; never ssh or scp.
3. L2: review against CIS Debian, CIS Docker or OWASP ASVS; each candidate: position, path, precondition, impact, `file:line`.
4. Give all candidates to the `disprover` subagent and wait for it. Confirmed go in Findings; unverified and disproved get their own sections.
5. L3: map each confirmed finding to CIS IG1, then CSF 2.0 and ISO 27001 via docs/compliance/; propose a B- or R- row. Create none without the owner's OK.
6. L4: owner-run only, under a signed RoE engagement; print commands, never run them.
7. Report: docs/audit/security-<area>-<date>.md; no secrets or digests, no addresses not already in the repo. Record cost (subagents, tokens). Log with the evidence-entry skill.
