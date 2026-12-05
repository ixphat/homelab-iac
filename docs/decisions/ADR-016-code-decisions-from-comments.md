# ADR-016: Small code decisions moved out of comments

- Status: accepted 2026-12-05 (owner, part 42 comment audit). Records decisions already in force; nothing changes on a host
- Date: 2026-12-05
- Related: E-172, ADR-004, ADR-010, CIS 4.1

## Context

The part 42 comment audit (E-172) found a few multi-line code comments that record a design choice, not a one-line reason. A reader of the code can't tell from such a comment whether it is a decision or a note, and nobody reviews it as a decision. Each one moves here; the code keeps a one-line pointer (`# ADR-016 Dn: <short why>`).

## Decision

### D1: update.yml survives a dropped SSH link

An upgrade can drop the SSH link (tailscaled restarting on CT 113 carries the session). Ansible skips `rescue` for an unreachable host, so the upgrade task sets `ignore_unreachable` and the reconnect that follows (`wait_for_connection`) decides: a link that stays down fails into `rescue`, never into a silent stop. `ansible/tests/update-unreachable.yml` proves it in CI (`ansible/update.yml`).

### D2: sshd is restarted, never reloaded

On socket-activated sshd (Debian 13 CTs), SIGHUP re-execs sshd, which then can't bind port 22 held by `ssh.socket`, and `ssh.service` dies (seen 2026-11-22 on CT 117, E-097). The handler restarts instead; Debian's `ssh.service` sets `KillMode=process`, so a restart keeps open sessions (`roles/base/handlers/main.yml`).

### D3: OpenTofu's Proxmox rights are scoped per path

`tofu@pve` gets `TofuVM` only on `/vms/<id>` of its VMs and `TofuNode` only on `/nodes/pve`, so those privileges never reach other guests. A deeper ACL replaces the one from `/`, so `TofuLXC` is repeated on each of those paths (`ansible/host.yml`).

### D4: Homepage reads Prometheus through Grafana

Homepage's Proxmox and Grafana cards run read-only PromQL through Grafana's datasource proxy with a Viewer service-account token. Prometheus stays on 127.0.0.1 (it has no auth) and the pve API stays firewalled (`roles/homepage/defaults/main.yml`; `scripts/test-comment-constraints.sh` checks the listen address).

## Consequences

- The code comments shrink to one line each with this ADR's ID; the reason lives here.
- A change to one of these choices updates this ADR first (append a dated note, don't rewrite).
