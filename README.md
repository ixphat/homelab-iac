# homelab-iac

[![security](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml/badge.svg)](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml)

OpenTofu (bpg/proxmox) + Ansible for a single-node Proxmox homelab. Details and rules: [CLAUDE.md](CLAUDE.md) and, per area, [.claude/rules/](.claude/rules/).

**Portfolio entry point**: [CIS Controls v8.1 IG1 self-assessment](docs/cis-ig1-assessment.md), backed by the [risk register](docs/risk-register.md), the [backup policy and restore tests](docs/backup-policy.md) and security scanning in CI (badge above).

## How to audit this repo

1. **Start here**: [evidence index](docs/evidence-index.md): one row per CIS IG1 safeguard with its policy, code, evidence, risks and open work (generated, checked in CI)
2. **Ratings**: [CIS IG1 self-assessment](docs/cis-ig1-assessment.md): status, reasons and the dated scorecard
3. **Evidence**: [evidence log](docs/evidence-log.md) (E-IDs) and [incidents](docs/incident-response.md#incidents) (INC-IDs)
4. **Risks**: [risk register](docs/risk-register.md) (R-IDs, accepted exceptions with expiry) and [threat model](docs/threat-model.md)
5. **CI**: [security workflow](.github/workflows/security.yml): secret scan, IaC and Ansible lint, image scan, inventory and index drift checks

Work from the clone in `~/homelab-iac` on either admin PC (ExpertBook Fedora WSL, not a Windows folder; Fedora PC; ADR-002); tofu and Ansible both run there. Tools match CI, versions as pinned in [security.yml](.github/workflows/security.yml) (`<v>` below): `uv tool install --python 3.12 ansible-lint==<v> --with ansible-core==<v> --with-executables-from ansible-core`, `uv tool install --python 3.12 checkov==<v>`, OpenTofu, tflint, gitleaks and conftest (gitleaks and conftest checksums in security.yml) standalone in `~/.local/bin`.

Install the Ansible collections first: `ansible-galaxy collection install -r ansible/requirements.yml`

Backups and restore tests: [docs/backup-policy.md](docs/backup-policy.md). Risks: [docs/risk-register.md](docs/risk-register.md).
