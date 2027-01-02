# homelab-iac

Single-node Proxmox homelab as code (OpenTofu + Ansible) and an IT audit / GRC portfolio: every change leaves dated, checkable evidence.

[![security](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml/badge.svg)](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml)

## Architecture

<p align="center"><img src="docs/assets/diagrams/homelab.svg" alt="Architecture: over the tailnet, admin PCs reach the Proxmox host, phones the apps, and a travel router only DNS; caddy and authelia front the apps VM and the two AI agents (a Claude Code terminal, and Hermes, which has no lab access), which push to GitHub, Hermes only its own wiki; monitoring probes and alerts; backups go off-site and to an offline USB copy" width="900"></p>

Solid lines are traffic and data, dashed lines are control and alert flows. Source: [homelab.d2](docs/assets/diagrams/homelab.d2).

## Stack and why

| Service | Role | Why chosen | Alternative considered |
|---|---|---|---|
| Proxmox + LXC | hypervisor, one unprivileged CT per service | small blast radius, whole guest set in `terraform/` | none recorded |
| OpenTofu (bpg/proxmox) + Ansible | guests and configuration | plan/diff before every change, state encrypted in git | continuous delivery, rejected by design ([ADR-011](docs/decisions/ADR-011-no-cd-by-design.md)) |
| Tailscale | the only way in, subnet router | no inbound ports; split DNS | none recorded |
| AdGuard Home | DNS for owner devices | blocklists without touching the household; one config file, pinned binary, no secret on a command line | Pi-hole, replaced ([ADR-017](docs/decisions/ADR-017-adguard-home-not-pihole.md)); ULA-only LAN, global IPv6 as static DNS, rejected ([ADR-001](docs/decisions/ADR-001-pihole-tailscale-dns.md)) |
| Caddy (pinned build) | reverse proxy, wildcard certificate | one cert keeps hostnames out of CT logs; build verified by hash | xcaddy ([ADR-008](docs/decisions/ADR-008-pinned-caddy-build.md)) |
| Authelia | SSO + MFA, OIDC | tens of MB, config in git | Authentik ([ADR-010](docs/decisions/ADR-010-authelia-not-authentik.md)) |
| Prometheus, Alertmanager, Grafana, Loki + Alloy | metrics, alerts, dashboards, central logs | alert rules and dashboards tested in CI | Full LGTM, Grafana Cloud ([ADR-004](docs/decisions/ADR-004-central-logs-loki-alloy.md)) |
| Gatus | status page | config as code | Uptime Kuma (replaced, E-030) |
| restic to off-site storage + offline USB copy | backups | ransomware-resistant copy plus an offline one | restic rest-server on an admin PC ([ADR-006](docs/decisions/ADR-006-offsite-backup.md), [ADR-012](docs/decisions/ADR-012-offsite-backup-b2.md), [ADR-013](docs/decisions/ADR-013-usb-offline-copy.md)) |
| Vaultwarden, Immich, Syncthing, Homepage, ezBookkeeping, Seafile, fihnancee | apps on VM 120 | self-hosted, single owner | Beancount + Fava for finance ([ADR-003](docs/decisions/ADR-003-keep-ezbookkeeping.md)) |

## Security and compliance

- [Evidence index](docs/evidence-index.md): one row per CIS IG1 safeguard with policy, code, evidence, risks and open work (generated).
- [Evidence log](docs/evidence-log.md) (append-only E-IDs), [decisions](docs/decisions/) (ADRs), [incidents](docs/incidents/), [risk register](docs/risk-register.md) and [threat model](docs/security/threat-model.md).
- ITGC reports: [access management](docs/audit/itgc-access-management-2026-11.md), [change management](docs/audit/itgc-change-management-2026-11.md).
- Current figures, self-assessed: **CIS Controls v8.1 IG1 87%** of 47 applicable ([assessment](docs/cis-ig1-assessment.md)); **NIST CSF 2.0 profile 6/106** ([why low](docs/compliance/nist-csf-2.0-profile.md)); **ISO 27001:2022 SoA 85 applicable / 8 N/A** of 93 controls ([SoA](docs/compliance/iso27001-soa.md)). None of these is a certification.

## How it is operated

- **CI gates** ([security.yml](.github/workflows/security.yml), repeated by the pre-push gate): secret scan, vault-encryption check over all history, tofu fmt/validate/tflint, checkov, Conftest policies, ansible-lint, generated-doc drift checks, render and fixture tests, image scan, markdown link check.
- **Change control**: the CM-01 guard stops every Ansible run unless the tree is clean and HEAD equals origin/main; the owner applies, the agent only plans and checks ([ADR-011](docs/decisions/ADR-011-no-cd-by-design.md), [ITGC change management](docs/audit/itgc-change-management-2026-11.md)).
- **Backups**: app and photo backups on pve, a daily encrypted copy off-site, a monthly offline USB copy, and a quarterly restore test ([backup policy](docs/policies/backup-policy.md)).
- **Secrets**: ansible-vault and Vaultwarden, read per command through rbw; never in the repo or in chat.

## Repo layout

<!-- tree:start -->
```text
README.md                this page
LICENSE                  MIT for the repo's own work (third-party files keep theirs)
CLAUDE.md                operating rules for the agent and the owner
ansible/                 playbooks and roles for the guests and pve
  roles/                 one role per service (Caddy, AdGuard Home, Authelia, monitoring, apps, off-site backup)
  tests/                 render and failure-path tests run in CI
terraform/               OpenTofu: LXC guests and VM 120 on Proxmox (state committed, encrypted)
policy/                  Conftest (Rego) policies and their unit tests
caddy/                   pinned Caddy build source (ADR-008)
admin-pc/                Fedora admin PC setup files
grc/                     CISO Assistant trial on the ExpertBook: Podman file and risk matrix (ADR-032)
scripts/                 generators, checks and fixture tests run by hand, hooks and CI
hooks/                   git pre-push gate
docs/                    policies, risk register, evidence, decisions
  README.md              index of the docs (ADR-020)
  getting-started/       docs site: overview, prerequisites, repo layout, IDs (ADR-021)
  concepts/              docs site: how the parts fit (ADR-021)
  evidence-log.md        append-only evidence entries (E-IDs)
  risk-register.md       risks (R-IDs) and accepted exceptions
  cis-ig1-assessment.md  CIS IG1 ratings and the backlog (B-IDs)
  policies/              backup, data management and disposal, vulnerability management
  inventories/           assets and accounts, data, cryptography, router baseline
  compliance/            NIST CSF 2.0 profile, ISO 27001 SoA, policy as code
  decisions/             architecture decision records (ADR-IDs)
  incidents/             incident reports (INC-IDs)
  audit/                 ITGC and security audit reports, audit method (ADR-018)
  security/              threat model, pve firewall design, rules of engagement for in-lab tests
  assets/                diagram sources (D2), rendered SVGs and icons
  runbooks/              standing runbooks
  archive/               finished one-off runbooks
.github/                 CI workflow (security.yml)
.claude/                 agent rules, hooks, skills, settings
renovate.json            dependency update config (ADR-009)
.vitepress/              docs site config and theme: sidebar, link rewrites, home page (ADR-021)
package.json             docs site tools: VitePress, TypeScript, pnpm pin
pnpm-lock.yaml           every docs site package, pinned with its hash
pnpm-workspace.yaml      pnpm settings: 3-day release age, no install scripts
tsconfig.json            type check of the docs site config and theme
```
<!-- tree:end -->

## Working on it

Work from the clone in `~/homelab-iac` on either admin PC (ExpertBook Fedora WSL, not a Windows folder; Fedora PC; ADR-002); tofu and Ansible both run there. Tools match CI, versions as pinned in [security.yml](.github/workflows/security.yml) (`<v>` below): `uv tool install --python 3.12 ansible-lint==<v> --with ansible-core==<v> --with-executables-from ansible-core`, `uv tool install --python 3.12 checkov==<v>`, OpenTofu, tflint, gitleaks and conftest (gitleaks and conftest checksums in security.yml) standalone in `~/.local/bin`.

Install the Ansible collections first: `ansible-galaxy collection install -r ansible/requirements.yml`

Backups and restore tests: [docs/policies/backup-policy.md](docs/policies/backup-policy.md). Risks: [docs/risk-register.md](docs/risk-register.md).

## License and contact

MIT ([LICENSE](LICENSE)) for this repo's own work. Third-party files keep their own licenses, recorded next to them: the community Grafana dashboards (`ansible/roles/monitoring/files/dashboards-upstream/`: manifest plus `LICENSE-<id>`), the diagram icons ([docs/assets/icons/](docs/assets/icons/README.md), Apache-2.0; the logos stay their projects' trademarks) and two Compose templates modified from upstream: `ansible/roles/immich/templates/compose.yml.j2` (AGPL-3.0) and `ansible/roles/seafile/templates/compose.yml.j2` (Apache-2.0), each with its `LICENSE-compose`. Contact through the owner's GitHub profile.
