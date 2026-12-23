---
name: playbook-run
description: Check and hand over an Ansible playbook run (host.yml, services.yml, update.yml, software-drift.yml). Use whenever a change needs a playbook run on a host.
---

# Playbook run: agent checks, owner runs

1. Commit, push and wait for CI green first: the CM-01 guard stops any run (even `--check`) unless the tree is clean and HEAD == local origin/main == GitHub's main (A-43). Remind the owner to `git pull --ff-only` on the PC they use.
2. Pick the limit and tags: smallest `--limit` that covers the change; host.yml config-only runs add `--skip-tags upgrade`. A limit with `terminal` runs from a PC, never on CT 121 (ADR-027 A7.6).
3. Give the owner the check command; the agent never runs it (ADR-027 A10):
   `cd ~/homelab-iac && git pull --ff-only && scripts/play <pb> <host>` (on CT 121 `play <pb> <host>`).
   It lists the commits since the last accepted SHA; the owner compares them with those approved in chat, then answers y.
4. Read the diff: a run on CT 121 is in `/var/log/homelab-runs` (newest file), from a PC the owner pastes the recap and the changed tasks. Say what changed and anything unexpected.
5. Then the same command with `--apply`. No new run 01:45–03:30, 04:15–04:50 or 06:00–07:00.
6. Afterwards: verify read-only (Loki, Grafana, Gatus, CI), then an evidence entry (skill `evidence-entry`) with times from git, Loki or the saved log, not estimates.
