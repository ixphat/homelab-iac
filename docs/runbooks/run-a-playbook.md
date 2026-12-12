# Run a playbook

Every change to a host goes through one of four playbooks, run by the owner from an admin PC: a check run first, then the real run. There is no automatic deployment ([ADR-011](../decisions/ADR-011-no-cd-by-design.md)).

## Before the run

1. The change is committed, pushed and CI is green on `main`.
2. The local clone is on that commit: `git pull --ff-only`, nothing uncommitted.
3. The clock is outside the no-touch windows, 02:00–03:30 and 04:15–04:50 Asia/Bangkok; don't start after 01:45 ([backup policy](../policies/backup-policy.md#no-touch-windows)).

The CM-01 guard, the first play of every playbook, stops the run, `--check` included, inside a no-touch window or unless the tree is clean and HEAD equals `origin/main` locally and on GitHub. CI status is not checked by the guard:

```yaml
- lookup('pipe', 'git status --porcelain') == ''
- lookup('pipe', 'git rev-parse HEAD') == lookup('pipe', 'git rev-parse --verify origin/main')
- lookup('pipe', 'git rev-parse HEAD') == lookup('pipe', 'git ls-remote origin refs/heads/main | cut -c1-40')
```

## Pick the playbook

| Playbook | Hosts | Use for | Extra flags |
|---|---|---|---|
| `services.yml` | Every guest | Service config, new guest, new role | `--limit <host>`; `--tags alloy` for log shipping only |
| `host.yml` | pve | Host config, storage, firewall, tokens, timers | `--become-password-file`; `--skip-tags upgrade` for a config-only run |
| `update.yml` | Every guest, one at a time | Package upgrades and version bumps, with snapshot and health check | `--become-password-file`; `--limit <host>` |
| `software-drift.yml` | Every host | Read-only compare with `software-baseline/` | `-e software_baseline_write=true` after a reviewed change |

Details: [playbooks and roles](../inventories/playbooks-and-roles.md).

## Check run

From the repo root on an admin PC, with the AI agent idle; the same line works in bash and fish:

```bash
cd ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit gatus --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock
```

For `host.yml` and `update.yml`, add `--become-password-file ../scripts/rbw-become-pass` (pve sudo). Without rbw: `ssh-add -t 30m ~/.ssh/id_ed25519`, `--ask-vault-pass` and `-K` ([rbw runbook](rbw.md#fallback)).

`--check` does not show the apt upgrade in `host.yml` (tag `upgrade`): a config-only change runs with `--skip-tags upgrade`, check and real run alike.

## Real run

Read the `--diff` output, then run the same line without `--check`. Keep `--diff` so the output records what changed.

## After the run

1. Confirm the result: Gatus at `status.ixphat.xyz`, no new alert in Discord, the role's own health check passed.
2. If packages or services changed, refresh that host's software baseline with `software-drift.yml -e software_baseline_write=true --limit <host>`, review the diff and commit it.
3. Add an evidence entry with the commit, the run's start and end times (from git and Loki, not estimates) and the result ([evidence log](../evidence-log.md)).

## When a run fails

| Situation | Action |
|---|---|
| CM-01 guard stops the run | Pull, push or wait for CI as the message says. Emergency only: `-e cm01_override='<reason>'`, then log a CM-01-E entry in [ITGC change management](../audit/itgc-change-management-2026-11.md) |
| `update.yml` health check fails | The snapshot `preupdate` is kept; the error prints the rollback and delete commands for that guest |
| Locked out of a guest | Remove its firewall table from a root shell on pve: `pct exec <id> -- nft delete table inet homelab` (VM 120: `qm guest exec 120 -- nft delete table inet homelab`) |
| Authelia down | [Break-glass](../incident-response.md#authelia-down-or-locked-out-break-glass) |
