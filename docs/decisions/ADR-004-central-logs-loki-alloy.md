# ADR-004: Central logs with Loki + Alloy

- Status: Accepted 2026-11-24: built (B-23 done 2026-11-23, VM 120 and the pveproxy log via B-38). Was Proposed (design approved by the owner 2026-11-18)
- Progress: stage 1 built 2026-11-18 (Loki 3.7.10 + Grafana datasource on CT 116, E-073); stage 2 Alloy on CTs 113–118 and pve (E-093, E-104, E-108), stage 3 rules live (E-094, E-096), VM 120 (E-113), all 2026-11-23
- Date: 2026-11-18
- Related: CIS 8.1–8.3, B-07, B-23, R-035, R-028, B-21, docs/log-management.md

## Context

- Logs stay on the host that writes them ([log-management.md](../log-management.md)). A compromised host can wipe its own logs, there is no search across hosts, and pveproxy's access log is kept only 7 days (CIS 8.3 gap).
- Promtail is end of life since 2026-03-02 (Loki v3.7.10 docs); Grafana's supported collector is Alloy.
- No traced apps, and Prometheus covers metrics: no Tempo, no Mimir.
- Checked 2026-11-18: Loki v3.7.10 and Alloy v1.22.0 (v1.21.3 the previous patch) are the latest releases, both in apt.grafana.com, the repo CT 116 already uses for Grafana. Authelia 4.39.28 logs failed logins at error level ("Unsuccessful 1FA authentication attempt by user '…'", and "…usually indicates they do not exist" for unknown users), successful ones only at debug.

## Decision

- **Loki 3.7.x**, single binary (`-target=all`), from apt.grafana.com, version pinned like Grafana (`/etc/apt/preferences.d`), on **CT 116** next to Prometheus, Alertmanager and Grafana (`roles/monitoring`)
  - Filesystem storage, TSDB schema v13, single tenant (`auth_enabled: false`)
  - Compactor retention **30 days**; ingestion limits set (per-stream rate, max line size)
  - Listens on 3100 over TLS: self-signed cert made on CT 116 (IP SAN 192.168.1.16), senders trust only that cert (same pattern as Caddy → Authelia). gRPC on 127.0.0.1 only
  - `roles/firewall` on CT 116: 3100 only from pve (.42) and .13, .14, .15, .17, .18, .20
  - CT 116 grows: RAM 2 → 3 GB, disk 16 → 24 GB (OpenTofu; disks only grow)
- **Alloy** (pinned; take the newest patch release, not a fresh .0) via a new role `alloy` on pve, CTs 113–118 and VM 120
  - Runs as user `alloy` in group `systemd-journal`: no root, no docker.sock
  - Labels kept few: `host` (inventory name), `job`, `unit`/`container`, `identifier`, `level`. Client IPs, users etc. stay in the line or structured metadata
  - Redaction before shipping (`loki.process` `stage.replace`): values of the query keys `key|token|access_token|id_token|code|state|password|secret|api_key`, and `Bearer …`, `PVEAPIToken=…`, `Basic …` become `REDACTED`. Caddy already drops the `Authorization` and `Cookie` headers
- **Sources**
  - journald everywhere: sshd/sshd-session, sudo, pvedaemon/pveproxy auth, PVE task start/stop, Authelia, Caddy (JSON access log)
  - pve `/var/log/pveproxy/access.log` as a file, readable by `alloy` through a default ACL on `/var/log/pveproxy`: 30 days centrally closes the 7-day gap
  - VM 120 containers: Docker log driver `local` → `journald` (tag = container name); `docker logs` keeps working; containers pick it up when recreated
- **Grafana**: Loki datasource provisioned next to the Prometheus one (uid `loki`, `editable: false`)
- **Detections**: Loki ruler, rules from `roles/monitoring/templates/loki-rules.yml.j2` (local storage; thresholds in role defaults) → Alertmanager on 127.0.0.1:9093 → Discord (existing route)
- **Rollout**: Loki + datasource → Alloy on CT 117 → the other CTs → pve → VM 120 (log driver last), each with `--check --diff` first (B-23)

## Detections

Each rule's regex is checked in Grafana Explore against a real line first (a real pve SSH login, a real Authelia failure). The fixtures below prove the pipeline and the rule, not the daemon's log format.

| Alert | LogQL (sketch) | Safe trigger |
|---|---|---|
| AutheliaLoginFailures | `sum by (user) (count_over_time({host="authelia"} \|~ "Unsuccessful .* authentication attempt\|indicates they do not exist" \| regexp "user(name input)? '(?P<user>[^']+)'" [10m])) >= 5` | Private window, 5 wrong logins as `alerttest` (does not exist, so phat can't be banned; Authelia bans after 5 failures in 15 min) |
| PveSshNotFromTailnet | `count_over_time({host="pve", identifier=~"sshd\|sshd-session"} \|= "Accepted " \| regexp "from (?P<src>\\S+) port" \| src !~ "100\\.(6[4-9]\|[7-9][0-9]\|1[01][0-9]\|12[0-7])\\..*\|fd7a:115c:a1e0:.*" [5m]) > 0` | On pve: `logger -t sshd-session -p auth.info "Accepted publickey for alerttest from 192.0.2.10 port 40000 ssh2: TEST"` (documentation IP). The real tailnet SSH used to run it must not fire (negative test) |
| SudoUnexpected | Any `{identifier="sudo"}` line on CTs 113–118 (they use root, no sudo); on every host `\|~ "incorrect password\|NOT in sudoers\|authentication failure"`; on pve and VM 120 a sudo line whose user is not phat | From an admin PC: `ssh -t phat@pve.tail35e118.ts.net 'sudo pct exec 117 -- logger -t sudo "alerttest : TTY=pts/0 ; PWD=/root ; USER=root ; COMMAND=/bin/true"'` |

The existing metric alerts AuthFailures and AuthBanned (`roles/monitoring/files/rules.yml`) stay; the Loki rule adds the user name. Drop the metric rule later only if it proves redundant.

**Update 2026-12-25** (owner, B-106): AuthFailures is dropped, AuthBanned stays. A test with the real Loki 3.7.10 and Alertmanager 0.28.1 showed that the Loki rules cover the same case in the channel Urgent: 6 failures send AutheliaLoginFailed and AutheliaLoginFailures, 3 failures send AutheliaLoginFailed. Accepted: while Loki or Alloy on CT 118 is down, failed logins are silent until Authelia bans the user; LokiNotReady and LogsMissing report that state.

## CIS mapping

| Safeguard | Now ([cis-ig1-assessment.md](../cis-ig1-assessment.md)) | Expected after B-23 |
|---|---|---|
| 8.1 Audit log management process | ✅ (log-management.md, E-018) | ✅, log-management.md rewritten for central storage |
| 8.2 Collect audit logs | 🟡 not centralized | ✅ central collection from every host |
| 8.3 Adequate log storage | 🟡 pveproxy access log 7 days | ✅ 30 days central for every source; local journald still ~80–90 days |

The score is recalculated only after the rollout evidence exists.

## Consequences

- Sizing: about 120 MB/day raw (VM 120 ~50 MB, pve ~30 MB, CTs ~5–10 MB each), ~10× compression in Loki → ~0.5–1 GB for 30 days; 8 GB extra disk is plenty. Loki ~200–300 MB RAM; Alloy ~60–100 MB per host. Check the 512 MB CTs in Grafana first and raise to 768 MB where usage is above 60%. pve has ~16.9 GB of ~23 GB allocated, so +1 GB for CT 116 fits. CT 116's vzdump grows by the Loki data.
- A third-party package (Alloy) runs on the hypervisor: pinned, updated only deliberately via update.yml.
- Residual risk: logs live on the host they monitor ([R-035](../risk-register.md#r-035)).
- Transport is TLS, but Loki can't tell senders apart: any allowed host can push lines labelled as another host (R-035).

## Alternatives

| Option | Result |
|---|---|
| New CT 119 (192.168.1.19) for Loki | Rejected for now: keeps Loki's disk use away from Prometheus, but adds a CT, its firewall, TLS to Alertmanager over the network, and is still on pve |
| Full LGTM (Tempo, Mimir) | Rejected: no traces; Prometheus is enough |
| Promtail | End of life |
| rsyslog on pve → Alloy syslog receiver on CT 116 | Fallback if no agent on the hypervisor is wanted |
| Off-site copy (Grafana Cloud free tier) | Rejected for now: sends auth logs to a SaaS; revisit for R-035 |

## Update 2026-12-05 (part 42 comment audit, E-172): Alloy never keeps the adm group

Moved here from a code comment in `roles/alloy/tasks/main.yml`. The Alloy package's postinst adds user `alloy` to `adm` (all of /var/log) on every install or upgrade. The role removes it on every run, right after the install task; the version pin means only this role upgrades Alloy, so `adm` never outlives a run. homelab-check flags drift (user alloy in any group besides systemd-journal).
