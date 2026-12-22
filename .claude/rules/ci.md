---
paths:
  - ".github/**"
  - "docs/vuln-triage/**"
  - "scripts/scan-images.sh"
  - "scripts/pre-push-check.sh"
  - "hooks/**"
  - ".claude/hooks/**"
  - "scripts/test-*.sh"
  - "policy/**"
  - "scripts/policy-check.sh"
---

# CI and the image-scan gate

Human doc: [vulnerability-management](../../docs/policies/vulnerability-management.md), [ADR-009](../../docs/decisions/ADR-009-dependency-updates.md), [ADR-014](../../docs/decisions/ADR-014-continuous-compliance-monitoring.md), [vuln-triage](../../docs/vuln-triage/ignore.md)

- Monday CI (ADR-014): image-scan fails on a fixable Critical without an unexpired row in docs/vuln-triage/ignore.md (rows keyed to image:tag; basis R-nnn, N/A or SLA; an N/A row must link its triage note; an image bump drops or redoes its rows). The roadmap step fails on overdue items and warns on items due within 14 days. Push and manual runs only report.
- CI tools are release binaries pinned by version + SHA-256; never a floating action tag. CT 121 reads the same pins (ADR-027 #15): uv, gitleaks, conftest, d2 from the workflow's URL and hash lines; tofu, node, pnpm versions from the workflow and package.json, their hashes by hand in roles/terminal/defaults. The pre-push gate runs the same checks locally (scripts/pre-push-check.sh).
- checkov, ansible-core and ansible-lint install with uv from the hash locks in `roles/terminal/files/*.txt` (R-021), never pip. After editing a `.in` file, rerun the `uv pip compile` line in its `.txt` header from that folder; Renovate does the same. Revisit R-021 if security.yml ever gets a secret or a write token.
- The pre-push gate hard-codes the conftest (0.71.1) and gitleaks (8.30.1) versions. A Renovate bump of either in the workflow needs the same version edited by hand in `scripts/pre-push-check.sh` (A-46), or every push is refused.
- promtool/amtool in CI follow Debian 13's packages on CT 116 (Renovate disabled for them, like lokitool).
- Vault encryption: `scripts/vault-encrypted-check.sh` runs on all history in CI and on the pushed range in the pre-push gate (A-06); fixture test `scripts/test-vault-encrypted-check.sh`.
- After a later commit, rerun `software-inventory.py --check` on the final commit: commits shift its line references.
- CI also runs `scripts/test-guard-bash.sh` (cases in `.claude/hooks/guard-bash.cases`) and `scripts/test-scan-gate.sh` (stub grype, fixtures built from ignore.md). A guard change adds a case.
- CI and the pre-push gate run `scripts/policy-check.sh` (B-62, Conftest, Rego in `policy/`, mappings in docs/compliance/policy-as-code.md): a rule change adds a pass and a fail test; an accepted finding goes in `policy/exceptions.yaml` with R-nnn/ADR-nnn and an expiry, never a loosened rule.
