---
name: quarterly-review
description: Prepare the quarterly review (next due 2027-02-15). Use when the owner asks for the quarterly review, the restore test or the secrets recovery test.
disable-model-invocation: true
---

# Quarterly review

Prepare checklists and read-only data; the owner does every test step.
1. Risk review: every accepted risk in docs/risk-register.md (summary table) still holds; expiries and scores; N/A rows in docs/vuln-triage/ignore.md expire with this review: re-check them against their triage note.
2. Restore test: docs/runbooks/restore-test.md, incl. the off-site B2 restore and the USB copy restore test (docs/policies/backup-policy.md, B2 download cap).
3. Secrets recovery test: docs/policies/backup-policy.md#secrets-recovery-test, Vaultwarden and paper copy of each secret; log on paper sheet E too.
4. Independent repo audit (B-19) and the GitHub third-party access review (docs/inventories/asset-inventory.md).
5. Trap ports (R-078): the owner knocks once, docs/incident-response.md#trap-port-touched; one Discord message comes.
6. Evidence entries for each part (skill `evidence-entry`); new findings become B- rows.
7. Approval sample (CM-03, docs/CONTRIBUTING.md): the owner compares the `Approved:` time of a few commits with the chat record.
