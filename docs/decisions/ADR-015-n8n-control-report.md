# ADR-015: n8n sends a weekly control report

- Status: accepted (owner, 2026-12-27, before the build); live on VM 125 since 2026-12-28, first scheduled report 2026-12-29 (E-248)
- Date: 2026-12-27
- Related: [ADR-014](ADR-014-continuous-compliance-monitoring.md) (the checks themselves), ADR-011, ADR-028, ADR-033, B-63, B-76, R-035, R-079; CIS 8.11, 17.2; CSF GV.OV-01, DE.AE-06; [runbook](../runbooks/n8n.md)

## Context

- ADR-014 put the checks in timers and in CI, and left n8n one job: to report on them. The owner wants to practise automation, and wants one message a week that says how the controls did.
- The results exist already. `homelab-check` writes each result, its time and its age limit into Prometheus (B-76). The Monday CI run is public. The due dates are in the public [roadmap](../roadmap.md).
- n8n had two holes with the highest score in January 2026 (ADR-014). So the question is less what it can do, and more what somebody gets who takes it over.

## Decision

Every Tuesday at 09:00 Discord says for each control: passed, failed, no data or off on purpose, with its CIS, NIST CSF and ISO 27001 numbers, and which dates are near.

| # | Decision | Reason |
|---|---|---|
| 1 | Own VM 125, 192.168.1.25, 2 GB memory, 1 core, 16 GB disk, Docker with the vendor's image | As VM 122 and VM 123. On VM 120 a hole in n8n would sit next to Vaultwarden |
| 2 | The list of checks is `homelab_checks` and what Prometheus holds. The numbers come from the two mappings in `docs/compliance/` through `scripts/control-map.py` | No second list that can go stale. A new check shows up in the report by itself |
| 3 | Stable releases only, pinned by digest. The owner updates by hand after the B-96 wait and a look at the advisories; a high hole within 7 days | As the other apps with a login page |
| 4 | n8n loads five kinds of node: schedule, HTTP request, set fields, make a file, Discord. No node for code, commands, files, SSH or AI; no packages from others, no public API | A stolen session finds no tool in it. JavaScript inside a field stays possible: n8n runs it in a sandbox, and the report needs it |
| 5 | The workflow is a file in this repo. Ansible brings it in and publishes it, and overwrites an edit made in the web page. The webhook is in n8n's own encrypted store, the workflow only names it | The report is reviewed as a diff. The repo is public |
| 6 | The message shows a full row for everything that did not pass, with one link to the help page or the CI run when it failed or has no data, one line for all that passed, and the due dates in plain words. A file with every row, its numbers and its evidence hangs on the message | Discord takes 4096 characters. Read on a phone |
| 7 | nftables on VM 125 lets n8n reach DNS, Prometheus, GitHub's API, Discord and healthchecks.io, and nothing else. Prometheus listens on CT 116's IPv4 addresses, the firewall there lets in only .25, and Prometheus does not start without the firewall | n8n needs no token, so there is none to steal. Prometheus has no login: the firewall is its only lock |
| 8 | `n8n.ixphat.xyz` behind Authelia with a passkey, then n8n's own account with 2FA. Closed when Authelia is bypassed | Two locks of two makers |
| 9 | healthchecks.io expects a ping after each report and tells the owner when none came by 15:00 | n8n cannot report that n8n is dead |

n8n holds no key of any host and can change nothing in the lab (ADR-011).

### When a row says what

| State | Meaning |
|---|---|
| Failed | The check fails now, or it failed at some moment in the last 7 days and passes again |
| No data | The check could not run, its result is missing or older than the check's own limit (`homelab_check_max_age_seconds`), it was too old for a part of the week, Prometheus has a hole in the week that is longer than that limit, or the source did not answer |
| Off on purpose | The check says so itself (Immich, B-132) |
| Passed | None of these. Anything unclear is "no data", never "passed" |

The due dates have two sources: the list in the report itself and the Monday check on GitHub. One overdue item in either makes the row failed, and the row says which one.

A row says that the check passed. It does not say that the whole safeguard is met: that judgement stays in the [CIS assessment](../cis-ig1-assessment.md).

## Consequences

- One more system to update, and 2 GB of pve's memory.
- **Prometheus is one firewall rule away from the LAN.** Before, it listened on localhost only. CI checks that the one rule names only .25, that no option allows writing, deleting or stopping, and that Prometheus needs `nftables` to start. After `nft delete table inet homelab` on CT 116 (the way back in from pve) port 9090 is open until the rules are loaded again.
- **n8n can read every metric, not only the checks.** No log line, no password.
- **The addresses of GitHub, Discord and healthchecks.io are fixed lists.** When one changes, the report says "no data" or does not come, and healthchecks.io tells the owner ([refresh](../runbooks/n8n.md#an-address-changed)).
- Discord is behind Cloudflare, so its range also opens other sites there (R-079).
- 2FA in n8n cannot be forced from the repo without a paid licence. The owner turns it on, and each Ansible run says when it is missing.
- App backup jobs have no row of their own: Prometheus sees only that a job failed, so a job that never ran would look fine. `offsite-backup` and `guest-backups` are in the report.
- **A short hole can hide one failed result.** When Prometheus was away for less than a check's own limit (26 hours for a daily check, 170 for the weekly one) and the check failed only in that time, the row says "passed". `homelab-check` still sent its own Discord message then, because it does not need Prometheus.

## Alternatives

- **A script on a timer on pve**: about 150 lines and no web app. Simpler and safer, and the better choice if the message were the only goal. It gives no practice with an automation tool.
- **Its own LXC with n8n from npm** (B-63's first idea): lighter, but the vendor builds and tests the image, and the image scan reads it. A VM is also the stronger wall.
- **Reading through Grafana with a token** (B-63's first idea): one more secret, and one that reads the logs too.

## Rollback

Take the site, the play and the firewall rule for port 9090 out in one commit, set Prometheus back to `127.0.0.1`, run `services` on the hosts, then remove VM 125 with tofu ([steps](../runbooks/n8n.md#remove-n8n)).
