# homelab-iac

Single-node Proxmox homelab as code (OpenTofu + Ansible) and an IT audit / GRC portfolio: every change leaves dated, checkable evidence.

[![security](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml/badge.svg)](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml)

## Architecture

```mermaid
flowchart LR
  subgraph admin[Admin PCs, 2]
    pcs[ExpertBook + Fedora PC<br/>tofu, ansible, rbw]
  end
  subgraph pve[Proxmox host pve: one unprivileged LXC per service]
    ts[CT tailscale<br/>subnet router]
    dns[CT pihole<br/>DNS]
    caddy[CT caddy<br/>wildcard TLS]
    auth[CT authelia<br/>SSO + MFA]
    subgraph mon[CT monitoring]
      prom[Prometheus + Alertmanager]
      loki[Loki]
      graf[Grafana]
    end
    gatus[CT gatus<br/>status page]
    subgraph vm[VM docker]
      apps[Vaultwarden, Immich, Syncthing,<br/>Homepage, ezBookkeeping]
      bk[app backup + off-site backup]
    end
  end
  pcs -- tailnet --> ts
  ts -- split DNS --> dns
  ts --> caddy
  caddy -- forward auth / OIDC --> auth
  caddy --> apps
  caddy --> graf
  prom -- scrapes --> pve
  auth -- journal via Alloy --> loki
  prom -- alerts --> discord[Discord]
  gatus -- probes --> caddy
  bk -- encrypted restic --> offsite[(off-site storage)]
  bk -.monthly, by hand.-> usb[(offline USB copy)]
```

## Stack and why

| Service | Role | Why chosen | Alternative considered |
|---|---|---|---|
| Proxmox + LXC | hypervisor, one unprivileged CT per service | small blast radius, whole guest set in `terraform/` | none recorded |
| OpenTofu (bpg/proxmox) + Ansible | guests and configuration | plan/diff before every change, state encrypted in git | continuous delivery, rejected by design ([ADR-011](docs/decisions/ADR-011-no-cd-by-design.md)) |
| Tailscale | the only way in, subnet router | no inbound ports; split DNS | none recorded |
| Pi-hole | DNS for owner devices | blocklists without touching the household | ULA-only LAN, global IPv6 as static DNS, rejected ([ADR-001](docs/decisions/ADR-001-pihole-tailscale-dns.md)) |
| Caddy (pinned build) | reverse proxy, wildcard certificate | one cert keeps hostnames out of CT logs; build verified by hash | xcaddy ([ADR-008](docs/decisions/ADR-008-pinned-caddy-build.md)) |
| Authelia | SSO + MFA, OIDC | tens of MB, config in git | Authentik ([ADR-010](docs/decisions/ADR-010-authelia-not-authentik.md)) |
| Prometheus, Alertmanager, Grafana, Loki + Alloy | metrics, alerts, dashboards, central logs | alert rules and dashboards tested in CI | Full LGTM, Grafana Cloud ([ADR-004](docs/decisions/ADR-004-central-logs-loki-alloy.md)) |
| Gatus | status page | config as code | Uptime Kuma (replaced, E-030) |
| restic to off-site storage + offline USB copy | backups | ransomware-resistant copy plus an offline one | restic rest-server on an admin PC ([ADR-006](docs/decisions/ADR-006-offsite-backup.md), [ADR-012](docs/decisions/ADR-012-offsite-backup-b2.md), [ADR-013](docs/decisions/ADR-013-usb-offline-copy.md)) |
| Vaultwarden, Immich, Syncthing, Homepage, ezBookkeeping | apps on VM 120 | self-hosted, single owner | Beancount + Fava for finance ([ADR-003](docs/decisions/ADR-003-keep-ezbookkeeping.md)) |

## Security and compliance

- [Evidence index](docs/evidence-index.md): one row per CIS IG1 safeguard with policy, code, evidence, risks and open work (generated).
- [Evidence log](docs/evidence-log.md) (append-only E-IDs), [decisions](docs/decisions/) (ADRs), [incidents](docs/incidents/), [risk register](docs/risk-register.md) and [threat model](docs/threat-model.md).
- ITGC reports: [access management](docs/audit/itgc-access-management-2026-11.md), [change management](docs/audit/itgc-change-management-2026-11.md).
- Current figures, self-assessed: **CIS Controls v8.1 IG1 77%** of 47 applicable ([assessment](docs/cis-ig1-assessment.md)); **NIST CSF 2.0 profile 6/106** ([why low](docs/compliance/nist-csf-2.0-profile.md)); **ISO 27001:2022 SoA 85 applicable / 8 N/A** of 93 controls ([SoA](docs/compliance/iso27001-soa.md)). None of these is a certification.

## How it is operated

- **CI gates** ([security.yml](.github/workflows/security.yml), repeated by the pre-push gate): secret scan, vault-encryption check over all history, tofu fmt/validate/tflint, checkov, Conftest policies, ansible-lint, generated-doc drift checks, render and fixture tests, image scan, markdown link check.
- **Change control**: the CM-01 guard stops every Ansible run unless the tree is clean and HEAD equals origin/main; the owner applies, the agent only plans and checks ([ADR-011](docs/decisions/ADR-011-no-cd-by-design.md), [ITGC change management](docs/audit/itgc-change-management-2026-11.md)).
- **Backups**: app and photo backups on pve, a daily encrypted copy off-site, a monthly offline USB copy, and a quarterly restore test ([backup policy](docs/backup-policy.md)).
- **Secrets**: ansible-vault and Vaultwarden, read per command through rbw; never in the repo or in chat.

## Repo layout

<!-- tree:start -->
```text
README.md                this page
CLAUDE.md                operating rules for the agent and the owner
ansible/                 playbooks and roles for the guests and pve
  roles/                 one role per service (Caddy, Pi-hole, Authelia, monitoring, apps, off-site backup)
  tests/                 render and failure-path tests run in CI
terraform/               OpenTofu: LXC guests and VM 120 on Proxmox (state committed, encrypted)
policy/                  Conftest (Rego) policies and their unit tests
caddy/                   pinned Caddy build source (ADR-008)
admin-pc/                Fedora admin PC setup files
scripts/                 generators, checks and fixture tests run by hand, hooks and CI
hooks/                   git pre-push gate
docs/                    policies, risk register, evidence, decisions
  evidence-log.md        append-only evidence entries (E-IDs)
  risk-register.md       risks (R-IDs) and accepted exceptions
  cis-ig1-assessment.md  CIS IG1 ratings and the backlog (B-IDs)
  compliance/            NIST CSF 2.0 profile, ISO 27001 SoA, policy as code
  decisions/             architecture decision records (ADR-IDs)
  incidents/             incident reports (INC-IDs)
  audit/                 ITGC audit reports
  runbooks/              standing runbooks
  archive/               finished one-off runbooks
.github/                 CI workflow (security.yml)
.claude/                 agent rules, hooks, skills, settings
renovate.json            dependency update config (ADR-009)
```
<!-- tree:end -->

## Working on it

Work from the clone in `~/homelab-iac` on either admin PC (ExpertBook Fedora WSL, not a Windows folder; Fedora PC; ADR-002); tofu and Ansible both run there. Tools match CI, versions as pinned in [security.yml](.github/workflows/security.yml) (`<v>` below): `uv tool install --python 3.12 ansible-lint==<v> --with ansible-core==<v> --with-executables-from ansible-core`, `uv tool install --python 3.12 checkov==<v>`, OpenTofu, tflint, gitleaks and conftest (gitleaks and conftest checksums in security.yml) standalone in `~/.local/bin`.

Install the Ansible collections first: `ansible-galaxy collection install -r ansible/requirements.yml`

Backups and restore tests: [docs/backup-policy.md](docs/backup-policy.md). Risks: [docs/risk-register.md](docs/risk-register.md).

## License and contact

Private repository, no license: all rights reserved. Contact through the owner's GitHub profile.
