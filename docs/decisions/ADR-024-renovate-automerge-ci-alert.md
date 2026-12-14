# ADR-024: Renovate PRs split per dependency, automerge for CI-only updates, Discord alert on failed Renovate CI

- Status: accepted (owner, 2026-12-13, round part 63)
- Date: 2026-12-13
- Amends: [ADR-009](ADR-009-dependency-updates.md) (one grouped PR a week, never automerge)
- Related: R-051, R-039, R-021, ADR-008, ADR-021, A-46, E-200, CIS 7.3, 7.4

## Context

- ADR-009's one grouped weekly PR stayed red from 2026-12-07 to 2026-12-13 (PR #3): ansible-core 2.22.1 needs Python 3.13 (CI runs 3.12), and the Go 1.27.5 toolchain hash is set by hand. Those two failures hid five good updates and two untested ones, so every week started with a triage (E-200).
- Some pins must match a tool on the admin PCs: ansible-core, the exact OpenTofu `required_version`, d2 (the pre-push gate re-renders the diagrams), gitleaks and conftest (the pre-push gate checks their versions, A-46).
- main has no branch protection on the free plan (R-039), so GitHub cannot be told to wait for green checks.

## Decision

- **One PR per dependency.** The catch-all group is dropped. Groups stay only where pins move together: `opentofu` (CI `tofu_version` + `required_version`), `go toolchain` (Caddy and Gatus builds), `caddy modules` (one rebuild, ADR-008), `docs site` (npm packages, pnpm, Node). `prConcurrentLimit` 10. Schedule (Monday 09:00–17:00 Bangkok), `minimumReleaseAge` 3 days and the Dependency Dashboard are unchanged; `internalChecksFilter` strict (the default) is now written out, so no branch opens for a release younger than 3 days.
- **Dashboard approval** for pins that must match the admin PCs: ansible-core, OpenTofu, d2, gitleaks, conftest (Python and the runner image as before). Their PR opens only when the owner ticks it, when the PCs move too.
- **Automerge only for CI-side updates that need no hand edit**: GitHub Actions `uses:` updates of type digest, pin, pinDigest or patch, and checkov and ansible-lint patch updates. Renovate merges them itself (`platformAutomerge: false`) on a later run, only when every status check on the branch has succeeded (`ignoreTests: false`); its own passing `renovate/stability-days` check does not count (`internalChecksAsSuccess: false`), so a branch whose CI has not started is not green. GitHub's auto-merge is not used: with no required checks it can merge before CI finishes or after it fails.
- **Never automerged**: service images, Immich, Ansible collections, the Proxmox provider, OpenTofu, the Go toolchain, Caddy modules, the docs site, pve-exporter, restic, every update with a SHA-256 next to it, and everything else not named in the automerge bullet above (tflint, Python, the runner image). The owner merges those after review; hosts still change only on the owner's run.
- **Hash-bearing updates** (Go, gitleaks, Grype, d2, conftest, `caddy_sha256`) are done on main by a commit that sets the version and its hash; Renovate then closes its PR. Nobody pushes to a Renovate branch (INC-005).
- **Alert**: `.github/workflows/renovate-alert.yml` posts one Discord message (v3 format) when `security` fails on a `renovate/*` branch (push run only). It runs on `workflow_run`, so GitHub runs main's copy of the file, holds no token (`permissions: {}`), uses no third-party action, and reads the webhook from the Actions secret `DISCORD_WEBHOOK_CI`: a webhook of its own in the alerts channel, not Alertmanager's, so it can be revoked alone. `security.yml` stays without secrets.

Why a new ADR, not another ADR-009 amendment: it reverses ADR-009's "never automerge" and adds the repo's first Actions secret, each with its own consequences; ADR-009 already carries several amendments.

## Consequences

- An automerged update lands on main without the owner's review. Accepted for this scope: the updates change only CI, actions are pinned by commit SHA, every release is at least 3 days old, CI holds no write token (R-021) and `security.yml` no secret. Each automerge is a merged PR from Renovate in the history (change record); the owner's `git pull --ff-only` before any host run (CM-01) brings it in.
- The repo now holds one Actions secret. On the free plan secrets cannot be scoped to an environment, so a workflow on any branch could read it, Renovate's included. Renovate can already push to main (R-051), so this adds little; worst case is spam in the alerts channel, fixed by deleting the webhook.
- CI's checkov and ansible-lint can move ahead of the admin PCs' copies without a reviewed PR; the pre-push gate pins only conftest and gitleaks (A-46), so a local result may differ until the PC is updated (checkov: run CI's version, as before).
- More PRs and CI runs: each Renovate PR runs `security` twice (push and pull_request) against the private repo's Actions minutes.
- A failing Renovate PR is now one dependency, not the whole week; the Discord message names the branch.
- To undo: set the two automerge rules to `false` (or delete them) in `renovate.json`; delete `renovate-alert.yml`, the secret and the webhook.
- **Update 2026-12-14** (owner, round part 69, E-200 addendum): the first Monday cycle showed that every Renovate PR fails `software-inventory.py --check`, because Renovate changes a pin but not the generated `docs/software-inventory.md`. The free Mend-hosted Renovate cannot run `postUpgradeTasks`, so it cannot regenerate the file. (1) The inventory shows `see source` as the version of GitHub Actions, checkov and ansible-lint, the updates this ADR automerges, so their PRs can pass and merge; the pinned line in `security.yml` holds the version and its git history is the change record. (2) Every update of any other component (service images, collections, provider, docs site, hash-bearing pins) is done on main like the hash-bearing updates above: one commit sets the pin and regenerates the inventory, and Renovate then closes its PR. Its PR stays red until then, by design, and the Discord alert is the signal. A minor or major update of an action, checkov or ansible-lint also passes the inventory check (the mask is per component), but is not automerged: its PR goes green and waits for the owner's merge. (3) `security.yml` no longer runs on `pull_request`: the push run already checks every PR commit (single user, no forks), so each Renovate PR now runs `security` once, not twice (GitHub Free, 2,000 Actions minutes a month for this private repo).
