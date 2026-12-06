# Security audit: TLS of Caddy and the pve GUI (2026-12-06)

Round part 49 of the [audit method](method.md) (ADR-018): L1 testssl.sh, L2 review of the Caddy role's TLS settings and the pve `tailscale serve` setup, disprove pass, L3 mapping. Compared with the [crypto inventory](../crypto-inventory.md) (M2, M3); only disagreements are reported again. Opened 2026-12-06 with the engagement only; findings follow after the scan.

## Engagement (rules of engagement section 8)

| | |
|---|---|
| Targets | `status.ixphat.xyz` and `grafana.ixphat.xyz` pinned to CT 115 (192.168.1.15) with `--ip` (no DNS query); `pve.tail35e118.ts.net` port 443 (`tailscale serve`) and port 8006 (pveproxy) |
| Techniques | [Rules of engagement](../security/rules-of-engagement.md) section 3, TLS scan: testssl.sh 3.2.5 as pinned in [method.md](method.md#pinned-host-tools), default checks, one target at a time, no `--parallel` or `--mass`, 10 s connect and OpenSSL timeouts |
| Not targeted | CT 113, 114, 119 (B-84 watch until 2026-12-12 20:02); traffic to .15 passes CT 113's subnet route like the owner's normal browsing |
| Window | `<date>, <hh:mm>–<hh:mm> +07`; owner at the keyboard; outside the no-touch windows and scheduled jobs (rules of engagement section 4) |
| Stop conditions | Rules of engagement section 5 |
| Rollback | None needed (no state change); a service that stops answering: rules of engagement section 6 |
| Raw output | `~/audit-out/<date>/` on the ExpertBook, deleted once the owner accepts this report |

Sign-off: Phat (owner), entered by the agent on the owner's one-time written instruction in chat. Date and time 2026-12-06 14:04 +07
