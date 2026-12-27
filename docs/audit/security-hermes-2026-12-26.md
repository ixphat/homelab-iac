# Security audit: Hermes on VM 122 (2026-12-26)

Status 2026-12-27: HS-1, HS-2 and HS-3 are fixed and live on VM 122 ([Fixes](#fixes)). The findings, the answers and their `file:line` describe the code before the fix, `57a0125`. Published after these three fixes were live and the owner had confirmed that Hermes works. The Low and Info findings still open are in B-137 and B-138.

| | |
|---|---|
| Scope | `ansible/roles/hermes`, the VM 122 parts of `firewall`, `alloy`, `docker`, `base`, `caddy`, `authelia`, `monitoring`, `terraform/hermes.tf`; container start scripts of Hermes v1.0.7. Out of scope: other Hermes source, Seafile, CT 121, authentik, active tests |
| Layers run | L1 CI scanners, L2, L3; L4 none |
| Baseline | HEAD `57a0125`, CI run 51966698221 green |
| Method | [method.md](method.md); RoE n/a (no active test) |
| Cost | One `disprover` run, 212,396 tokens, 73 tool calls, 193 s, 37 files read. The main agent's review and the `reviewer` runs on the fixes were not recorded |
| Result | 11 candidates: 10 confirmed (2 Med, 4 Low, 4 Info), 1 unverified, 0 disproved in full (parts of four fell) |

## The five questions

1. **Can the hijacked agent reach another machine? No, as long as it does not become root on the VM (see HS-2).** IPv4: every internal range is dropped before the agent's open internet (`ansible/inventory.yml:155-166`), tested in E-227. IPv6: the VM has no address (`ansible/roles/docker/tasks/main.yml`, B-16) and E-227 found no route; the firewall is not a full second layer (HS-4). DNS: AdGuard only. Loki: user `alloy` only, but root in the container could take that UID (HS-6). Established connections: only answers to Caddy, Prometheus and SSH. Root in the container has no NET_ADMIN, NET_RAW or SYS_ADMIN and may open only 80/443 to public addresses.
2. **Can it become root on the VM? Not proven.** HS-2 describes a possible path in a narrow moment. HS-1 is confirmed: a root task of ours changes the owner of a file the agent picks. As root on the VM it could remove the firewall and reach the LAN.
3. **Is every credential written down with a way to revoke it? No, one is missing (HS-7).** See the credentials section.
4. **Is the web page closed to everybody but the owner? Yes.** Caddy asks Authelia (`Caddyfile.j2:66-68`), passkey only, closed in the break-glass, port 9120 only from Caddy (`inventory.yml:144`), then Hermes's own sign-in. Exception: a LAN attacker who spoofs addresses faces only that last sign-in (HS-9, R-027). A hijacked Hermes can show a false page, set cookies for the parent domain (R-075) and leave a service worker behind (HS-8). The Authelia cookie is stripped (`Caddyfile.j2:80`); no other app is configured here for a parent-domain cookie.
5. **Would the owner notice? Partly.** LAN attempts leave a kernel line in Loki and raise `HermesLanDrop`, except on ports 53 and 853 (HS-5). Data sent to the internet, reading the credentials and a false page raise nothing. The agent can forge, delete or flood `agent.log` before it is shipped, and flood its container output; it cannot delete kernel lines or what Loki already has.

## Findings (confirmed)

| ID | Sev | Position | File:line | Finding | Impact | Fix | CIS / CSF / ISO | Proposal |
|---|---|---|---|---|---|---|---|---|
| HS-1 | Med | P3 | `ansible/roles/hermes/tasks/data.yml:15-23`; `ansible/roles/alloy/tasks/main.yml:57-74` | Root touches `agent.log` and sets owner, mode and an ACL in a folder the agent owns, and follows a symlink there | At the next `services` or `update` run on `hermes`, a host file of the agent's choice goes to UID 10000 with mode 0660; sudo or logins on the VM can break. Root in the container through its own overlay: not proven | Run both steps as UID 10000 instead of root, so a planted link gives nothing | 5.4 / PR.AA-05 / 8.2 | B-136 |
| HS-3 | Med | P3 | `ansible/roles/alloy/templates/config.alloy.j2:33-60`; `ansible/roles/monitoring/templates/loki.yml.j2:48-57`; `terraform/monitoring.tf:27` | No limit on how much the agent logs; Loki has no size cap on a 24 GB disk | At 1 to 3 MB/s CT 116 can fill within hours (arithmetic; free space not read), which stops logs and alerts for the whole lab. `RootDiskFull` normally warns first. R-067's "loss is limited to the tokens and the memory" is not true; R-035 names the flood, not the full disk. Delayed alerts of other hosts: not proven | `stage.limit` with `drop` on the agent's two streams only, so kernel lines are never dropped | 8.3 / PR.PS-04 / 8.6 | B-137 |
| HS-5 | Low | P3 | `ansible/roles/monitoring/templates/loki-rules.yml.j2:112-116`; `ansible/inventory.yml:158-163` | `HermesLanDrop` accepts any line of the host, and internal targets on ports 53 and 853 are logged under a prefix that no alert reads | False Urgent alerts; a probe on those two ports is stopped but not alerted, against R-067's "logged and alerted" | Add `identifier="kernel"`; log internal targets before the DNS rule | 8.2 / PR.PS-04 / 8.15 | B-137 |
| HS-11 | Low | P3 | `ansible/roles/monitoring/files/rules.yml:114-118`; `loki-rules.yml.j2:67-72` | No alert covers VM 122's own disk | The agent can fill it unseen; whether the journal then loses lines is unverified | Add `hermes` to `RootDiskFull` | 8.3 / PR.PS-04 / 8.6 | B-137 |
| HS-8 | Low | P3 | `docs/incident-response.md:248` | After a hijack the runbook deletes cookies, not site data, so a service worker of the false page can stay in the browser | The false page can outlive the container and Authelia's check; bounded as in R-075 | "Cookies and site data" in step 3 | 17.4 / RS.MA-01 / 5.24 | B-138 |
| HS-9 | Low | P1 | `ansible/group_vars/all/main.yml:290-296`; `ansible/inventory.yml:144` | Caddy to 9120 is plain HTTP, trusted by address. R-027 covers this; R-071 and R-075 say "only through Caddy" without it | Page password or session readable, or Authelia bypassed, by a LAN device that spoofs ARP | A sentence in both risks; TLS stays with B-21 | 4.4 / PR.IR-01 / 8.20 | R-071, R-075 update |
| HS-4 | Info | P3 | `ansible/inventory.yml:153,166` | IPv6 to a LAN device's public address is stopped only by the VM having no IPv6 | None today | `meta nfproto ipv4` in the agent's accept rule | 4.4 / PR.IR-01 / 8.20 | B-138 |
| HS-6 | Info | P3 + root in the container | `ansible/inventory.yml:157`; `ansible/roles/hermes/defaults/main.yml:7` | CAP_SETUID lets container root act as `alloy` towards Loki | Forged lines for any host, accepted in R-035 | A sentence in ADR-028 | 8.2 / PR.PS-04 / 8.15 | B-138 |
| HS-7 | Info | P3 | `docs/incident-response.md:247`; `docs/inventories/asset-inventory.md:65-71` | `API_SERVER_KEY` is in no credential list | Useless off the VM: it listens on loopback | Add it to both lists | 5.4 / PR.AA-05 / 8.2 | B-138 |
| HS-10 | Info | P3 | `ansible/roles/alloy/tasks/main.yml:125` | The agent reaches Alloy's page on loopback | No secret there, a reload changes nothing | None | 4.1 / PR.PS-01 / 8.9 | none |

## Fixes

Three commits, `9314372`, `41b681b` and `3423ea7`, one real run on `hermes` on 2026-12-27 (E-242).

| ID | What changed | Proof | Status |
|---|---|---|---|
| HS-1 | `agent.log` is made as UID 10000, never overwritten; read access comes from the folder's ACL. Root no longer touches the file (`ansible/roles/alloy/tasks/main.yml:78-88` at `3423ea7`) | Planted links in a throwaway folder, 9 cases: the old code fails 4, the new code none. Without root this proves the link handling, not the switch to UID 10000; the run did not show the switch either, because the file already existed | Fixed, B-136 |
| HS-2 | The secrets are in `/opt/hermes/agent.env` (root, group 10000, mode 0440), in a folder that root owns. The old file was removed with the agent's rights after the container was gone. The health check of an `update` run fails when a mount comes from below the data folder | Live, 2026-12-27: owner, group and mode as written, no mount from below `/opt/hermes/data/`, the old file is only Docker's empty mount point | Fixed, B-136. The attack itself stays untested |
| HS-3 | At most 1 line a second, 500 in a burst, 1 KiB a line, for each of the agent's two streams. The container's user can no longer reach the VM's own SSH and Alloy ports, a second way to flood the journal that `reviewer` found | A real Alloy 1.21.3 on CT 121 cut 2 × 15,000 lines to 508 and 509 and kept all 20 kernel lines. Live: the rule is the first in the output chain; lines from `agent.log` and from the VM's journal still arrive. The container's output was not checked separately | Fixed, B-137 |

HS-10 is closed for the agent's user too: the new firewall rule (ADR-028 A29) also blocks Alloy's page on port 12345. The rule does not match root in the container.

Also changed: the first `config.yaml` is now written as UID 10000 and never over an existing file. The old task had the same problem as HS-1 for a very short moment, only when the file was missing.

Left as it is:

- If Hermes sets `agent.log` to mode 0600, its lines stop reaching Loki, and only the health check of an `update` run sees it.
- A huge line without an end, or a pipe in place of `agent.log`, may cost Alloy memory or stop its reader. Not tested.
- A line that the limit drops can be one that `HermesUnauthorizedUser` or `HermesRestarting` would have read.
- Loki still has no size cap (R-035).

## Unverified

| ID | Claim | Why not confirmed | What would confirm it |
|---|---|---|---|
| HS-2 (Med) | The agent's `.env` is mounted from a folder the agent owns (`compose.yml.j2:16`, A20). When a run changes one of the three secrets, the rename removes the read-only mount in the container (mount_namespaces(7)). Until the restart at the end of the play a hijacked agent can swap `.env` for a link to the Docker socket, and Hermes's own start script then gives it access to that socket: root on the VM | The first half holds. That Docker follows the link on both sides at the restart was not shown | An L4 test on a throwaway VM. Not needed if fixed: keep the file in a folder that root owns, `/opt/hermes/agent.env` |

Also open: free space on CT 116, cookies of the other apps in a real browser.

## Disproved

No candidate fell completely. Parts that did: `.env` and the folder tasks do not share HS-1's problem (`config.yaml` did, see [Fixes](#fixes)); "no IPv6 test is recorded" (E-227 has one); the page's signing secret needs no extra step, because a new page password ends old sessions; HS-9 is not a new risk (R-027).

Looked at without a finding: Hermes's start scripts drop to UID 10000 and refuse symlinks.

## Credentials on the VM

- **Model key**: uses the plan; no expiry; lost: plan usage. Revoke at the provider.
- **Bot token**: speaks as the bot and reads its channel; no expiry. Reset in the Discord developer portal.
- **Read token**: reads this repo and `claude-memory`; expires 2027-01-19. Lost: `claude-memory`. Revoke in GitHub.
- **Wiki deploy key**: reads and writes one private repo; no expiry. Lost: the wiki. Delete it in that repo.
- **Web page password**: full control of the agent, behind the passkey; no expiry. Set a new one and restart.
- **`API_SERVER_KEY`**: local API on loopback; no expiry; not listed (HS-7).

## Do the accepted risks still hold?

- **R-067** (L2 × I2 = 4): no, the score was too low before the fix. HS-1 and HS-3 reached further than the tokens, so it should have been L2 × I3 = 6. Proposed since the run of 2026-12-27: 4, as signed.
- **R-068** (L1 × I4 = 4): yes.
- **R-069** (L2 × I3 = 6): yes.
- **R-070** (L2 × I2 = 4): yes.
- **R-071** (L3 × I2 = 6): yes; the text misses HS-9, and its impact leans on R-067.
- **R-074** (L1 × I4 = 4): yes, until 2027-01-31. The scan also warns about 46 fixable Highs older than 30 days.
- **R-075** (L2 × I2 = 4): yes; the text misses HS-8 and HS-9.
- **R-076** (L3 × I2 = 6): yes.

## Evidence

- L1 on `57a0125`, all passed: render tests of `hermes`, `firewall` and `alloy`; ansible-lint 26.11.1 on those three roles; `scripts/policy-check.sh`; gitleaks on the last 40 commits; checkov 3.4.15.
- Image scan in CI run 51966698221, hermes-agent v1.0.7: 48 Critical, 443 High; job green (report-only on a push).
- Hermes v1.0.7, commit `364f6582025d`: `docker/`, read only, never run.
- Ansible 2.21.6 module source (`file`, `lineinfile`, `copy`, `basic`) and ansible.posix `acl`.

- Live state of VM 122, one read-only command by the owner after the review, output pasted in chat:
  - `agent.log` and `.env` are regular files, so no link for HS-1 or HS-2 was in place at that moment
  - The container has the four written capabilities, no Docker socket, and user `hermes` only its own group
  - No global IPv6 address; the output chain is loaded, its 10 lines with "drop" match the code
  - Listeners: SSH on 22, node_exporter on 9100, the page on `192.168.1.22:9120` and `127.0.0.1:9120`, Alloy on `127.0.0.1:12345`, Hermes's API on `127.0.0.1:8642`, the system's DNS stub. The page's loopback socket is Hermes's own and sits behind the same sign-in (`gateway/webapp_listener.py:8-10`); ADR-028 A18 says "instead of loopback" (text only)
  - Root disk 32% full

L4 candidates for later, owner only: HS-1 with a harmless target file; HS-2 on a throwaway VM; IPv6 egress as UID 10000. HS-3 is a flood test, which the rules of engagement forbid.

## Proposals for the owner

In the [backlog](../cis-ig1-assessment.md#prioritized-backlog) and the [risk register](../risk-register.md) since 2026-12-27.

- **B-136** (done): HS-1 and HS-2, root no longer changes the agent's log file, and the secrets are no longer mounted from the agent's folder.
- **B-137** (open): HS-5 and HS-11, a stricter LAN alert and a disk alert for VM 122. The log limit for HS-3 is done.
- **B-138** (open): HS-4, HS-6, HS-7 and HS-8, one firewall word and the text fixes.
- **R-035, R-067, R-071, R-075**: a dated update in each, no score changed, no new risk row.
