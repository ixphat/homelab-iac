---
paths:
  - "ansible/host.yml"
  - "ansible/update.yml"
  - "ansible/roles/base/**"
  - "ansible/roles/firewall/**"
  - "ansible/roles/*/tasks/timer*.yml"
  - "ansible/tests/**"
  - "docs/security/pve-firewall-plan.md"
---

# pve host, firewall, timers, alerts

Human doc: [pve-firewall-plan](../../docs/security/pve-firewall-plan.md), [ADR-007](../../docs/decisions/ADR-007-ct-sudo-user.md), [pve-upgrade-b42](../../docs/runbooks/pve-upgrade-b42.md), [inventory](../../docs/inventories/asset-inventory.md)

- pve admin only via the tailnet (B-10): Tailscale on pve (`tag:pve`), GUI https://pve.<tailnet>.ts.net (tailscale serve); Ansible and OpenTofu use that name. pve firewall (`pve_firewall_enabled`) drops 22/8006 from the LAN except .16; console recovery `pve-firewall stop`. /etc/pve refuses Ansible's copy, so host.yml stages files in /root/pve-firewall and `cat`s them in.
- host.yml config-only runs need `--skip-tags upgrade` (`--check` hides the upgrade).
- pve updates: unattended-upgrades Debian-Security only (no PVE repo, no reboot) + Tailscale origin, same files as the guests via roles/base `tasks_from: updates` (never the whole base role on pve: its keys task is for guests); `upgrade-result` (ExecStopPost, B-77) logs each run's verdict and on pve pings healthchecks `apt-daily-upgrade` or `apt-daily-upgrade/fail`. phat's password is create-only (`update_password: on_create`).
- Time zone Asia/Bangkok everywhere (roles/base `timezone.yml`, `homelab_timezone`; pve via `tasks_from`): timers are local time. Immich dumps 02:00, app backups 02:30/02:35, Seafile dumps 02:40, vzdump 03:00, checks 08:00.
- Guests: SSH keys from `phat_ssh_keys`, plus `terminal_ssh_keys` except on CT 121, via roles/base (exclusive). Guest SSH only from CT 113 (B-58) and CT 121 (ADR-027 #8, A14).
- Alerts → Discord (two webhooks in vault, B-134): PVE target `discord` (create-only, delete in GUI to change its webhook) + matcher `discord-alerts` (one rule `warning,error`; two rules would both have to match), and `homelab-check` on pve 08:00: data disk or local-lvm thin pool data/metadata >85%, a guest without a vzdump <2 days, an Immich instance without a DB dump <2 days (off on purpose: without any, B-132), Prometheus/Alertmanager unhealthy, apt-daily-upgrade.timer or smartd inactive (B-128: host.yml owns `/etc/smartd.conf`, a missing disk stops smartd on purpose), user alloy in another group than systemd-journal, Grafana homepage token (B-13) within 30 days of 2027-11-16, Grafana apt key within 30 days of 2027-08-22, the self-signed Authelia and Loki relay certs within 90 days (read via `pct exec`) or pve's tailnet cert within 14 days (B-79), an `nftables` line in host.fw or any nft table (B-43), no off-site backup on VM 120 in 48 h (ADR-012), Tailscale policy drift (B-61), on Mondays (or `--drift`) software drift of every host against `ansible/software-baseline/` copied to pve by host.yml (B-98), access that differs from the code (B-52: `ansible/files/homelab_access.py`, list rendered by host.yml, so a new account or key needs host.yml before services.yml; `--access` only prints). `--test` sends one message to each channel.
- Results for Prometheus (B-76): every homelab-check run writes one result per `homelab_checks` row (group_vars) to pve's node_exporter textfile folder; only `passed <name>` as a check's last line makes it a pass. How to add a check: docs/concepts/monitoring.md. Test: `scripts/test-homelab-check.sh`; a wanted change of the Discord text also changes `ansible/tests/homelab-check-discord.txt`.
- Dead man's switch (healthchecks.io → email + ntfy, not Discord): homelab-check, syncthing-check and timer.yml jobs ping `hc-ping.com/<vault_healthchecks_ping_key>/<unit name>` after success (ExecStartPost, key in root-only /etc/healthchecks.env). vzdump hook (`--script /usr/local/sbin/vzdump-hook`, host.yml) pings `vzdump/start`, then `vzdump` only if every guest succeeded, else `vzdump/fail`; Alertmanager's Watchdog pings `watchdog` every 5 min. New timer job = add a check with the same slug. node_exporter's systemd collector + JobFailed alert on failed *-check/*-backup units.
