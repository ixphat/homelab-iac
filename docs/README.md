# Docs

Where each document lives. The same files build the docs site ([ADR-021](decisions/ADR-021-docs-site-vitepress.md)): `pnpm install && pnpm run docs:dev`. Folders are named for their purpose ([ADR-020](decisions/ADR-020-docs-layout-and-link-rewrites.md)); file names follow [CONTRIBUTING.md](CONTRIBUTING.md).

## Getting started and concepts

- [Overview](getting-started/overview.md): components, access, monitoring, backups, secrets
- [Prerequisites](getting-started/prerequisites.md), [repo layout](getting-started/repo-layout.md), [IDs](getting-started/ids.md)
- [Architecture](concepts/architecture.md), [request flow](concepts/request-flow.md), [secrets](concepts/secrets.md), [backups](concepts/backups.md), [monitoring and alerts](concepts/monitoring.md)
- [From code to running service](concepts/code-to-service.md): OpenTofu, Ansible, routing, monitoring, backup, evidence

## Registers (root)

- [Evidence log](evidence-log.md): dated evidence entries (E-IDs), append-only
- [Risk register](risk-register.md): risks (R-IDs) and accepted exceptions
- [CIS IG1 assessment](cis-ig1-assessment.md): safeguard ratings and the backlog (B-IDs)
- [Board](board.md): what I am doing now, what waits for me, what comes next (kept by hand)
- Generated, never edited by hand: [roadmap](roadmap.md), [evidence index](evidence-index.md), [software inventory](software-inventory.md)
- Not moved yet (ADR-020): [incident response](incident-response.md), [log management](log-management.md), [zero trust gap assessment](zero-trust-gap-assessment.md), [Tailscale policy](tailscale-policy.hujson) (config)

## Policies: rules the homelab follows

- [Backup policy](policies/backup-policy.md)
- [Data management](policies/data-management.md)
- [Data disposal](policies/data-disposal.md)
- [Vulnerability management](policies/vulnerability-management.md)

## Inventories: what exists and how it is set up

- [Assets and accounts](inventories/asset-inventory.md)
- [Data](inventories/data-inventory.md)
- [Cryptography](inventories/crypto-inventory.md)
- [Router baseline](inventories/router-baseline.md), [travel router baseline](inventories/travel-router-baseline.md)
- [Hosts and variables](inventories/hosts-and-variables.md), [playbooks and roles](inventories/playbooks-and-roles.md) (Ansible reference)

## Security design and testing

- [Threat model](security/threat-model.md)
- [pve management-plane firewall](security/pve-firewall-plan.md) (design)
- [Rules of engagement](security/rules-of-engagement.md) for in-lab tests
- [Privileged accounts](security/privileged-accounts.md): what each may do, how it is protected, where its use leaves a trace
- [AI risk management](security/ai-rmf.md) (NIST AI RMF): AI agents, what they reach, their controls

## Runbooks: standing procedures

- [Add a service](runbooks/add-a-service.md), [run a playbook](runbooks/run-a-playbook.md), [restore a backup](runbooks/restore-a-backup.md), [Seafile: lost phone or stolen login](runbooks/seafile-lost-device.md)
- [rbw secrets](runbooks/rbw.md), [restore test](runbooks/restore-test.md), [self-signed certs](runbooks/self-signed-certs.md), [alert help](runbooks/alert-help.md), [disk alert](runbooks/disk-alert.md), [authentik](runbooks/authentik.md) (trial), [n8n](runbooks/n8n.md), [Polka](runbooks/polka.md), [fihnancee](runbooks/fihnancee.md), [Immich on demand](runbooks/immich-on-demand.md), [Immich PostgreSQL upgrade](runbooks/immich-postgres-upgrade.md), [pve upgrade](runbooks/pve-upgrade-b42.md), [Claude Code on CT 121](runbooks/claude-code-ct121.md)
- [CISO Assistant](runbooks/ciso-assistant.md) (trial) and [my monthly GRC hour](runbooks/monthly-grc-hour.md)
- [On-site card](runbooks/on-site-card.md) ([Thai](runbooks/on-site-card-th.md))
- [Publish the repo](runbooks/publish-the-repo.md): the steps and GitHub settings, main's ruleset included (done 2026-12-22, E-219)

## Compliance mappings

- [NIST CSF 2.0 profile](compliance/nist-csf-2.0-profile.md), [ISO 27001 SoA](compliance/iso27001-soa.md), [policy as code](compliance/policy-as-code.md)

## Records

- [Decisions](decisions/) (ADR-IDs), [incidents](incidents/) (INC-IDs), [audits](audit/) (ITGC workpapers, security audits, method), [vulnerability triage](vuln-triage/)
- [Evidence files](evidence/) linked from the evidence log, [archive](archive/README.md) of finished one-off runbooks
- [Assets](assets/) (diagram source and icons)
- [Public](public/) (docs site logo and favicon, from `scripts/gen-logo.py`)
