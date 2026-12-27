# ADR-014: Continuous compliance monitoring without n8n

- Status: accepted 2026-11-28 (advisor decision: controls = timers + CI, not n8n); C1, C3, C4 built 2026-11-28 (B-61, E-150), C2 is B-52; n8n comes as a reporting layer only, B-63 ([ADR-015](ADR-015-n8n-control-report.md))
- Status update: C1 on 2026-11-28 (E-150)
- Status update 2026-11-28 (B-66, A-12, E-155): exact C3 gate scope. The Monday run **fails** only on: a Critical with fix state `fixed` and no unexpired row in `docs/vuln-triage/ignore.md`; an expired row; a row with a bad basis or date; an N/A row without a link to an existing triage note; a failed scan; no images listed; a missing or empty ignore.md. It **warns** (every run, never fails) once per image on fixable Highs whose fix grype first observed more than 30 days ago (the reachable-component High SLA; the gate can't tell reachable from internal, whose SLA is 90 days). Not checked by CI: Critical/High SLA timing beyond that, Mediums, Lows, unfixed CVEs and KEV; those stay with the monthly human check ([vulnerability-management.md](../policies/vulnerability-management.md)). Push and PR runs report the same problems as warnings
- Status update: C2 on 2026-12-28 (B-52, E-246)
- Date: 2026-11-28
- Related: ADR-011, B-48, B-52, B-53, B-57, R-028, R-039, R-040, R-041, R-042, ITGC-AM-01 (AM-08, AM-10), [vulnerability-management.md](../policies/vulnerability-management.md), CIS 4.1, 7.2, 8.2

## Context

- The question: should an automation tool (n8n) run scheduled compliance checks, so that controls tested by hand today are tested on a timer and leave evidence (continuous compliance monitoring, CCM)?
- There is no backlog item for CCM yet. B-48 is the shared Discord alert sender; the checks below would use it once it exists.
- Already automated, so not repeated here:

| Area | What runs today | Where |
|---|---|---|
| Uptime, certs, DNS, failed jobs, auth failures | Prometheus + Alertmanager → Discord; Loki ruler (sudo, pve SSH, Authelia) | CT 116 |
| Status | Gatus | CT 117 |
| Backups, disks, drift on known risky cases | `homelab-check` daily on pve: vzdump and Immich dump ages, off-site backup stamp < 48 h, thin pool, apt timer, `alloy` groups, B-43 firewall, Grafana token and apt key expiry | pve |
| Sync and VM 120 | `syncthing-check` daily | VM 120 |
| Missed runs | healthchecks.io dead-man pings for every timer job and vzdump | SaaS |
| Off-site repo health | `offsite-check` weekly (prune + `restic check` 5%) | VM 120 |
| Repo | CI on every push and Monday: gitleaks, checkov, ansible-lint, Grype image scan (report-only), roadmap overdue job (B-53) | GitHub |
| Dated items | Roadmap generator: risk expiries (R-040–R-042 expire 2026-12-21), reviews, quarterly checkups; the Monday job fails when one is overdue | GitHub |

## Candidate checks

| # | Check | Manual today? | Verdict |
|---|---|---|---|
| C1 | Tailscale live policy = `docs/tailscale-policy.hujson` | Yes: screenshots in ITGC-AM-01 AM-08 and at each policy save | **Build** |
| C2 | Access drift: pve users, tokens, ACLs, every `authorized_keys` vs the repo | Yes: quarterly review; gap AM-10-E1 | **Build** (already B-52) |
| C3 | Vulnerability SLA: a Critical with a fix in a pinned image | Yes: monthly read of the Grype summary; CI stays green whatever it finds | **Build** |
| C4 | Due-soon warning for dated items (risk expiries, quarterly reviews) | Partly: the Monday job fails only once a date is past | Optional |
| C5 | restic snapshot freshness and count | No | **Skip**: freshness is the 48 h stamp, healthchecks and JobFailed; integrity is the weekly `restic check`; a count adds nothing they miss |

### C1: Tailscale policy drift

- **Source**: Tailscale API `GET /api/v2/tailnet/-/acl` (JSON), compared with the repo file parsed by the same code as `scripts/tailscale-policy-check.py` (comments dropped, so the AM-08 comment-only difference is not a finding).
- **Credential**: a Tailscale OAuth client (trust credential) with scope **`policy_file:read`**. Tailscale offers read-only scopes: `policy_file:read` reads and validates the policy but can't change it (`policy_file` is the write scope). Tailscale's docs list `devices:core:read` and `devices:posture_attributes:read` as required with it: confirm in the console when creating it, and add nothing else. The client secret does not expire; each run trades it for a 1 h access token. Secret in ansible-vault → root-only env file, as `/etc/healthchecks.env`.
- **Runs**: inside `homelab-check` on pve, daily 08:00. pve already has outbound HTTPS and the repo file can be copied there by `host.yml`.
- **Output**: a `homelab-check` message → Discord on any difference **or** on an API error (fail closed). The run is logged in journald → Loki (30 days) and pings healthchecks.io.
- **Mapping**: CIS 4.1, 4.4, 6.4; CSF PR.PS-01; ISO 8.9, 8.20. Turns AM-08's "live policy = repo copy" from a quarterly observation into a daily test.
- **Failure signal**: Discord message naming the first differing key; missed run = healthchecks.io.

### C2: Access drift (B-52)

- **Source**: `pveum user list`, `pveum user token list`, `pveum acl list`, and `ssh-keygen -lf` over every `authorized_keys` on pve and the guests (`pct exec`, `qm guest exec 120`), compared with lists that `host.yml` renders from the inventory.
- **Credential**: none new: `homelab-check` already runs as root on pve.
- **Output, mapping, failure signal**: as C1; CIS 5.3, 6.2, 8.2; CSF PR.AA-05; ISO 5.18, 8.2. Closes AM-10-E1.

### C3: Vulnerability SLA in CI

- **Source**: the Monday `image-scan` job. Add a second Grype pass per image with `--only-fixed` that flags any Critical.
- **Credential**: none (public registries).
- **Output**: decision for the advisor: (a) the job fails, so GitHub mails the owner, or (b) a `::warning` only, which notifies nobody. (a) is recommended: a Critical with a fix in a pinned image is a 7 or 30 day SLA item, so a red Monday run is the right signal; an accepted exception is skipped by an ignore file that names the risk ID and its expiry.
- **Mapping**: CIS 7.2, 7.4; CSF ID.RA-01; ISO 8.8.
- **Failure signal**: red scheduled run with the image and CVE in the job summary.

### C4: Due-soon warning (optional)

- Monday job also renders the roadmap `--as-of` today + 14 days and fails, or warns, when an item enters that window. R-040–R-042 would show from 2026-12-07. Small, no secret. Optional because the monthly vulnerability check already names them.

## Decision

**Build C1–C3 (C4 optional) as plain code: `homelab-check` on pve for C1 and C2, the Monday CI job for C3 and C4. No n8n.**

### Why not n8n

1. **Same results, more attack surface**: n8n would add a Node.js web app with a UI, a credential store and code nodes. It had two CVSS 10 flaws in January 2026 (CVE-2026-21858 unauthenticated file read, chained with CVE-2025-68613 to remote code execution, public exploits). The checks themselves are a few API calls and diffs.
2. **C2 can't run there without new rights**: access drift needs `pveum` and `pct exec` on pve. n8n on VM 120 would need a PVE token or SSH into pve, a new path into the most valuable host. In `homelab-check` it needs nothing new.
3. **Everything as code already**: timers, scripts and CI are in the repo, linted and reviewed. n8n workflows are JSON exported from a UI; keeping them free of UI-only drift needs an import step and a check.
4. **Credentials in one place**: n8n would hold every CCM credential in one database on the Docker host, next to the apps. The plan above keeps the one new secret (C1) on pve, readable only by root, who already controls everything.
5. **RAM and upkeep**: one more pinned image, backup, Renovate PR stream and CVE watch for a single user.

### Why not all in CI

C3 and C4 need no secret, so CI fits. C1 in CI would put a Tailscale secret into GitHub Actions secrets, against ADR-011 ("CI holds no secret"), on a repo without branch protection (R-039). Tailscale's GitHub workload identity (no stored secret) could avoid that; not verified here, so pve is the proposal.

### ADR-011 consistency

Every check reads; none deploys or changes a host. The only new credential is read-only. CI still holds no secret.

## Evidence

- C1, C2: `homelab-check` writes one line per run to journald (Loki keeps 30 days) and pings healthchecks.io (run history). At each quarterly review the owner exports the healthchecks.io history and a Loki count of drift messages for the quarter into `docs/evidence/`.
- C3, C4: scheduled CI runs (GitHub keeps logs 90 days); the monthly vulnerability check links the run.

## Costs and risks

- C1's OAuth client secret on pve: a leak lets someone read the tailnet policy (tags, grants, tests), no change. Listed in inventory 5.1 as a service credential and in the quarterly review (AM-06). No new risk entry proposed.
- `homelab-check` grows; B-48 (shared sender) and B-36 (4) (refactor) become more useful.
- C3 can turn the Monday run red for a CVE with no reachable path. The ignore file with risk ID and expiry handles it, and that file is itself evidence.

## If n8n is chosen anyway

Superseded 2026-11-28 by the decision below: n8n runs no checks. Kept as the design input for ADR-015. Only read-only checks, under these rules:

- **Where**: VM 120, own compose role (`roles/n8n`), listed in `docker_apps`; not its own CT (Docker apps live on VM 120).
- **Auth**: `n8n.ixphat.xyz` via Caddy with `auth: true` (Authelia forward_auth, two_factor) plus n8n's own owner account with MFA; public API off; no webhooks published.
- **Hardening**: `N8N_ENCRYPTION_KEY` from vault; community packages off; Code and Execute Command nodes excluded (`NODES_EXCLUDE`); diagnostics and version notifications off; non-root uid; no docker.sock, no SSH key, no vault password, no PVE token with write rights.
- **Workflows as code**: exported JSON in `roles/n8n/files/workflows/`, imported by Ansible (`n8n import:workflow`) on every run, so a UI edit is overwritten; CI checks the JSON parses.
- **Image**: tag + digest pinned in role defaults, Renovate digest PRs (ADR-009), Grype in CI.
- **Backup**: `app-backup` SQLite `.backup` timer, as the other apps.
- **Network**: inbound only from Caddy (DOCKER-USER); outbound HTTPS only.
- **RAM**: about 0.5 GB; VM 120 has room.
- **Cannot do C2** without a pve credential (see Why not n8n, point 2).

Draft risk, to add to the register only if n8n is accepted:

> **R-nnn (future, number given when added) n8n automation server on VM 120 holds the CCM credentials (ADR-014)**
> - **Asset**: the read-only API credentials (Tailscale policy, any later ones) and the n8n database
> - **Threat**: n8n flaw (two CVSS 10 in January 2026) or stolen session gives code execution in the container and every stored credential
> - **Weakness**: web UI with code-capable nodes; credentials decryptable with the key in the container's env
> - **Score**: inherent L3 × I3 = 9, residual L2 × I2 = 4
> - **Controls**: Authelia forward_auth + n8n MFA, code nodes excluded, read-only credentials only, digest pin + Grype + Renovate, inbound only from Caddy, no docker.sock
> - **Treatment**: accept; review with the register

## Rollback

Nothing is built. If built as proposed: remove the C1 block and env file from `host.yml`, revoke the OAuth client in the Tailscale console; revert the CI steps.

## Open decisions (advisor)

1. Accept the recommendation (no n8n) or choose n8n.
2. C1 on pve (proposed) or in CI with a secret or Tailscale workload identity.
3. C3: fail the Monday run (proposed) or warning only.
4. C4: build or skip.
5. Open a backlog item for C1, C3, C4 (B-52 already covers C2).

## Decision 2026-11-28 (advisor)

Appended 2026-11-28; the sections above are unchanged except the status line, the *Decision* heading and a note under *If n8n is chosen anyway*.

- **Accepted**: the controls are C1–C3 (C4 optional) as timers and CI, as in *Decision*. n8n runs none of them.
- **n8n, for the owner's automation experience, as a read-only reporting layer only**: B-63 in the [CIS backlog](../cis-ig1-assessment.md#prioritized-backlog), design in a future ADR-015, where a future R-nnn is drafted. It consumes existing outputs (repo evidence and roadmap, Loki, CI status) and sends a weekly compliance digest and reminders to Discord. It holds no pve, Tailscale, B2 or SSH credential, so the C2 argument above does not apply to it.
- Open decisions 2–5 settled: C1 runs daily in `homelab-check` on pve (GitHub workload identity noted as an unverified alternative); C3 fails the Monday run; C4 is built as a 14-day warning; the build is B-61. C2 stays B-52. Policy as code in CI is a separate item, B-62.

## Build notes 2026-11-28 (B-61, round part 23)

Appended; the sections above are unchanged. Where the build differs from the design:

- **C3**: no second Grype pass. `scripts/scan-images.sh --gate` reads the same JSON and flags each Critical whose fix state is `fixed`. The ignore file is [`docs/vuln-triage/ignore.md`](../vuln-triage/ignore.md), one row per vulnerability and image:tag. Its basis is not only a risk ID: today's scan has fixable Criticals that are **N/A** (triaged false matches or unused code, expiry = next quarterly risk review 2027-02-15) or inside their **SLA** (internal images, expiry = the SLA due date, not an exception). Rows with R-040–R-042 expire 2026-12-21 with their risks. An expired row, a malformed row or a failed scan also fails the gate. Push and PR runs print the same findings as warnings and stay green.
- **C3, first finding**: ffmpeg CVE-2026-135736 and CVE-2026-135743 (immich-machine-learning v3.4.1), fixable, not in the 2026-11-21 triage. Logged as SLA rows (internal, 30 days, due 2026-12-28) for the monthly check to triage.
- **C4**: no second render. The Monday step already renders the roadmap as of the run day; each *Next 14 days* row becomes a `::warning::` annotation. Rows dated *after* are start dates, not deadlines, so they are left out. Tested with `--as-of 2026-12-10` (R-040–R-042 warned, exit 0) and `--as-of 2026-12-22` (overdue fails as before).
- **C1**: prepared, off (`homelab_check_tailscale_policy: false`) until the OAuth client exists. Tailscale's [trust credentials reference](https://tailscale.com/kb/1623/trust-credentials) (fetched 2026-11-28, now served at `tailscale.com/docs/reference/trust-credentials`) confirms: `policy_file:read` needs `devices:posture_attributes:read` and `devices:core:read`; access tokens last 1 h ([OAuth clients](https://tailscale.com/kb/1215/oauth-clients)). The alert names every differing top-level key, not only the first. The live API's JSON shape is unverified until the first run: a key that Tailscale adds by itself would show as a difference, to be handled then.
- **C1 live 2026-11-28** (E-150): flag on; the first `homelab-check --test` read the live policy and found it equal to the repo file, so the API's JSON adds no keys of its own.

## Build notes 2026-12-24 (B-76, B-63, round part 95)

Appended; the sections above are unchanged.

- **Results that can be read**: until now `homelab-check` was silent when all was well, so "no message" could mean passed, crashed or never started. It now also writes one result per check for Prometheus (kept 90 days): passed, failed or could not run, with the time of the last real run. How it works and how to add a check (next: C2, B-52): [monitoring](../concepts/monitoring.md#results-per-check).
- **Unchanged**: the Discord messages and the exit code; a test compares both with the script from before this change. The healthchecks.io ping depends only on the exit code, and its unit was not touched.
- **Control numbers**: only the CIS numbers, in `homelab_checks` (group_vars). CSF and ISO follow from them through the mappings in `docs/compliance/`. An empty list means that no record in this repo maps the check, or that the check alone does not prove a safeguard (`firewall-takeover`: it does not test that pve's firewall is on).
- **Why**: a later report (B-63) can only read results that exist. It must count anything but a fresh "passed" as not passed.

## Build notes 2026-12-27 (C2, B-52, round part 109)

Appended; the sections above are unchanged. Plan and limits approved by the owner in chat on 2026-12-27.

- **Two checks, not one**: `access-unknown` (there, but not in the code: Urgent) and `access-missing` (in the code, but not there: Read later). Both run daily in `homelab-check`; `--access` prints the comparison without a message.
- **What is compared**: Proxmox accounts, tokens, groups, own roles and rights; on pve and every guest the accounts that can log in, a second account with user ID 0, empty passwords, members of `sudo`, `docker` and equal groups, sudo rules, every account's SSH key files, and SSH settings that would read keys from another place. A guest that is not in the inventory is reported too.
- **Where the list comes from**: the variables that the roles use themselves (`base_*`, `terminal_user`, `pve_accounts`, `pve_tokens`, `pve_custom_roles`, `pve_acls`), so there is no second list by hand. `host.yml` renders it to `/etc/homelab-access.json`, root only. By hand in the check: Debian's own accounts and sudo lines, the sudo rule of Debian's cloud image, and pve's own node key.
- **How pve reads a guest**: `pct exec` for containers, the guest agent for VMs, as the other checks do. No new key, account or port. pve never opens a file inside a guest by its path, because a link planted there could point at a file of pve.
- **A guest's answer is hostile text**: it is cut into fields and compared, never run; limited in time and size; names lose every odd character; at most 20 lines per machine. Discord shows only the machine, by the name from the inventory. Account and label are in the log. Key text, fingerprints and password fields are in neither; the password field does not even leave the guest.
- **Never "all fine" by mistake**: a list that is missing, empty, broken or readable by others, a machine that does not answer, or an answer that is cut short gives "Couldn't check", and an open finding is then not called resolved.
- **Limit 1, a guest can lie**: root on a guest can fake the answer of that guest, and so hide an account or key there. It cannot change the answer of pve, of Proxmox or of another guest. Root on pve can change the check itself.
- **Limit 2, one look a day**: access that is made and taken away again between two checks is not seen. The login alerts and the logs in Loki are the only trace of it.
- **No product for privileged access, no session recording**: for one person they would add a system to protect, and no second pair of eyes.
- **Not covered**: GitHub, Tailscale accounts and the accounts inside the apps. They stay in the [quarterly review](../inventories/asset-inventory.md#53-dormant-accounts-quarterly).
