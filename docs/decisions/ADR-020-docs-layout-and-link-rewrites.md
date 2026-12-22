# ADR-020: Docs move into folders by purpose; links follow the move

- Status: accepted (owner, 2026-12-12, round part 53)
- Date: 2026-12-12
- Supersedes: the part 39 practice (E-167) that a file the evidence log links to is never moved
- Related: E-167, `scripts/check-md-links.py`, ITGC-CM-01

## Context

`docs/` had 20 loose files at its root (policies, inventories, registers, a threat model, generated reports, one config file), and `docs/runbooks/` mixed standing procedures with finished one-offs. File names were already consistent (lowercase with hyphens, or an `ADR-nnn-`/`INC-nnn-` prefix); placement was the problem. Under the part 39 practice a file the append-only evidence log links to could never move, so the layout could never be fixed.

Research: [Diataxis](https://diataxis.fr/how-to-use-diataxis/) (restructure in small steps, no empty category folders), [Google file names](https://developers.google.com/style/filenames) (lowercase, hyphens), [GitLab redirects](https://docs.gitlab.com/development/documentation/redirects/) (stub at the old path). A docs site generator such as VitePress can map Diataxis categories in its sidebar config, so folders need not carry those names.

## Decision

1. Docs live in folders named for their purpose: `policies/`, `inventories/`, `security/`, `runbooks/` (standing only), `archive/` (finished one-offs), plus the record folders already there. The `docs/` root keeps only the index and naming rules (`README.md`, `CONTRIBUTING.md`, added in this round after the moves), the registers (evidence log, risk register, CIS assessment and backlog), their generated views, and the files listed under Not moved.
2. A move is `git mv`, and every link to the moved file is updated to the new path in the same commit, the evidence log included. No stub is left at the old path: a stub would make git record an add instead of a rename (`git log --follow` loses history) and clutter the root.
3. Evidence content is otherwise not edited: in the evidence log only link targets change; link text and plain-text paths stay as written, because they record what was true then.
4. `scripts/check-md-links.py` and the normal gate prove every link resolves after a move.

## Moves (round part 53)

`backup-policy`, `data-management`, `data-disposal`, `vulnerability-management` to `policies/`; `inventory` (renamed `asset-inventory`), `data-inventory`, `crypto-inventory`, `router-baseline` to `inventories/`; `threat-model`, `pve-firewall-plan` to `security/`; `runbooks/on-site-session-2026-11-22` (renamed 2026-12-22, E-217) and `runbooks/tailscale-policy-b57` to `archive/`.

## Not moved (reason)

- `incident-response.md`, `log-management.md`, `zero-trust-gap-assessment.md`: named in comments of files Ansible renders onto hosts; move them when those templates next change.
- `tailscale-policy.hujson`: config, not a doc; read by CI (`tailscale-policy-check.py`) and named in Ansible and in the Fedora PC's installed `rest-server.service`.
- `vuln-triage/ignore.md`: read by the image scan gate.
- `runbooks/pve-upgrade-b42.md`: the only pve upgrade procedure; stays until the next pve upgrade (owner).

## Consequences

Every link in the repo points at the current path and history follows each file. Outside links to an old GitHub file URL return 404, accepted.
