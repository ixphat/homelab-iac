---
name: evidence-entry
description: Add a dated evidence entry (E-nnn) to docs/evidence-log.md after a check, run or change. Use when a round produces proof for a safeguard, risk or backlog item.
---

# Evidence entry

1. Next free ID: `grep -o '^| E-[0-9]*' docs/evidence-log.md | sort -t- -k2 -n | tail -1`, plus one. Never a reserved or skipped ID (listed at the top of the log).
2. Append one row (append-only: never rewrite an older row; corrections go in a new row or an "addendum" sentence that names the date): `| E-nnn | YYYY-MM-DD | <safeguards, R-, B-, ADR-> | <check> | <method: who ran what> | <result> |`.
3. No secrets, QR or recovery codes, account names or emails; redact identifying output. Raw output goes in docs/evidence/<name>-<date>.txt when it is long.
4. Times from git, CI or Loki, not estimates. Name the commit and CI run ID.
5. Update the backlog row (B-nn → ~~B-nn~~ **Done date** (E-nnn)) and risk notes if the status changed; recalculate the CIS score only if a safeguard status changed.
6. Regenerate: `for g in software-inventory evidence-index roadmap compliance-sync; do python3 scripts/$g.py; done`, then each with `--check`.
