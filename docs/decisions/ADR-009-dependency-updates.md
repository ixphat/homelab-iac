# ADR-009: Dependency updates with Renovate (prepared, not enabled)

- Status: accepted 2026-11-21 (owner); **installed 2026-11-27 14:33** for `homelab-iac` only, Renovate only, mode scan and alert (E-138, R-051)
  - Before the install: enable after 2026-11-26 (deploy-heavy week first). `renovate.json` is in the repo; the Renovate app is **not installed**, so nothing runs yet. Update 2026-11-27: `renovate.json` adjusted for the install (at most 3 open PRs; the bpg/proxmox provider via the terraform manager, its `required_version` read left to the OpenTofu regex; the pve-exporter pip pin); the owner installs the app for this repo only (R-051), evidence in E-138
- Date: 2026-11-21
- Related: B-31, R-039, R-004, ADR-008, CIS 2.2, 7.3, 7.4, [vulnerability-management.md](../policies/vulnerability-management.md)

## Context

- Since B-31 every software pin is exact: images by tag + digest, apt/pip by version, downloads and self-built binaries by SHA-256, Ansible collections and the OpenTofu CLI by exact version, actions by commit SHA ([software-inventory.md](../software-inventory.md)). Exact pins only stay safe if someone bumps them. Today that is the owner, by hand, when a scan or a release note prompts it.
- The repo is private on GitHub's free plan, with no branch protection (R-039). Every change goes to main after the owner reviews it; nothing is applied to a host without `--check --diff` or `tofu plan` first.
- Many pins are not plain version strings: tag + digest on one line, a version next to a SHA-256 the owner pastes (Go toolchain, gitleaks, Grype, lokitool), Immich's digests that `update.yml --check` prints, Caddy's `caddy_sha256` that only a rebuild gives (ADR-008).

## Options

| | Dependabot | Renovate (Mend-hosted GitHub app) | Manual monthly bump |
|---|---|---|---|
| Cost | Free, built into GitHub | Free for this use | Owner time |
| Covers | github-actions, Go modules, Docker in Dockerfiles/compose files, Terraform; **not** Ansible role defaults, Jinja compose templates, `curl` URLs in workflows or `required_version` | All of those via regex managers, plus ansible-galaxy and digest pins (`tag@sha256`) | Whatever the owner remembers |
| Checksums next to a version | Not updated | Not updated (PR fails CI until pasted, which is the safe failure) | By hand |
| Schedule and grouping | Weekly; groups per ecosystem | Any schedule, one grouped PR | Monthly |
| Access it needs | Built in | App install with read/write on contents, PRs, issues (Dependency Dashboard), workflows; scoped to selected repos | None |
| Trust added | GitHub only | Mend (third party) gets write access to this repo | None |
| Merge | PRs, owner merges | PRs, owner merges; automerge off | Commit to main |

## Decision (recommended)

**Renovate, PRs only, no automerge, one grouped PR every Monday after the image scan** (09:00–17:00 Bangkok, after the 08:00 scan). Dependabot can't see most of this repo's pins (they live in Ansible defaults and workflow `curl` lines), so it would cover only actions and Go modules. A manual monthly bump is the fallback and remains the process until the owner enables Renovate.

What `renovate.json` does (tested 2026-11-21 with `renovate-config-validator` and an offline `--platform=local --dry-run=extract`, Renovate 44.257.6, every pin below extracted once):

- **Images** `*_image: name:tag@sha256` in role defaults: tag and digest together
- **Immich**: `immich_version` only; the owner pastes the two digests that `update.yml --check` prints (existing process). Immich's Postgres and Valkey stay disabled: they follow Immich's release compose
- **Go toolchain** (`caddy_go_version`, `gatus_go_version`) and `caddy/go.mod` direct requires (with `go mod tidy`)
- **CI tools**: actions by SHA and `tofu_version` / `tflint_version` (github-actions manager), gitleaks and Grype release URLs, checkov and ansible-lint (`pip ==`); lokitool disabled (it must match `monitoring_loki_version`)
- **Ansible collections** (`requirements.yml`) and **OpenTofu** `required_version`

Not covered on purpose: apt versions (Authelia, Grafana, Loki, Alloy) and the self-built Gatus tag, which need a host check or a rebuild; the unpinned installers still in B-31.

## Consequences

- PRs that touch a checksum or a self-built hash **fail CI until the owner updates the hash**: Go toolchain SHA-256, gitleaks/Grype `sha256sum -c` lines, `caddy_sha256` after a `go.mod` bump (ADR-008 rebuild). This is the intended fail-closed behaviour, not a bug. Untested until the first real PR: whether Renovate rewrites the version in both places of a release URL (`/v8.30.1/gitleaks_8.30.1_…`); CI's checksum step catches it if not.
- A merged PR changes the repo, not the hosts. Hosts change only on the owner's next `update.yml` / `services.yml` run, after `--check --diff`, as today.
- Mend's app gets write access to the repo. With no branch protection (R-039) it could push to a branch, not to main unless a PR is merged; the owner is still the only one who merges. Revoke at any time in GitHub → Settings → Applications.
- Dependency Dashboard opens one issue in the repo listing pending updates.
- **Correction 2026-11-27** (advisor): the bullet above that says the app could push "to a branch, not to main unless a PR is merged" is wrong. Without branch protection ([R-039](../risk-register.md#r-039)) the app, with write access to code (contents), can push to main directly. The permissions actually granted are those recorded in E-138 (also checks, commit statuses, read on administration), wider than the Options table. See [R-051](../risk-register.md#r-051)
- **Update 2026-11-27** (advisor): `minimumReleaseAge` 3 days. Renovate proposes a release only once it is 3 days old, so a hijacked release that is pulled within days never reaches a PR. An update with no release date (e.g. some image tags) waits on the Dependency Dashboard until the owner ticks it
- **Update 2026-12-13** (owner, round part 63): amended by [ADR-024](ADR-024-renovate-automerge-ci-alert.md). One PR per dependency instead of one grouped PR, automerge for CI-only patch and digest updates once every check is green, Dashboard approval for pins that must match the admin PCs, a Discord alert when CI fails on a Renovate branch. The release URL test above: Renovate rewrote the version in both places (`/v0.11.0/d2-v0.11.0-…`, PR #3, E-200)
- **Update 2026-12-27** (owner, round part 106): the Ansible collections come from their official GitHub repositories, not from Ansible Galaxy, which answered 503 from 2026-12-26 on. Each is pinned by commit, with the version in a comment. The URL must be the entry's `name`: with `name` + `source`, a second `ansible-galaxy` install stops with "Non integer values in LooseVersion". Every install fetches all four again (about 15 seconds). They are the same files as the Galaxy releases, except the generated `FILES.json` and `MANIFEST.json`; `community.docker`'s one dependency is listed too, or the install would ask Galaxy for it. Renovate updates commit and version together through a regex manager (`github-tags`) in place of its ansible-galaxy manager, still 3 days old at least, now counted from the tag or GitHub release date. A new dependency of a collection must be added by hand; no check finds a missing one, and Galaxy, when it is up, would then supply its newest version unpinned

## Enabling it (owner, when decided)

1. Install the Renovate app from https://github.com/apps/renovate, **Only select repositories → `homelab-iac`** (not all repositories).
2. Renovate opens an onboarding PR only if no config exists; `renovate.json` is already on main, so it starts on the next Monday window. Check the Dependency Dashboard issue that appears.
3. Review the first grouped PR by hand: every image digest against the registry, every hash updated, CI green.
4. Record the decision here (status → accepted) and an evidence entry.

To stop: uninstall the app; delete `renovate.json` if it should not come back.

## Open items

- Owner installs the Renovate app for this repo only (step 1 above) after the admin PC session of 2026-11-24..26. Done 2026-11-27 (E-138)
