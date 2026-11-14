# homelab-iac

[![security](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml/badge.svg)](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml)

OpenTofu (bpg/proxmox) + Ansible for a single-node Proxmox homelab. Details and rules: [CLAUDE.md](CLAUDE.md).

**Portfolio entry point**: [CIS Controls v8.1 IG1 self-assessment](docs/cis-ig1-assessment.md), backed by the [risk register](docs/risk-register.md), the [backup policy and restore tests](docs/backup-policy.md) and security scanning in CI (badge above).

Install the Ansible collections first: `ansible-galaxy collection install -r ansible/requirements.yml`

Backups and restore tests: [docs/backup-policy.md](docs/backup-policy.md). Risks: [docs/risk-register.md](docs/risk-register.md).
