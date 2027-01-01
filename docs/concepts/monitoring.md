# Monitoring and alerts

CT 116 runs Prometheus, Alertmanager, Grafana and Loki (`roles/monitoring`). Every alert ends in Discord; the monitoring stack itself is watched from outside through healthchecks.io.

| Signal | Source | Store | Retention |
|---|---|---|---|
| Metrics | Exporters and probes, scraped by Prometheus | Prometheus on CT 116 | 90 days or 8 GB |
| Logs | journald on every host, shipped by Alloy | Loki on CT 116 | 30 days |
| Site status | Gatus, CT 117 | Gatus SQLite | Status history only |
| Daily checks | `homelab-check` on pve, `syncthing-check` on VM 120 | Both post to Discord; `homelab-check` also writes one result per check to Prometheus | As metrics |
| Weekly report | n8n on VM 125 reads those results, the Monday CI run and the due dates ([ADR-015](../decisions/ADR-015-n8n-control-report.md)) | One message in Discord, Tuesday 09:00, with a file as evidence | 90 days in n8n |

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
- **Add a check**: a row in `homelab_checks` (group_vars) with its CIS numbers, `title`, `do`, `link` and, for the channel Read later, `later: true`. Then in the script `failed <name> "<where>" "<problem>"` for a finding, `unsure <name> "<where>" "<problem>"` when it could not look, and `passed <name>` as its last line. Until that last line runs, the result is "could not run". Add the name to the list in `scripts/test-homelab-check.sh` and run it.
- **Switch a check off for good**: also remove its row, or `CheckResultsOld` fires after 26 h.

## Logs

Alloy (`roles/alloy`, inventory group `alloy`) reads each host's journal and pushes it over HTTPS to a push-only relay on CT 116; Loki itself listens on loopback, so senders cannot query or delete logs. Query values, bearer tokens and API tokens are redacted on the host before shipping. Details: [log management](../log-management.md), [ADR-004](../decisions/ADR-004-central-logs-loki-alloy.md).

## Alert rules

Prometheus rules: [roles/monitoring/files/rules.yml](../../ansible/roles/monitoring/files/rules.yml).

| Alert | Fires when |
|---|---|
| `SiteDown` | A `caddy_proxies` site fails its probe for 5 min |
| `PolkaPageDown` | Polka's page, asked through Cloudflare, does not say `ok` for 5 min; only while `polka_start` is on ([ADR-035](../decisions/ADR-035-polka-install-backup-watch.md) #7) |
| `MostSitesDown` | More than 80 % of the sites fail for 4 min, which means Caddy; one message instead of one per site |
| `DnsDown` | AdGuard Home answers local records wrongly for 5 min |
| `GuestDown` | A guest is not running for 3 min; holds back the alerts of its own sites |
| `TargetDown` | A scrape target is down for 5 min |
| `CertExpiringSoon` | A site's certificate expires in under 14 days (Caddy renews at 30); `homelab-check` watches the self-signed ones |
| `LokiNotReady` | Loki or the relay is not ready for 20 min |
| `JobFailed` | A systemd unit on pve or a VM is failed (backup and check jobs included) |
| `RootDiskFull` | The root disk of a CT, pve, VM 120 or VM 122 to VM 125 is above 85 % for 15 min |
| `CheckResultsOld` | A `homelab-check` result is older than its maximum, or a check never ran, for 15 min |
| `MemoryLow` | VM 120 or VM 122 to VM 125 has under 10 % of its memory free for 10 min |
| `MemoryKill` | Linux killed a program on VM 120 or VM 122 to VM 125 because memory, or a container's own limit, ran out |
| `AuthBanned` | A user whom Authelia banned for an hour tries again; failed logins are the Loki rules below (B-106) |
| `AutheliaRestartMissed` | Authelia has run for more than 25 h, so the daily restart at 05:00 that ends every session did not happen ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A16) |
| `DiscordNotifyFailing` | Alertmanager cannot deliver to Discord |
| `Watchdog` | Always; proves the pipeline is alive |

Loki rules ([loki-rules.yml.j2](../../ansible/roles/monitoring/templates/loki-rules.yml.j2)): `AutheliaLogin`, `AutheliaLoginFailed`, `AutheliaLoginFailures`, `PveSshNotFromTailnet`, `LogsMissing`, `SudoUnexpected`, `HermesUnauthorizedUser`, `HermesLanDrop`, `PolkaLanDrop` ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md)), `HermesRestarting`, `GithubSetRefreshFailed`, `DiskProblem` ([runbook](../runbooks/disk-alert.md)), `TrapTouched` ([trap ports](../decisions/ADR-031-trap-ports.md)), `SecurityUpdateFailed`, `SecurityUpdateMissing`, and for authentik ([runbook](../runbooks/authentik.md)) `AuthentikLogin`, `AuthentikLoginFailed`, `AuthentikAccountChanged`, `AuthentikSettingsChanged`, `AuthentikNightMissing`.

## Routing

Routes, receivers and inhibition: [alertmanager.yml](../../ansible/roles/monitoring/files/alertmanager.yml). The look and the two channels: [alert format](../incident-response.md#alert-format) (B-134).

| Receiver | Channel | "Is back" message | Repeats |
|---|---|---|---|
| `discord` (default) | Urgent | Yes | 12 h |
| `discord-events` | Urgent | No | 12 h |
| `discord-later` | Read later | Yes | 24 h |
| `discord-later-events` | Read later | No | 24 h |
| `healthchecks`, `healthchecks-fail` | None (healthchecks.io) | No | 5 min, 1 h |

- **Channel**: `severity` `warning` or `info` goes to Read later. Everything else, also an alert without a severity or with an unknown one, goes to Urgent.
- **Slack format**: the four Discord receivers are `slack_configs` that post to Discord's own `<webhook>/slack` address. Nothing goes to Slack. Alertmanager's Discord sender cannot show a logo or more than two colours.
- **Events** have no "is back" message: a quiet log does not mean the disk healed (B-128) or the visitor left (ADR-031).
- **Held back**: `GuestDown` holds back the alerts of that guest's own sites and services; Caddy down holds back all sites, and so does `MostSitesDown`. Consequence: a second site that breaks in the same minutes shows only on the status page until the first problem is over. A site that starts slower than its guest can still send its own message.
- **Too many at once**: Discord refuses messages when many come in the same seconds. Alertmanager tries again at the next `group_interval`: 5 minutes, 2 for short events. So a message can be late, and healthchecks.io then also mails about `DiscordNotifyFailing`.
- **Login events**: `AutheliaLogin` once per user (rules checked every 15 s, 20 s group wait: 1FA and 2FA a few seconds apart share a message); `AutheliaLoginFailed` once per user, factor and IP. More failures with the same labels while it still fires (about 2–3 minutes) fold into that message; `AutheliaLoginFailures` catches a burst.
- **healthchecks.io**: `Watchdog` pings every 5 minutes. If pve, CT 116 or Alertmanager dies, the pings stop and healthchecks.io alerts on its own ([R-015](../risk-register.md#r-015)). `DiscordNotifyFailing` marks the same check as failed, because Discord is the broken path.

## Status page and dashboards

- **Gatus** (`status.ixphat.xyz`): one endpoint per `caddy_proxies` site, DNS checks and host pings, generated from the same lists. It sends no alerts.
- **Grafana** (`grafana.ixphat.xyz`, login through OIDC, `monitoring_grafana_idp`: authentik on trial, [ADR-033](../decisions/ADR-033-authentik-trial.md)): dashboard folders Overview, Sites, Hosts, Logs and Monitoring, provisioned from [roles/monitoring/files/dashboards/](../../ansible/roles/monitoring/files/dashboards/).

## Tests in CI

| Test | Proves |
|---|---|
| promtool unit tests (`roles/monitoring/tests/*-test.yml`) | Rules fire and resolve at the expected times |
| amtool `check-config` and route tests | Config is valid; `Watchdog` and `DiscordNotifyFailing` reach healthchecks.io, never Discord; `AutheliaLogin` reaches `discord-later-events`; the failed logins, `DiskProblem` and `TrapTouched` reach `discord-events` |
| `scripts/test-alert-look.py` | All five Discord senders give the same look, the right channel, the fallback to Urgent and the "is back" message only after a real problem; the Alertmanager part runs the real program against a fake Discord |
| lokitool `rules lint` | Loki rules parse as Loki parses them |
| `tests/loki-rules.yml` | Each log rule's regex matches the lines it must and none it must not |
| `tests/dashboards.yml`, `scripts/dashboards.py --check` | Alert panels match the rules; pinned community dashboards are unchanged |
