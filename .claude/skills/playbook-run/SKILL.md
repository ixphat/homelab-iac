---
name: playbook-run
description: Check and hand over an Ansible playbook run (host.yml, services.yml, update.yml, software-drift.yml). Use whenever a change needs a playbook run on a host.
---

# Playbook run: agent checks, owner runs

1. Commit, push and wait for CI green first: the CM-01 guard stops any run (even `--check`) unless the tree is clean and HEAD == local origin/main == GitHub's main (A-43). Remind the owner to `git pull --ff-only` on the PC they use.
2. Pick the limit and tags: smallest `--limit` that covers the change; host.yml config-only runs add `--skip-tags upgrade`. On CT 121 (`hostname` = terminal), refuse any run whose limit includes `terminal`: it starts from a PC (ADR-027 A7.6).
   Before `rbw unlock` the owner runs `scripts/host-run-check.sh <last approved SHA>` (on CT 121 `host-run-check`) and compares each SHA with those approved in chat (ADR-027 #6, A5).
3. Give the owner the check command (the agent cannot start an ssh-agent or read rbw):
   `cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook <pb>.yml --limit <host> --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock`
   host.yml and update.yml add `--become-password-file ../scripts/rbw-become-pass`.
4. Read the pasted diff: only the expected files and tasks change. Say what changed and anything unexpected.
5. Then give the same command without `--check --diff` for the owner to run. Never inside 02:00–03:30 or 04:15–04:50.
6. Afterwards: verify read-only (Loki, Grafana, Gatus, CI), then an evidence entry (skill `evidence-entry`) with times from git/Loki, not estimates.
