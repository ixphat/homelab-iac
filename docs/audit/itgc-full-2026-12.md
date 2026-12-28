# ITGC workpaper: access, changes, operations and new systems (2026-12)

Draft of round part 107, phase A. Sections 1 to 6 were written before any sample was tested, except section 4.3, the travel router in section 4 and the levels in section 6. Results follow in later sections.

After the audit (2026-12-27, round part 108): the text below states what was true during the audit. Some record faults it names are corrected since, see E-244 in the [evidence log](../evidence-log.md).

| | |
|---|---|
| Entity | homelab-iac: one Proxmox host (`pve`), its guests and services, the GitHub repo and the Tailscale network |
| Period under review | 2026-11-28 to 2026-12-27 |
| Prepared by | Phat (owner). An AI coding agent wrote the plan, read the repo and drew the samples; the owner ran every command on a host (R-028) |
| Reviewed by | |
| Earlier papers | [ITGC-AM-01](itgc-access-management-2026-11.md) (access), [ITGC-CM-01](itgc-change-management-2026-11.md) (changes) |
| Test sheet | [itgc-full-2026-12-samples.md](itgc-full-2026-12-samples.md), one row per tested item |

## 1. Scope

IT general controls are the basic controls behind every system: who gets in, how changes are made, whether daily operations work, and how a new system goes live.

| In scope | Not in scope |
|---|---|
| `pve`, every container and VM, the services on them | The ISP router |
| GitHub (account, repo, CI) | Devices of people in the household |
| Tailscale (users, machines, policy) | The admin PCs' own accounts |

**How this period differs from a normal audit period.** An audit of these controls usually covers 6 to 12 months. This one covers 30 days. A quarterly control may not have been due in it, and a monthly control ran once at most. The lab also changed much more than a normal company system: 602 commits and several new systems in 30 days.

## 2. Independence and limits

The owner designs, runs and tests every control, and an AI agent does part of the work. Nobody else checked this paper. It is a self-assessment with **limited assurance**, not an independent audit (R-012).

**Results already seen before the test plan was written.** For these controls, the pass rule comes from the control's own wording, not from what was seen.

| Seen | Controls it touches |
|---|---|
| Headers of the 22 saved `play` logs, the end of one, and the fact that older logs were deleted | CM-01, CM-04, OP-04 |
| CI totals: 241 runs of the `security` workflow, 17 of them red | CM-02 |
| The restore test log and the date of the last USB copy | OP-02, OP-03 |
| The list of incidents | OP-06 |
| The earlier change paper with CM-01-E1, CM-01-E2, O1 and O2 | CM-05 |
| The account review log, last row 2026-11-27 | AM-03 |
| Roles and guests added or removed in git | NS-01 to NS-04 |
| Number of Ansible lines per day in the Loki export, not the lines | CM-01, CM-04 |

## 3. Control matrix

CIS IG1 and ISO 27001 numbers are only those that the [CIS assessment](../cis-ig1-assessment.md), the [SoA](../compliance/iso27001-soa.md) or the two earlier papers already use. "—" means that the repo has no mapping. Type: P = prevents, D = detects, C = corrects.

### Access

| ID | Control | Risk it answers | Type | How often | Who | Evidence | CIS IG1 | ISO 27001 |
|---|---|---|---|---|---|---|---|---|
| AM-01 | Accounts, tokens and keys are created only by code, or by hand where the inventory lists them; sign-up is off in every app | Unknown accounts | P | Each run | Owner, Ansible | Code, inventory 5.1, live lists | 5.1, 6.1 | 5.16, 5.18 |
| AM-02 | Access that is no longer needed is removed the same day | Old access still works | C | When needed | Owner | Evidence log, live lists | 6.2 | 5.16, 5.18 |
| AM-03 | Every account in the inventory and every app's user list is reviewed each quarter | Unused access piles up | D | Quarterly | Owner | Review log | 5.3 | — |
| AM-04 | Admin rights go only to the owner's account; services get the least rights that work | Misuse of admin rights | P | Always | Ansible | Code, live lists | 5.4 | 5.15, 8.2 |
| AM-05 | Every login by a person needs a second factor or a passkey; SSH takes keys only | Stolen or guessed password | P | Each login | Authelia, apps | Code, owner's view of settings | 6.4, 6.5 | 6.7, 8.2 |
| AM-06 | No shared logins; each service has its own token; emergency logins are off until switched on | Use that nobody can trace | P | Always | Owner, Ansible | Code, token lists | 4.7, 5.4 | 8.2 |
| AM-07 | Secrets live only in the encrypted vault file and in Vaultwarden, never in git | Leaked secrets | P, D | Each push | Pre-push gate, CI | gitleaks, vault check | 5.2 | 5.17 |
| AM-08 | Admin interfaces answer only over the private network, and each guest reaches only what it needs | Attack over the network | P | Always | Firewall rules | Code, live rules | 4.4, 6.4 | 6.7 |
| AM-09 | Sessions end after a set time | An open session is used by someone else | P | Always | Authelia, shells | Code | 4.3 | 8.5 |
| AM-10 | Logins and access changes are logged and raise an alert | Misuse is not noticed | D | Always | Loki, Alertmanager | Rules, alert history | 8.2 | 8.15, 8.20 |

### Changes

| ID | Control | Risk it answers | Type | How often | Who | Evidence | CIS IG1 | ISO 27001 |
|---|---|---|---|---|---|---|---|---|
| CM-01 | A real host run starts only from a commit that is on GitHub's `main` and whose CI is green | Unchecked code reaches a host | P, D | Each run | Guard (commit), owner (CI) | Run list, git, CI | 4.1, 4.2 | 8.9, 8.32 |
| CM-02 | Every push passes the local gate and CI; a red CI run on `main` is fixed | Errors or secrets go live | P, D | Each push | Gate, CI | CI history | — | — |
| CM-03 | The owner approves each commit before the push, and the commit points to a reason | Changes that nobody asked for | P | Each commit | Owner | Commit, linked record | — | 8.32 |
| CM-04 | A check run from the same commit is read before the real run | Unexpected effects on a host | P | Each run | Owner | Run list, evidence log | 4.1 | 8.32 |
| CM-05 | Each exception is written down with its reason, and its follow-up is done | Exceptions become normal | D, C | When needed | Owner | Change paper, commits | — | — |
| CM-06 | `tofu apply` runs only from up-to-date `main`; the encrypted state is committed and pushed at once | Real servers and code differ | P | Each apply | Owner | State commits, CI | 4.1 | 8.9 |

### Operations

| ID | Control | Risk it answers | Type | How often | Who | Evidence | CIS IG1 | ISO 27001 |
|---|---|---|---|---|---|---|---|---|
| OP-01 | Every guest and app that holds data is backed up each night; the policy names every exclusion | Lost data | C | Daily | pve, VM 120 | Code, job history | 11.1, 11.2 | 8.13 |
| OP-02 | One container and Vaultwarden are restored each quarter, and the time is measured | Backups that do not restore | D | Quarterly | Owner | Restore log | — | — |
| OP-03 | A copy leaves the house each day, and an offline copy is made each month | Fire, theft, ransomware | C | Daily, monthly | VM 120, owner | Job history, restore log | 11.4 | 8.13 |
| OP-04 | Scheduled jobs run, a failed or missed job raises an alert, nothing else runs in the no-touch windows, and the records are kept long enough to prove it | A job stops and nobody sees it | D | Daily | Timers, alerts, guard | Job history, run list | 8.1, 8.2 | 8.15 |
| OP-05 | Every host and service is monitored, and alerts reach the owner | An outage is not noticed | D | Always | Prometheus, Gatus, Loki | Rules, targets, alert history | 8.2, 17.2 | 5.24, 8.15 |
| OP-06 | Incidents are written down with their cause, and the follow-up is done | The same failure happens again | D, C | When needed | Owner | Incident files, commits | 17.1, 17.2, 17.3 | 5.24, 6.8 |

### New systems

| ID | Control | Risk it answers | Type | How often | Who | Evidence | CIS IG1 | ISO 27001 |
|---|---|---|---|---|---|---|---|---|
| NS-01 | A decision with reasons and risks is recorded before the system is built | Systems without a purpose or with unknown risks | P | Each system | Owner | ADR, risk register | — | — |
| NS-02 | The system is tested before it is used for real | A broken or open system goes live | P | Each system | Owner, CI | Evidence log, CI | — | — |
| NS-03 | At go-live it is in the inventory, backup, monitoring and logs, or the paper trail says why not | A system that nobody looks after | P | Each system | Owner, Ansible | Code, inventory | 1.1, 2.1 | 5.9 |
| NS-04 | A system that is no longer used is removed everywhere: guest, code, access, DNS and data | Forgotten systems stay open | C | Each removal | Owner | Commits, live lists | 3.5, 6.2 | 5.16, 5.18 |

## 4. Populations and samples

| Population | Source | How completeness is checked | Tested |
|---|---|---|---|
| Commits | `git log` of `main` up to the cut-off | GitHub holds the same history: local `origin/main` equals GitHub's `main` | 25 of 602 |
| CI runs | GitHub list of the `security` workflow on `main` | Every sampled commit must be inside a run; days with commits but no run are counted | All red runs, plus the run of each sampled commit |
| Real host runs | Rebuilt from the Loki export, see 4.2 | The 10 saved real runs must be in it; runs named in the evidence log are looked up in it | 25, or all if fewer |
| `tofu apply` | Commits that change the state file | Guests in the code against the live list of guests | All |
| Accounts, keys, tokens | Inventory 5.1 and code | Live lists from the owner's read-only commands | All |
| Scheduled jobs | Timers and jobs in the code | Live timer lists | All |
| Incidents | `docs/incidents/` with a date in the period | Search of the evidence log for outages without an incident file | All: INC-005, INC-006 |
| Exceptions | Change paper | Rebuilt run list against CI times: a run without a green CI must have an entry | All: CM-01-E1, CM-01-E2, CM-01-O1, CM-01-O2 |
| New systems | Roles, guests and ADRs added in git | Live list of guests and containers | All: AdGuard Home, Minecraft, Seafile, CT 121, Hermes, Pocket ID. Added later: the travel router, which has no code and so was missed by this source |
| Removed systems | Roles and guests removed in git | Live list of guests and containers | All: Pi-hole, Minecraft |

### 4.1 Commit sample

| | |
|---|---|
| Population | Every commit on GitHub's `main` with a commit date from 2026-11-28 00:00 +07 up to the cut-off |
| Cut-off | `fdf3cdcdfc085d63d046cee64228e79c3b1a172e`, 2026-12-27 13:32:55 +07, read after `git fetch` at 13:44:52 +07 |
| Size | 602 commits |
| Not covered | Commits made on 2026-12-27 after the cut-off |

**How both samples are drawn.** Seed: `20261227`. For each item, take the SHA-256 of `20261227:` followed by the item's key, and sort the items by that value. The first 25 are the sample. The key of a commit is its full SHA; the key of a run is its start time as `YYYY-MM-DDTHH:MM:SS`. Anybody can repeat this with any tool.

### 4.2 Real host runs: how the list is rebuilt

Written before the Loki export was made.

**Source.** Every Ansible module writes one line `ansible-<module> Invoked with ...` to the journal of the host it runs on. Alloy sends the journal to Loki on CT 116. The export keeps the time, the host, the login session and the module name. The rest of the line is dropped on CT 116.

**Lines to runs.**

1. All lines of all hosts go on one timeline, because one owner starts the runs one after another.
2. A new run starts at a `setup` line (fact gathering) that follows at least 45 seconds without a line on any host.
3. Exception: if the login session of that host was already open before the silence, the line belongs to the same run. This covers one long task, such as a package upgrade.
4. Lines on host `terminal` (CT 121) can also come from tests that run on CT 121 itself. They count as a host run only if another source names that run.
5. If the first line after a silence is not `setup`, the group is kept but marked "start unclear". `software-drift.yml` gathers no facts, so its runs land here.

**Check run or real run.** The first rule that applies decides:

1. A saved `play` log names the mode.
2. The evidence log names the mode, and a time within 5 minutes, or a commit and a host that fit only this group.
3. The group has an `ansible.legacy.copy` line on a host whose role has no `copy` task with `remote_src`. Ansible's copy action returns before this call in check mode (`plugins/action/copy.py`, `if self._task.check_mode`), so the group is a real run.
4. Everything else is **unknown**. An unknown group is counted and reported, and never enters the sample.

A missing `copy` line does not prove a check run: a real run that changes no file has none.

**Sample.** 25 real runs from the rebuilt list. With fewer than 25, all are tested. Each of the 10 saved real runs must be found in the rebuilt list. If one is missing, the rules are wrong. They are then changed once, and the paper shows the old rule, the new rule and the reason.

**Limits known before the export.**

- The list is rebuilt, not recorded. A run on a host that sent no journal to Loki at that time is missing.
- Real runs that changed a file are easier to recognise than real runs that changed nothing, so the list leans towards runs with changes.
- Loki keeps 720 hours. Lines older than that are gone from Loki, but may still be in the host's own journal (90 days by age, with the default size limit).
- `tofu apply` leaves no such line. Its population is the list of commits to the state file, tested in full.

### 4.3 What the rebuild showed (2026-12-27, after the export)

The owner exported the lines of all 30 days between 13:55 and 14:00 +07. For each day the number of lines equals Loki's own count, and no day hit the query limit. The export therefore holds everything that Loki still had, up to a few minutes before it ran.

**One rule was changed.** The first version of rules 2 and 3 gave 206 groups. All 10 saved real runs were in the list, but two of them were merged with the check run before them, and one group held two check runs. Ansible reuses an open SSH connection, so the login session stays the same from one run to the next.

| | Text |
|---|---|
| Old rule 3 | If the login session of that host was already open before the silence, the line belongs to the same run |
| New rule 3 | The same, but only if the line is not `setup`. A `setup` line after 45 seconds of silence always starts a new run |
| Added | A `setup` line on `pve` after guests, or on a guest after `pve`, starts a new run, because `host.yml` covers only `pve` |

The numbers below are those at the time of the draw. One run was recognised later, see "Correction after the draw" in section 7.

With the new rule there are 227 groups, and each of the 10 saved real runs is a group of its own. One saved check run has no lines: it ended with an error before it reached the host.

| Result | Groups |
|---|---|
| Real run, named by a saved log | 10 |
| Real run, named by the evidence log | 9 (three of them against CT 121) |
| Real run, by the `copy` rule | 79 |
| **Real runs in total** | **98** |
| Check run, named by a saved log | 11 |
| Unknown | 121 |

The 227 groups do not include CT 121. There, 36 groups come from an SSH login, so from a run and not from a local test. Only the three that the evidence log names are counted as real; the other 33 stay unknown. Some unknown groups are not runs of their own: a run against CT 121 also touches every other host for one second.

**Remaining limits.** Two runs less than 45 seconds apart are still one group (seen in R06, probable in R02). One run with a long pause can become two groups. The commit of a run is not in the lines; for runs without a saved log or an evidence entry it is taken to be the newest push to `main` before the start. The guard enforces this against GitHub since 2026-12-04, and only against the local copy before that.

## 5. Test plan

Methods: **inquiry** (ask the owner), **observation** (watch it or see the screen), **inspection** (read code or records), **re-performance** (do the check again). Inquiry alone never gives a pass.

| ID | Method and test | What counts as an exception |
|---|---|---|
| AM-01 | Inspection: code and inventory 5.1. Re-performance: compare live accounts, keys and app users with them | A live account or key in neither; an app with open sign-up |
| AM-02 | Inspection: each removal in the period. Re-performance: look for the removed access in the live lists | Removed access still present; removal later than the same day |
| AM-03 | Inspection: review log against the systems in scope, with the new ones | No review in the last quarter; a system in use that no review plan covers |
| AM-04 | Inspection: sudo, SSH and pve roles in code. Re-performance: live lists | Admin rights beyond the design |
| AM-05 | Inspection: Authelia rules for every site. Observation: account settings in the browser | A login by a person without a second factor or passkey, unless a signed risk covers it |
| AM-06 | Inspection: emergency switches in code. Re-performance: live token lists | A shared login; an unknown token; an emergency login left on |
| AM-07 | Re-performance: gitleaks over the whole history, vault file header, tracked files | A secret in git; an unencrypted vault file in any commit of the period |
| AM-08 | Inspection: firewall rules of every guest, with CT 121, Hermes, Seafile and the trap ports. Re-performance: live rules and policy | An open port or path that the design does not name |
| AM-09 | Inspection: session times in code, with Seafile, CT 121 and Hermes | A site or shell without a time limit, unless a signed risk covers it |
| AM-10 | Inspection: alert rules and the follow-up of AM-10-E1. Observation: an alert that arrived in the period | A login path without a log or alert; no proof that alerts arrive |
| CM-01 | Re-performance per run: commit on `main` and CI green before the start time | A run before the push or before CI was green, with or without an entry |
| CM-02 | Inspection per commit: result of the first CI run that contains it. All red runs: cause and time until green | A sampled commit without a green run; a red run left open without a reason |
| CM-03 | Inspection per commit: author, clear message, link to a backlog item, risk, ADR or evidence entry, approval. Approval that exists only in chat is "cannot be proven from the repo", never a pass | No reason found; unknown author; approval cannot be proven |
| CM-04 | Re-performance per run: a check run with the same playbook, hosts and commit before it | No check run found |
| CM-05 | Inspection: E1, E2, O1, O2 and whether each follow-up exists in code today. Run list against CI times | A follow-up that is missing; an exception without an entry |
| CM-06 | Inspection per state commit: parent on `main`, time, CI. Re-performance: guests in code against live guests | A guest that differs; state pushed late or from an old commit |
| OP-01 | Inspection: backup jobs in code against every guest and app. Re-performance: job results for each night | A guest or app without backup and without a written reason; a failed night without follow-up |
| OP-02 | Inspection: restore log. The timed restore is phase B | A quarter without the restore; no measured time |
| OP-03 | Inspection: USB log. Re-performance: off-site job results for each day | A missed day or month without follow-up |
| OP-04 | Inspection: each timer has a failure and a missed-run alert; run list against the no-touch windows; how long records are kept against what an audit of the period needs | A job without an alert; a run inside a window; records deleted that the period needs |
| OP-05 | Inspection: every host and site has a check. Observation: alerts that arrived | A host or service in use without a check |
| OP-06 | Inspection: incident files against the process, and each follow-up | No cause, no follow-up, or an outage without the record that the process asks for |
| NS-01 | Inspection per system: date of the ADR and risks against the first build commit | Built before the decision, or no risks recorded |
| NS-02 | Inspection per system: test in the evidence log before the first real use | No test recorded, or only after go-live |
| NS-03 | Inspection per system: inventory, backup, monitoring, logs | One missing without a written reason |
| NS-04 | Inspection per removal: code, DNS, firewall, inventory. Re-performance: live lists | A leftover guest, account, token, rule or data without a written reason |

## 6. How a result is rated

| Result | Meaning |
|---|---|
| Effective | Every test passed |
| Effective with exceptions | The control worked, but single items failed, and another control or a fix limits the effect. Also used when a part of the test could not be done; the reason then says so |
| Not effective | The control did not do what its sentence says, or failures are not single cases |
| Not tested | No reliable source, or the test belongs to phase B |

**Levels of an exception.** They were added after the tests and are a judgement, not a measurement. The result table shows the highest level of each control next to its result.

| Level | Meaning |
|---|---|
| High | Real damage is possible, and nothing else would notice or stop it |
| Medium | Damage is possible, and what else would catch it is late, incomplete or not proven |
| Low | Little damage, or something else already limits or catches it |

An exception that a signed risk already accepts is still named. A weakness that somebody could use now is told to the owner first and published only after the fix.

## 7. Results

Single items are in the [test sheet](itgc-full-2026-12-samples.md). Live facts were read on 2026-12-27 with one read-only command by the owner, and in the browser.

| ID | Result | Reason |
|---|---|---|
| AM-01 | Effective with exceptions, low | Every account on ten hosts, in Proxmox, GitHub and Tailscale is in the inventory; sign-up is off in code. Not tested: the user lists inside the apps |
| AM-02 | Effective with exceptions, low | The old key on VM 120 is gone, and Pi-hole left no access behind. AM-02-X1: SSH keys were compared by number, not one by one |
| AM-03 | Effective with exceptions, **medium** | The last review of accounts (2026-11-15) and of GitHub (2026-11-27) is within the quarter. AM-03-X1: GitHub grants grew again |
| AM-04 | Effective | Admin rights are as designed in the code on every host. The inventory row of `tofu@pve` leaves out two smaller roles that the code gives it (TofuNode, PVEMappingUser) |
| AM-05 | Effective with exceptions, low | No password login over SSH; the second factor is required in code. Emergency logins without a second factor stay accepted (R-023) |
| AM-06 | Effective | Every token is known; emergency logins are off in code |
| AM-07 | Effective | No secret in 1,200 commits; every vault version is encrypted |
| AM-08 | Effective with exceptions, **medium** | On nine guests the live rules for incoming and outgoing traffic equal the code, and the firewall settings of pve do too. A daily check compares the live Tailscale policy with the code. Not read: the Docker rules on VM 120 that protect the published app ports, and the address lists behind the guest rules |
| AM-09 | Effective with exceptions, low | Time limits are in code for Authelia, shells and every other site behind Authelia. AM-09-X1: Seafile is assessed in its own round (B-140). R-045 and R-050 stay accepted |
| AM-10 | Effective with exceptions, **medium** | Logs and alerts work, seen with real alerts (E-223, E-238). AM-10-E1 of November is still open |
| CM-01 | Effective with exceptions, **medium** | 21 of 25 runs passed. At least ten of the 99 recognised runs had no green CI (section 7.1) |
| CM-02 | Effective with exceptions, low | 23 of 25 commits were green at once, the other two later, with no host run in between. All 17 red CI runs of the period were followed by a green one (section 7.3) |
| CM-03 | **Not effective, medium** | For 7 of 25 commits the repo records an approval: one by a written rule for the update bot, six in the evidence log. Five more have one only in a private chat record. For 13 of 25 no approval was found. One commit names no reason |
| CM-04 | Effective with exceptions, low | 21 of 25 runs had a check run from the same commit first |
| CM-05 | Effective with exceptions, low | The follow-up of E1, E2, O1 and O2 exists. CM-05-X1: six runs and one `tofu apply` have no entry in the change paper |
| CM-06 | Effective with exceptions, low | Eight of eight state changes were pushed within about three minutes; the live guests equal the code. CM-06-X1: one apply ran before its code was committed, and one failed halfway. For the other applies nothing was found that shows from which commit they started |
| OP-01 | Effective with exceptions, low | 30 of 30 nights for all guests, Vaultwarden and ezBookkeeping, and every night for Seafile. Not read: the nightly database copies of Immich, which is switched off since 2026-12-26 |
| OP-02 | Effective with exceptions, **medium** | Design effective, operation proven only for app data. OP-02-X1: no full restore of a guest was ever timed (section 7.2) |
| OP-03 | Effective | 30 of 30 days off-site; one USB copy in the period, with a restored file |
| OP-04 | Effective with exceptions, **medium** | Every job ran; no run in a no-touch window. OP-04-X1 and OP-04-X2: records are kept too short |
| OP-05 | Effective with exceptions, low | All hosts and sites are covered. OP-05-X1: one alert path was dead for six weeks. OP-05-X2: a full disk on VM 122 raises no alert (B-137) |
| OP-06 | Effective with exceptions, low | Both incidents have a proven cause. OP-06-X1: one action has no date |
| NS-01 | Effective with exceptions, low | Every system has a decision record. NS-01-X1: one names no risk, one was accepted only after the build, and one is installed but still "proposed" |
| NS-02 | Effective with exceptions, low | The evidence log has a test for each system in use; the tests were read, not repeated. Hermes was accepted on 2026-12-21 with one failed test and some not run; most were closed on 2026-12-23 (E-227), three moved to B-119. The travel router passed its checks at home; the checks on another network are still open (B-111) |
| NS-03 | Effective with exceptions, low | Each system in use is in inventory, backup, monitoring and logs, or a reason is written down. The one missing alert is OP-05-X2. NS-03-X1: the travel router runs an old Tailscale version |
| NS-04 | Effective | Nothing is left of Pi-hole and Minecraft in the live lists |

**Total:** 5 effective, 20 with exceptions (14 of them only low ones, 6 with a medium one), 1 not effective. No exception is high.

**Correction after the draw.** A second AI agent, which tried to disprove this paper (section 9), found one more real run in the evidence log: `software-drift.yml` with a baseline write on `hermes`, 2026-12-21 16:16 (E-216). By rule 2 it belongs on the list, which makes 99 real runs and 120 unknown groups. Its draw value is above the 25th, so the sample stays the same. Other runs that only write a baseline may still be among the unknown groups; they read a host and change nothing on it.

**What the run results cover.** CM-01 and CM-04 cover only the 99 runs that could be recognised as real. Another 120 groups on pve and the guests stay unknown, and so do 33 logins on CT 121. About 40 of the unknown groups have ten lines or fewer; they look like side effects of runs against CT 121. For 67 larger ones, a real run on the same hosts follows within 30 minutes, so they are probably its check run. The rest can be check runs, or real runs that changed no file. The `copy` rule was tested on the saved logs: the mark is in 10 of 10 real runs and in none of the 11 check runs that reached a host. No other module separates the two reliably, so nothing more was classified.

### 7.1 The ten recognised real runs without green CI

| Date (+07) | Hosts | Reason | Allowed by | Where it is written |
|---|---|---|---|---|
| 2026-11-28 15:08, 15:16, 15:20 | gatus; five containers; docker | Run before the push; the rule was adopted that day | Nobody: found afterwards | Change paper, CM-01-E1 |
| 2026-12-21 14:58, 15:33 | hermes | GitHub started no CI job: account limit reached | Not named: E-212 says "one-time exceptions", without who allowed them | Only the evidence log, E-212 |
| 2026-12-21 16:16 | hermes, read only | The same | Not named | Only the evidence log: E-216 names the run, E-212 the exceptions |
| 2026-12-22 14:53, 14:55, 15:14 | pve; caddy, docker, monitoring; docker, monitoring | The same; passwords and tokens had to change before the repo became public | Owner, for this round | Only the evidence log, E-218 |
| 2026-12-27 10:47 | hermes | One CI job red because a download server failed | Owner | Change paper, CM-01-E2 |

CI was green later for all ten: run 46126290273 for the three of November (CM-01-E1), E-219 for the six of 2026-12-21 and 22, and commit 9fa8a44 for the last one (CM-01-E2). The evidence log says that the local gate had passed for the commits of 2026-12-21 and 22. For the three of November, no proof of that was found.

### 7.2 Restore tests (OP-02): design and operation

The first draft rated OP-02 "not tested". On the owner's request it is now rated from the evidence that exists; the timed restore of a guest stays in phase B.

| Part | Result | Evidence |
|---|---|---|
| Design | Effective | The [runbook](../runbooks/restore-test.md) names the guest, the steps, the pass criteria, the time measurement and the cleanup. The [policy](../policies/backup-policy.md) sets a target (same day) and a rhythm (each quarter) |
| Operation, app data in the period | Pass | Seafile, 2026-12-14: restored from the off-site copy into a separate test copy, checked, file hash equal, **65 seconds** (E-202). It held almost no data then, and the time does not include a rebuild of VM 120. Vaultwarden, 2026-12-23: database file from the USB copy equals the off-site copy (E-225) |
| Operation, app data before the period | For information | Vaultwarden and ezBookkeeping, 2026-11-14: restored and opened, without a time. Vaultwarden, 2026-11-27: database file from the off-site copy and from USB, both equal (E-142, E-143) |
| Operation, one full guest with its time | Not tested | No such restore is in the log. First due on 2027-02-15, so it is not late |
| Record | Exception | The Seafile test is in the evidence log, but not in the restore log |

### 7.3 All red CI runs of the period (CM-02)

Up to the cut-off, 17 of 242 runs of the `security` workflow were red. The time runs from the end of the red run to the end of the next green one. Three more runs are green today only because they were started a second time.

| Start (+07) | Red runs | Cause | Time until green |
|---|---|---|---|
| 2026-11-30 12:29, 16:13 | 2 | Test of the context-size check | 7 hours |
| 2026-12-05 00:41 | 1 | checkov and a test playbook | 9 minutes |
| 2026-12-13 00:41 | 1 | Upload of a build file to GitHub | 27 minutes |
| 2026-12-14 19:55 | 1 | Dashboard test | 20 minutes |
| 2026-12-21 13:37 | 1 | Weekly image scan stopped at its limit | 50 minutes |
| 2026-12-21 14:53 to 2026-12-22 14:40 | 8 | GitHub started no job: account limit | 25 hours |
| 2026-12-24 00:32 | 1 | checkov | 9 minutes |
| 2026-12-27 00:28 | 1 | Download of the Ansible collections | 12 hours |
| 2026-12-27 12:07 | 1 | Test of the comment rules | 34 minutes |

The cause is the step that failed, as GitHub shows it; the logs of the steps were not read.

## 8. Exceptions

23 exceptions: none high, 7 medium, 16 low. The levels are explained in section 6. Medium ones come first.

| ID | Level and reason | What happened | Cause | Smallest fix (proposal) |
|---|---|---|---|---|
| CM-03-X1 | **Medium.** A change that nobody asked for could go live. CI and the check run would catch a broken change, but not an unwanted one | More than half of the sampled commits have no recorded approval. The agent and the owner use the same account | Approval is a chat message. The evidence log notes it for some rounds only, and session files on CT 121 start on 2026-12-22 | For a later round: one line in the commit message, `Approved: chat <date time>`. **Limit:** the agent writes that line itself, so it proves nothing alone. At each quarterly review, a small sample must be compared with the chat record |
| CM-01-X1 | **Medium.** Unchecked code could reach a host. The local gate runs nearly the same checks, but the same person can skip both | Ten real runs without green CI (section 7.1), four of them in the sample | Before the rule was in use; GitHub's account limit; a broken download server | None new. The guard has compared each run with GitHub's `main` since 2026-12-04; whether CI is green stays the owner's check |
| OP-02-X1 | **Medium.** After a loss of the disk, a guest backup could turn out to be unusable, or the restore could take longer than planned. Restores of Vaultwarden, ezBookkeeping and Seafile are proven, and most of the rest can be rebuilt from code. A restore of Immich's database is not in the log either | No full restore of a guest is in the log, so none was ever timed | The first quarterly test is due on 2027-02-15 | Do the timed restore of the existing runbook in phase B, and add the Seafile test to the restore log |
| AM-08-X1 | **Medium.** If these rules were missing, app ports on VM 120 would be open to the home network. The apps with personal data still have their own login, but no daily check would report it | Test gap: the live Docker rules on VM 120 and the address lists behind the guest rules were not read. No fault was found | They were not in the owner's read-only command | Add both to the next read-only command |
| AM-10-E1 | **Medium.** A new account, right or key would stay unseen until the next quarterly review. Alerts exist for logins through Authelia, for SSH to Proxmox from outside Tailscale, for unexpected sudo and for a changed Tailscale policy | No alert when a Proxmox account, token or right, or an SSH key changes | Not built since November (B-52) | Build B-52, or accept the risk with a date |
| AM-03-X1 | **Medium.** Each grant is one more way to the GitHub account. Only the quarterly review would catch a misused one | GitHub grants grew from 15 to 20. At least 15 show no use in the last quarter. The owner states that all are still used | The lab's own rule says "never used in the quarter = not needed", but GitHub's display is not always right | Remove what is really unused, or change the rule. Next review: 2027-02-15 |
| OP-04-X2 | **Medium.** An attack found at the quarterly review could no longer be traced. Alerts catch many cases earlier | Loki keeps 30 days. CT 115 and CT 116 keep about a week of their own log, so Caddy's access log is gone after 30 days | The size limit of the journal is reached long before 90 days. The log page accepts that limit, but the data inventory promises 90 days for Caddy's log | Decide the needed time first. If it is a quarter, set Loki to 90 days after a look at its disk use |
| AM-01-X1 | Low. An unknown user in an app would be missed. Sign-up is off in code | Test gap: user lists inside the apps were not read | The services on VM 120 were paused | Read them at the next quarterly review |
| AM-02-X1 | Low. A wrong key in the place of a right one would be missed. The number of keys on each host is right, and the old key of November is gone | Test gap: SSH keys were compared by number only | The owner's read-only command counted the keys and did not show which they are | Compare the fingerprints at the next quarterly review; B-52 would do it each day |
| AM-05-X1 | Low. A stolen password would be enough for an emergency login. These logins are off until switched on, and answer only on the private network | Emergency logins have no second factor | Accepted in the signed risk R-023 | None |
| AM-09-X1 | Low | The signed risk R-050 does not name Seafile | Seafile is assessed in its own round (B-140) | Decide in that round |
| CM-02-X1 | Low. Errors could stay on `main`. The next green CI run showed that they did not, and no host run came in between | Two of 25 commits were not green at first | One real error, fixed 12 minutes later; one time CI started no job | None |
| CM-04-X1 | Low. An unexpected change would be seen only afterwards. The run itself shows each change, and monitoring reports a broken service | R15 and R16: no check run from the same commit. R13: the check covered two of seven guests. R01: the check ran a few minutes before its code was committed | Several quick repairs of a new system; a second step with other hosts; the rule was adopted that day | `play` prints a warning when no check run of the same commit and limit is saved |
| CM-05-X1 | Low. The list of exceptions looks shorter than it is. The evidence log has all of them | Six runs without CI and one `tofu apply` from uncommitted code are missing in the change paper | They were written into the evidence log only | One entry for the six runs and one for the apply |
| CM-06-X1 | Low. Code and real servers could differ. The next `tofu plan` would show it, and the live guests equal the code | CT 114, 2026-12-12: the apply ran before its code was committed (E-196). CT 121, 2026-12-22: the apply failed halfway, and the state was committed with a message that names the full change | The agent had only staged the change. Proxmox's protection blocked the second one | None beyond the entry in CM-05-X1 |
| OP-01-X1 | Low. A missing copy would stay unseen in this paper. While Immich ran, a daily check on pve raised an alert when the newest copy was older than two days. Since Immich is off, it only checks that a copy exists | Test gap: Immich's nightly database copies were not read | They were not in the owner's read-only command | Read them at the next quarterly review |
| OP-04-X1 | Low. A run is harder to prove afterwards. Loki and the evidence log still hold its traces | Run logs before 2026-12-25 are gone, so the run list had to be rebuilt | `play` kept 20 logs | None: 500 logs are kept since 2026-12-26 (ADR-027 A15). Older logs on CT 121 stay lost; the admin PCs were not checked |
| OP-05-X1 | Low, because it is repaired. A failed backup would not have been reported by Proxmox. The daily check on pve and healthchecks.io would have caught it, and no backup failed | Proxmox's own alert rule never worked from 2026-11-14 to 2026-12-26. Its other messages in that time were not checked | Two conditions that can never both be true; only the target was tested, not the rule | Repaired and tested (E-238). Test each alert through its rule |
| OP-05-X2 | Low. A full disk could stop Hermes, a personal assistant that no other service needs | No alert for a full disk on VM 122 | The alert rule covers only containers and pve | Already planned (B-137) |
| OP-06-X1 | Low. The action can be forgotten. It stays in the backlog (B-126) | INC-006 action 3 has no date | Left open as a decision | Decide it, or give it a date |
| NS-01-X1 | Low. A system could go live although nobody has accepted its risks. Minecraft was removed the same day; for the other two, the risks were signed within about a day | Minecraft: decision in the same commit as the code, no risk named. Hermes: recorded with its risks on 2026-12-19, built on 2026-12-20, accepted on 2026-12-21. Travel router: installed on 2026-12-20, its risks signed one day later, and ADR-029 still says "proposed" | The decision is signed at the end of the work | One rule: the ADR is accepted before the first `apply` or first use |
| NS-02-X1 | Low. A fault could show up only in use. Neither system can reach the lab, except to ask AdGuard for DNS | Hermes was accepted with one failed test and some not run. Most were closed on 2026-12-23 (E-227), three moved to B-119 and some were dropped. The travel router's checks on another network are open (B-111) | Some tests need real use or another place | None: finish the checks in B-111 and B-119 |
| NS-03-X1 | Low. A known flaw in the old version could be used against the router. Its node may only ask DNS on AdGuard, and no device may reach it over the tailnet | The travel router runs Tailscale 1.92.5, older than the other nodes. R-073 names this version and is signed | It comes with the vendor's firmware (4.11.5). The vendor gives no date for a newer one (owner's information) | None now. Next look: the monthly check in January 2027 |

**Controls that nobody needs.** None of the 26 is without use. For one person, a written approval of each documentation commit costs more than it gives; approval matters most for code that reaches a host.

## 9. Conclusion

Within the limits of section 2, the daily controls worked: the backups that were read, the off-site copy and the scheduled checks ran on all 30 days without a failure. Accounts and firewall rules matched the design on the one day they were read, 2026-12-27. The weak side is proof: for many approvals, some exceptions and older logs there is no complete record. One control, the approval of changes, is **not effective** for that reason. No exception is high. The seven medium ones are about approvals, runs without green CI, the missing restore of a full guest, rules that were not read, changes of access without an alert, GitHub grants, and how long logs are kept.

A read-only AI agent tried to disprove these conclusions once. Its points were checked in the repo and then changed six ratings (AM-01, AM-08, CM-06, OP-01, NS-02, NS-03), the numbers of CM-01 and CM-03, and several exceptions. Later a reviewing agent read both files once; its points changed AM-02 and CM-04 and added section 7.3. Neither is an independent review.

**Asked, but not answered:** on which days a check at healthchecks.io was down, and whether an installed GitHub app or a token can reach every repository of the account.

| Role | Name | Date | Signature |
|---|---|---|---|
| Prepared by | Phat | | |
| Reviewed by | | | |

## 10. Update (2026-12-28, B-52)

Appended 2026-12-28; sections 1–9 are unchanged, and so is the rating of AM-10 for the period.

| Exception | Status |
|---|---|
| AM-10-E1 no alert on access changes | **Closed 2026-12-28** (E-246): `homelab-check` compares accounts, keys, admin groups, sudo rules and Proxmox rights with the code every day. A throwaway key on one container gave an Urgent message, and a second one after its removal. What stays: access made and undone between two checks is not seen, root on a guest can fake that guest's answer, and root on pve can change the check itself ([limits](../decisions/ADR-014-continuous-compliance-monitoring.md#build-notes-2026-12-27-c2-b-52-round-part-109)). Not tested live: an unknown Proxmox account, token or right, and the first run by the timer on 2026-12-29 |
| AM-02-X1 SSH keys compared by number only | Open until the quarterly review. The daily check now compares the keys themselves; its first comparison found no difference (E-246) |
