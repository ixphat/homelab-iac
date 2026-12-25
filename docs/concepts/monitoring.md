# Monitoring and alerts

CT 116 runs Prometheus, Alertmanager, Grafana and Loki (`roles/monitoring`). Every alert ends in Discord; the monitoring stack itself is watched from outside through healthchecks.io.

| Signal | Source | Store | Retention |
|---|---|---|---|
| Metrics | Exporters and probes, scraped by Prometheus | Prometheus on CT 116 | 90 days or 8 GB |
| Logs | journald on every host, shipped by Alloy | Loki on CT 116 | 30 days |
| Site status | Gatus, CT 117 | Gatus SQLite | Status history only |
| Daily checks | `homelab-check` on pve, `syncthing-check` on VM 120 | Both post to Discord; `homelab-check` also writes one result per check to Prometheus | As metrics |

## Metrics

| Job | Target | Covers |
|---|---|---|
| `pve` | Proxmox API via pve-exporter (read-only `PVEAuditor` token) | CPU, memory, disk and up/down of pve and every guest |
| `node` | node_exporter on pve and VM 120 | Host detail, failed systemd units |
| `blackbox` | `https://<name>.ixphat.xyz` for every `caddy_proxies` entry that is not `paused` | Site reachable through Caddy, certificate expiry |
| `blackbox-dns` | AdGuard Home, port 53 | Local records answer correctly |
| `blackbox-loki` | Loki and Alloy's push relay | Log pipeline ready |
| `authelia` | CT 118 port 9959 | Login metrics |
| `prometheus`, `alertmanager` | CT 116 loopback | The stack itself |

The site list is not maintained here: the `blackbox` job reads `caddy_proxies`, so a new site is probed from its first deploy.

```yaml
  - job_name: blackbox
    metrics_path: /probe
    params: { module: [https_2xx] }
    static_configs:
      - targets:
{% for p in caddy_proxies if not p.paused | default(false) | bool %}
          - https://{{ p.name }}.{{ proxy_domain }}{{ p.probe | default("") }}
{% endfor %}
```

### Results per check

`homelab-check` ends each run by writing `/var/lib/prometheus/node-exporter/homelab-check.prom` on pve; node_exporter there serves it (B-76). The Overview dashboard shows it in the table *Daily checks*.

| Metric, one per `check` | Value |
|---|---|
| `homelab_check_result` | 1 passed, 0 failed, -1 could not run (crashed before it, skipped, switched off or unreadable), 3 off on purpose: an [Immich instance](../runbooks/immich-on-demand.md) that is off and still has a dump. The dashboard shows an old 1 or 3 as 2, "too old" |
| `homelab_check_last_run_timestamp_seconds` | When the check last passed, failed or found "off on purpose"; missing if it never did |
| `homelab_check_max_age_seconds` | When that is too old: 26 h, `software-drift` 170 h (Mondays only) |

- A pass (1) counts only while its age is below the maximum. 3 is never a pass.
- No finding, address or secret is in the metrics; what is wrong stays in Discord.
- **Add a check**: a row in `homelab_checks` (group_vars) with its CIS numbers, then in the script `failed <name> "<Discord text>"` for a finding, `unsure <name> "<Discord text>"` when it could not look, and `passed <name>` as its last line. Until that last line runs, the result is "could not run". Add the name to the list in `scripts/test-homelab-check.sh` and run it.
- **Switch a check off for good**: also remove its row, or `CheckResultsOld` fires after 26 h.

## Logs

Alloy (`roles/alloy`, inventory group `alloy`) reads each host's journal and pushes it over HTTPS to a push-only relay on CT 116; Loki itself listens on loopback, so senders cannot query or delete logs. Query values, bearer tokens and API tokens are redacted on the host before shipping. Details: [log management](../log-management.md), [ADR-004](../decisions/ADR-004-central-logs-loki-alloy.md).

## Alert rules

Prometheus rules: [roles/monitoring/files/rules.yml](../../ansible/roles/monitoring/files/rules.yml).

| Alert | Fires when |
|---|---|
| `SiteDown` | A `caddy_proxies` site fails its probe for 5 min |
| `DnsDown` | AdGuard Home answers local records wrongly for 5 min |
| `GuestDown` | A guest is not running for 5 min |
| `TargetDown` | A scrape target is down for 5 min |
| `CertExpiringSoon` | A certificate expires in under 14 days (Caddy renews at 30) |
| `LokiNotReady` | Loki or the relay is not ready for 20 min |
| `JobFailed` | A systemd unit on pve or VM 120 is failed (backup and check jobs included) |
| `RootDiskFull` | A CT root or pve `/` is above 85 % for 15 min |
| `CheckResultsOld` | A `homelab-check` result is older than its maximum, or a check never ran, for 15 min |
| `MemoryLow` | VM 120 or VM 122 has under 10 % of its memory free for 10 min |
| `MemoryKill` | Linux killed a program on VM 120 or VM 122 because memory, or a container's own limit, ran out |
| `AuthBanned` | A user whom Authelia banned for an hour tries again; failed logins are the Loki rules below (B-106) |
| `DiscordNotifyFailing` | Alertmanager cannot deliver to Discord |
| `Watchdog` | Always; proves the pipeline is alive |

Loki rules ([loki-rules.yml.j2](../../ansible/roles/monitoring/templates/loki-rules.yml.j2)): `AutheliaLogin`, `AutheliaLoginFailed`, `AutheliaLoginFailures`, `PveSshNotFromTailnet`, `LogsMissing`, `SudoUnexpected`, `HermesUnauthorizedUser`, `HermesLanDrop`, `HermesRestarting`, `GithubSetRefreshFailed`, `DiskProblem` ([runbook](../runbooks/disk-alert.md)), `TrapTouched` ([trap ports](../decisions/ADR-031-trap-ports.md)), `SecurityUpdateFailed`, `SecurityUpdateMissing`.

## Routing

```yaml
route:
  receiver: discord
  group_by: [alertname]
  repeat_interval: 12h
  routes:
    - matchers: [alertname="Watchdog"]
      receiver: healthchecks
    - matchers: [alertname="DiscordNotifyFailing"]
      receiver: healthchecks-fail
    - matchers: [severity="info", alertname="AutheliaLogin"]
      receiver: discord-events
      group_by: [alertname, user]
    - matchers: [severity="warning", alertname="AutheliaLoginFailed"]
      receiver: discord-events
      group_by: [alertname, user, factor, remote_ip]
    - matchers: [alertname="DiskProblem"]
      receiver: discord-events
    - matchers: [alertname="TrapTouched"]
      receiver: discord-events
      group_by: [alertname, src]
```

- **Discord**: every alert except `Watchdog`, `DiscordNotifyFailing` and the two login events below, one message per alert name, repeated every 12 hours while it fires. `DiskProblem` does the same without "Back to normal": a quiet log does not mean the disk healed (B-128). `TrapTouched` sends one message per source address, also without "Back to normal" (ADR-031).
- **Discord, login events** (receiver `discord-events`, same webhook, no "Back to normal"): `AutheliaLogin` once per user (rules checked every 15 s, 20 s group wait: 1FA and 2FA a few seconds apart share a message); `AutheliaLoginFailed` once per user, factor and IP. More failures with the same labels while it still fires (about 2–3 minutes) fold into that message; `AutheliaLoginFailures` catches a burst.
- **healthchecks.io**: `Watchdog` pings every 5 minutes. If pve, CT 116 or Alertmanager dies, the pings stop and healthchecks.io alerts on its own ([R-015](../risk-register.md#r-015)). `DiscordNotifyFailing` marks the same check as failed, because Discord is the broken path.

## Status page and dashboards

- **Gatus** (`status.ixphat.xyz`): one endpoint per `caddy_proxies` site, DNS checks and host pings, generated from the same lists. It sends no alerts.
- **Grafana** (`grafana.ixphat.xyz`, login through Authelia OIDC): dashboard folders Overview, Sites, Hosts, Logs and Monitoring, provisioned from [roles/monitoring/files/dashboards/](../../ansible/roles/monitoring/files/dashboards/).

## Tests in CI

| Test | Proves |
|---|---|
| promtool unit tests (`roles/monitoring/tests/*-test.yml`) | Rules fire and resolve at the expected times |
| amtool `check-config` and route tests | Config is valid; `Watchdog` and `DiscordNotifyFailing` reach healthchecks.io, never Discord; `AutheliaLogin`, `AutheliaLoginFailed`, `DiskProblem` and `TrapTouched` reach `discord-events`, `AutheliaLoginFailures` the default `discord` |
| lokitool `rules lint` | Loki rules parse as Loki parses them |
| `tests/loki-rules.yml` | Each log rule's regex matches the lines it must and none it must not |
| `tests/dashboards.yml`, `scripts/dashboards.py --check` | Alert panels match the rules; pinned community dashboards are unchanged |
