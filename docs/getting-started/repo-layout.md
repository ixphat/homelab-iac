# Repo layout

Top-level folders with a one-line purpose each are in the [README tree](../../README.md#repo-layout) (generated from `scripts/repo-tree.map`). This page covers the conventions inside them.

## terraform/

One file per guest, named after its inventory host: `adguard.tf`, `authelia.tf`, `caddy.tf`, `docker.tf`, `gatus.tf`, `monitoring.tf`, `pihole.tf`, `tailscale.tf`.

| File | Holds |
|---|---|
| `providers.tf`, `versions.tf` | bpg/proxmox provider (endpoint on the tailnet), required versions, state encryption |
| `variables.tf` | `state_passphrase`; SSH keys read from `ansible/group_vars/all/main.yml` |
| `templates.tf` | Debian 13 LXC template and cloud image, each pinned by SHA-512 |
| `terraform.tfstate` | Committed, encrypted with `TF_VAR_state_passphrase` |

## ansible/

| Path | Holds |
|---|---|
| `inventory.yml` | Every host, its address, groups (`containers`, `vms`, `alloy`) and `firewall_rules` |
| `group_vars/all/main.yml` | Shared variables: `caddy_proxies`, `pve_lan_ip`, backup job options, SSH keys |
| `group_vars/all/vault.yml` | Secrets, encrypted with Ansible Vault (`vault_*` names) |
| `cm01-guard.yml` | Change-control guard, first play of every playbook |
| `host.yml`, `services.yml`, `update.yml`, `software-drift.yml` | The four playbooks ([playbooks and roles](../inventories/playbooks-and-roles.md)) |
| `roles/` | One role per service plus shared roles (`base`, `firewall`, `alloy`, `node_exporter`) |
| `software-baseline/<host>.txt` | Approved packages, services and containers per host, read by `software-drift.yml` |
| `tests/` | CI tests: host scripts rendered and checked with ShellCheck; `update.yml` against an unreachable host |

Files inside a role:

| File | Purpose |
|---|---|
| `defaults/main.yml` | Pinned versions and checksums, tunables |
| `tasks/main.yml` | Install and configure (run by `services.yml`) |
| `tasks/update.yml` | Version bump steps (run by `update.yml`, if present) |
| `tasks/health.yml` | Post-update check (run by `update.yml`, if present); a failure keeps the snapshot |
| `templates/`, `files/` | Rendered configs, systemd units, compose files |
| `tests/*.yml` | Render and rule tests, run in CI against `localhost` |

## Other folders

| Path | Holds |
|---|---|
| `policy/` | Conftest (Rego) rules HL-01–HL-06 with unit tests; accepted exceptions in `exceptions.yaml` ([policy as code](../compliance/policy-as-code.md)) |
| `caddy/` | `go.mod` / `go.sum` for the pinned Caddy build with the Cloudflare DNS plugin ([ADR-008](../decisions/ADR-008-pinned-caddy-build.md)) |
| `scripts/` | Generators (`software-inventory.py`, `roadmap.py`, `evidence-index.py`, `compliance-sync.py`, `gen-repo-tree.py`), checks (`check-*.py`, `policy-check.sh`, `pre-push-check.sh`), fixture tests (`test-*.sh`), build scripts (`build-caddy.sh`, `build-gatus.sh`) and the `rbw-*` secret helpers |
| `hooks/pre-push` | Runs `scripts/pre-push-check.sh` before every push |
| `admin-pc/` | Fedora PC's restic rest-server files for the off-site copy ([ADR-006](../decisions/ADR-006-offsite-backup.md)) |
| `.github/workflows/security.yml` | CI: every gate, and the only place tool versions are pinned |
| `.claude/` | Agent rules, guard hook, skills and settings |
| `.vitepress/` | Docs site config ([ADR-021](../decisions/ADR-021-docs-site-vitepress.md)) |

## docs/

Folders by purpose ([ADR-020](../decisions/ADR-020-docs-layout-and-link-rewrites.md), [docs rules](../CONTRIBUTING.md)). The registers sit at the root: [evidence log](../evidence-log.md), [risk register](../risk-register.md), [CIS IG1 assessment and backlog](../cis-ig1-assessment.md). Generated files are never edited by hand: [roadmap](../roadmap.md), [evidence index](../evidence-index.md), [software inventory](../software-inventory.md) and the compliance mappings; CI fails when one drifts from its generator.
