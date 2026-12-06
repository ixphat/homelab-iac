# Security audit: Docker on VM 120 (2026-12-06)

Round part 49 of the [audit method](method.md) (ADR-018): L1 docker-bench-security, L2 review of `roles/docker` and the compose templates against the CIS Docker Benchmark, disprove pass, L3 mapping. Opened 2026-12-06 with the engagement only; findings follow after the scan.

## Engagement (rules of engagement section 8)

| | |
|---|---|
| Targets | VM 120 docker (192.168.1.20), local only: docker-bench reads the host and the Docker API on the VM; no network scan |
| Techniques | [Rules of engagement](../security/rules-of-engagement.md) section 3, read-only configuration benchmark: docker-bench-security v1.6.1 as pinned in [method.md](method.md#pinned-host-tools), check 5.7 excluded (it runs `docker exec … ps` in every container; L2 covers it) |
| Not targeted | CT 113, 114, 119 (B-84 watch until 2026-12-12 20:02); Vaultwarden data |
| Window | `<date>, <hh:mm>–<hh:mm> +07`; owner at the keyboard; outside the no-touch windows and scheduled jobs (rules of engagement section 4) |
| Stop conditions | Rules of engagement section 5, plus: a secret or environment value in the docker-bench output: stop, delete the raw output, tell the agent |
| Rollback | None needed (no state change); a service that stops answering: rules of engagement section 6 |
| Raw output | `~/audit-out/<date>/` on the ExpertBook, deleted once the owner accepts this report |

Sign-off: Phat (owner), entered by the agent on the owner's one-time written instruction in chat. Date and time 2026-12-06 14:04 +07
