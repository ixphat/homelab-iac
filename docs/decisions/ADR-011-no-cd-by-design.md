# ADR-011: No continuous deployment, by design

- Status: accepted 2026-11-27 (advisor decision; records the practice in force since the repo started)
- Date: 2026-11-27
- Related: R-012, R-028, R-039, ADR-009, B-43, B-53, CIS 4.1, 4.2, ITGC change management

## Context

- One owner runs every host. The repo is the source of truth: OpenTofu for guests, Ansible for everything inside them.
- CI (`.github/workflows/security.yml`) checks every push: gitleaks, tofu fmt/validate, checkov, ansible-lint, render tests, image scan, Caddy rebuild-and-compare, and on Mondays a roadmap overdue check (B-53). It holds **no secret and no route** to the homelab: no vault password, no PVE token, no SSH key, no tailnet node.
- The common pattern elsewhere is GitOps: a controller (Argo CD, Flux) or a CI job applies main to the systems as soon as it changes.

## Decision

**Every deploy is human-approved and run by the owner. Nothing applies main automatically.**

- Ansible: `ansible-playbook … --check --diff` first, read by the owner, then the real run by the owner from an admin PC.
- OpenTofu: `tofu plan`, read by the owner, then `tofu apply` by the owner from a clean, up-to-date main; state committed at once.
- The AI agent edits, lints and runs `--check`/`plan` only; `.claude/settings.json` denies apply, ssh and rbw and asks before any playbook (R-028).

## Why

1. **Single owner, no second reviewer** (R-012): the check/plan read is the only review a change gets before it touches a host. An automatic apply would remove it.
2. **Change-control evidence**: each real run has a dated check, a real run and a result in the evidence log, tied to a commit and a green CI run. That is the audit trail an ITGC change-management test asks for; an automatic apply gives a log, not an approval.
3. **Blast radius**: one bad commit applied by a controller reaches every host at once, including pve and the DNS, Authelia and Caddy paths the owner needs to fix it. A human run is limited (`--limit`) and stopped at the first surprise.
4. **Secrets stay off CI**: CD would need the vault password, a PVE token and an SSH key on GitHub's runners or a pull agent inside the LAN. Neither exists today, and either would be the most valuable target in the setup (R-039: no branch protection on the free plan, so anyone with push access would also have deploy).

## Contrast with GitOps (Argo CD, Flux)

GitOps reconciles continuously: drift is reverted within minutes and main is always what runs. That suits many services, many deployers and a cluster API built for it. Here there is one deployer, mostly stateful single-instance services, and hosts that are not Kubernetes; the reconcile loop would buy speed the owner doesn't need at the cost of points 1–4.

## Consequences

- Slower: a change waits until the owner runs it.
- Drift is possible: a host can differ from main between runs, or after a hand fix.

Mitigations in place:

- Drift alerts on the known risky cases: `homelab-check` on pve daily (B-43 `proxmox-firewall`, apt timers, user `alloy` groups, backup ages and more), `syncthing-check` on VM 120.
- Ansible enforces state on every run (Syncthing config, Authelia, firewall rules), so the next run reverts drift.
- Renovate opens PRs for pin bumps (ADR-009); nothing merges or deploys by itself.
- CI's Monday overdue job fails when a dated roadmap item is overdue (B-53), so a forgotten rollout shows up.

## Later (not built)

A scheduled drift job: `--check --diff` of each playbook on a timer, alerting when anything would change. It needs the same secrets as a deploy, so it would run on an admin PC or a host, not on CI. Not planned yet.
