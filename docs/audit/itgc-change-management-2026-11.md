# ITGC note ITGC-CM-01: Change management (host runs)

| | |
|---|---|
| Ref | ITGC-CM-01 (note, not a tested workpaper) |
| Entity | homelab-iac: every change to pve, its guests and their services |
| Prepared by / date | Phat (owner), 2026-11-28; drafted by the AI coding agent from git, CI and Loki records (R-028) |
| Related | [ADR-011](../decisions/ADR-011-no-cd-by-design.md) (no CD), [ITGC-AM-01](itgc-access-management-2026-11.md), R-012, R-039, [evidence log](../evidence-log.md) |

Append-only: new entries go at the end with their date; earlier entries are not edited.

## 2026-11-28: control statement

**CM-01**: A real host run (`ansible-playbook` without `--check`, `tofu apply`) is made only from a commit that is on `origin/main` and whose CI run is green. The `--check --diff` or `plan` read before it is made from that same commit. Evidence times (commit, push, CI, check, real run) come from git, the CI run and Loki (Ansible `Invoked with` lines), not from estimates.

| | |
|---|---|
| Risk addressed | Unreviewed or unscanned code reaches a host; the evidence trail does not match what ran |
| Type | Detective (evidence review) plus owner discipline. The pre-push gate (`hooks/pre-push`, `scripts/pre-push-check.sh`) checks each pushed commit, but there is no branch protection (R-039, free plan) and nothing technical blocks a run from an unpushed commit, so the control is not preventive |
| Frequency | Each host run |
| Mapping | CIS 4.1, 4.2; ISO 8.32, 8.9; CSF PR.PS-01 |
| Evidence | Per run in the evidence log: commit SHA, CI run ID and its green time, check and real run times from Loki |

## 2026-11-28: exception CM-01-E1 (B-58 round, E-148)

| | |
|---|---|
| Date of event | 2026-11-28 |
| What happened | B-58 firewall rollout: the `--check --diff` runs on all 7 hosts (15:00:24–15:03:29) ran from the uncommitted working tree, before commit `7f90fe6` (15:04:15). The real runs (CT 117 15:08:43 to VM 120 15:22:17) came after the commit but before the push (15:32:22) and before CI run 46126290273 was green |
| Found by | Audit part 20, F-02; times from git and Loki in the E-148 addendum |
| Impact | `git diff 7f90fe6 070bfc8 -- ansible scripts .github` is empty, so what ran equals the pushed, CI-green content. No host received unscanned code in the end; the order of steps broke the control |
| Severity | Low (content matched; one occurrence) |
| Remediation | Rule adopted 2026-11-28: host runs only from pushed code with CI green, times from git/Loki. Applied from round part 21 (E-149: real run on VM 120 only after the push and CI green) |
| Status | Closed 2026-11-28; re-tested at each later host run |

## 2026-11-28: update, control now preventive + detective (B-61 round, part 23)

| | |
|---|---|
| Change | `ansible/cm01-guard.yml` is imported as the first play of every site playbook (`host.yml`, `services.yml`, `update.yml`, `software-drift.yml`). It runs once on the controller, also under `--check`, and stops the run before any host task unless `git status --porcelain` is empty (no uncommitted or untracked files) and `HEAD` equals the local `origin/main` ref |
| Type | Preventive (the guard) plus detective (evidence review as above). The guard does **not** `git fetch`: it trusts the local `origin/main`, so the owner runs `git pull --ff-only` first and still confirms the CI run is green; a missing `origin/main` ref or a git error also stops the run |
| What it does not cover | CI status (no token on the controller, ADR-011), `tofu apply` (covered by the CLAUDE.md rule: clean, up-to-date main), playbooks run with a hand-edited copy outside the repo |
| Exception path | `-e cm01_override='<reason>'` (emergency only, e.g. a fix that must land before CI can run). The run continues with a loud warning that names the reason and the problems ignored. Each use is logged here as a new **CM-01-E&lt;n&gt;** entry (reason, commit, times from git and Loki); a run with an override and no entry is itself a finding |
| Test | 2026-11-28, scratch clone, `--check --limit` on an unreachable fake host (no real host): clean tree and HEAD = origin/main → later play runs; uncommitted change, untracked file, HEAD ahead of origin/main, no origin/main ref → stopped before the later play (exit 2); override → warning, later play runs; blank override → stopped. `ansible-lint` production passes |

## 2026-11-28: update, guard runs under --tags (audit part 26 F-01, round part 27)

| | |
|---|---|
| Finding | Audit part 26, F-01 (High): the guard play had no tags, so `--tags upgrade` (or any `--tags X`) skipped all of its tasks and the playbook reached the hosts unchecked |
| Change | `tags: always` on the guard play in `ansible/cm01-guard.yml`; its tasks inherit it, so any `--tags X` still runs the guard first |
| Test | CI step "CM-01 guard still runs with --tags" runs `ansible-playbook <pb>.yml --list-tasks --tags upgrade` for host, services, update and software-drift (parse only, no host contact) and fails unless the guard task is listed. Locally on 2026-11-28: listed in all four with the fix; `host.yml` without the fix lists no guard task, so the step fails |
| Known limits (accepted) | `--skip-tags always` and `--start-at-task` skip the guard; ad-hoc `ansible` commands do not run it (denied to the agent from F-04; the owner's discipline covers the owner); `tofu apply` is covered by the CLAUDE.md rule only; the guard does not check CI status (no token on the controller, ADR-011). Each is a deliberate owner act, not an accident; evidence review stays the detective control |

## 2026-11-28: observation CM-01-O1, ad-hoc Ansible on the controller outside the guard (2026-11-20..27)

| | |
|---|---|
| Type | Observation, not an exception: no run contacted a host, so CM-01 (host runs) was not breached |
| Severity | Info |
| Found by | Round part 27 (E-153): replay of every agent Bash command in the Claude Code session transcripts (84 files, subagents included) through the old and the hardened guard hook; the transcript's `permissionDecision` shows who approved each call |
| What happened | Before F-04 the agent ran ad-hoc `ansible` 6 times, as template-rendering shortcuts on the controller. All 6 were approved by the owner at the ask prompt (`Bash(ansible:*)` was an ask rule; `user_temporary`, scope once). `debug` runs on the controller and opens no connection; every run on inventory hosts failed at vault decryption before any task |
| Remediation | F-04: the guard hook denies `ansible`, `ansible-console`, `ansible-pull` and `python -m ansible` (`ansible --version` allowed), commit `d758613`; `Bash(ansible:*)` moved from ask to deny in `.claude/settings.json`; ad-hoc Ansible is owner-only (CLAUDE.md, R-028) |
| Status | Closed 2026-11-28 |

| # | Time (Asia/Bangkok) | Session | Module, args (summary) | Targets | Host contact | Result | Class |
|---|---|---|---|---|---|---|---|
| 1 | 2026-11-20 14:46:49 | 0136be5a | 2× `debug`: count and list of `phat_ssh_keys` (public keys) | localhost | none | vault decrypt error | read-only |
| 2 | 2026-11-20 23:13:58 | cbda3e75 | `debug`: render `loki-rules.yml.j2`, `-c local` | localhost | none | ran | read-only |
| 3 | 2026-11-21 14:48:13 | 7525718d | `debug`: `regex_search` test | localhost | none | vault decrypt error | read-only |
| 4 | 2026-11-23 17:36:55 | 4a69ef4b | 3× `debug`: render `daemon.json.j2` and `config.alloy.j2`, `var=retention_enforce` | docker; pve, gatus; pve (inventory names) | none (`debug` runs on the controller; all 3 failed at vault decryption) | vault decrypt error | read-only |
| 5 | 2026-11-27 17:28:56 | 27aef6b9 | 4× `copy`: rendered offsite unit templates to the agent's scratchpad, `-c local` | localhost | none | all 4 failed at vault decryption, nothing written | state-changing module, local scratchpad only, failed |
| 6 | 2026-11-27 21:59:41 | 336b2b69 | `debug`: `lookup('file', security.yml)` with `json_query`, `-c local` | localhost | none | jmespath missing error | read-only |

Text-only matches, not runs (7, auto-approved by the auto-mode classifier as no ask rule applied): 2026-11-16 two heredocs writing evidence and backup-policy text that quotes an owner command, and a subagent's `grep … ansible --include` argument; 2026-11-21 a `grep` path argument, a `grep` pattern, a heredoc writing the B-31 row (it quotes the read-only `-m ansible.builtin.shell` command for the owner on 5 hosts), and a commit-message line.

Correction: the round part 27 interim report counted "13 true positives, including `-m ansible.builtin.shell` on 5 hosts". Wrong: 6 of the 13 were real runs and 7 text; the `-m shell` command was never run, only written into the B-31 row.

## 2026-11-29: update, extra-vars limit (audit part 28 A-34, round part 34, E-159)

| | |
|---|---|
| Finding | Audit part 28, A-34 (Low): extra vars outrank `set_fact`, so `-e '{"cm01_problems": []}'` (or a forged `cm01_git`) passes the guard with no OVERRIDE banner; this was not in the known limits |
| Known limits (accepted, added) | Any `-e` that sets a `cm01_*` variable defeats the guard silently. Like `--skip-tags always`, it is a deliberate owner act, not an accident; the agent cannot run a real playbook (guard hook, R-028) |
| Detection | None automatic. The audit proposed a Loki search for `cm01_`; it would find nothing, because the guard runs on the controller (`delegate_to: localhost`) and extra vars reach no host log. The detective control stays the evidence review of host runs; a `-e cm01_*` seen in any run's command or evidence is itself a finding |
| Follow-up | [B-70](../cis-ig1-assessment.md) (owner decision 2026-11-30): compute the verdict inline in the assert so `-e cm01_problems=...` cannot override it; separate round. The limit above is accepted until then |

## 2026-11-30: update, extra-vars limit fixed in code (B-70, round part 35, E-160)

| | |
|---|---|
| Change | `ansible/cm01-guard.yml` has no verdict variable left: two asserts call `lookup('pipe', ...)` for `git status --porcelain`, `git rev-parse HEAD` vs `origin/main` and the Bangkok clock inside `that`. Extra vars outrank `set_fact` and `register`, and also the old task var `cm01_hhmm`, so each of those could be forged; a lookup cannot. A git error fails the lookup, so the run stops (fail closed) |
| Test | `scripts/test-cm01-guard.sh` (CI and pre-push gate): static, every assert `that` reads no name but `lookup`/`range` and its `when` only `cm01_override`; behaviour, on a temp repo, a dirty tree, a HEAD ahead of origin/main and 03:00 each stop with forged `cm01_problems`, `cm01_git` and `cm01_hhmm`, while a clean tree passes and `cm01_override` still runs with the banner. Against the old guard it fails (all three forged runs exit 0) |
| Known limits | The 2026-11-29 extra-vars limit is withdrawn once the owner's live `--check` proof is logged. Unchanged: `--skip-tags always`, and `-e cm01_override` (the intended emergency path, with banner and a CM-01-E entry) |

## 2026-11-30: update, live proof logged (B-70, E-160)

| | |
|---|---|
| Live proof | Owner, ExpertBook, after 19:31 +07: HEAD = local origin/main = `4309d83`, one untracked file, `software-drift.yml --limit gatus --check --diff -e '{"cm01_problems": []}' -e cm01_hhmm=1200`: the origin/main assert stopped the run ("CM-01: 1 uncommitted or untracked files"), no task ran on the host. Forged `cm01_problems` proven ignored live; forged `cm01_hhmm` (the run was outside the windows either way) is covered by `scripts/test-cm01-guard.sh` |
| Known limits | The 2026-11-29 extra-vars limit is withdrawn. Unchanged: `--skip-tags always`, and `-e cm01_override` with its banner and a CM-01-E entry |

## 2026-11-30: observation CM-01-O2, gate fixtures pushed to a PR branch ([INC-005](../incidents/INC-005-gate-fixtures-pushed-to-pr-branch.md), round part 36)

| | |
|---|---|
| Type | Observation, not an exception: no host run, main unaffected, nothing merged, so CM-01 (host runs) was not breached. It is a failure of the pre-push gate, the control in front of CM-01's "pushed, CI-green main" input |
| Severity | Medium (an unreviewed change reached a GitHub branch with an open PR; the merge step, owner-only, was the remaining barrier) |
| What happened | A push from a linked worktree ran the gate with git's exported `GIT_DIR`; the fixture tests committed 7 commits onto Renovate PR #2's branch, which was pushed with them (head `44c822d`, deletes most files), moved the local `origin/main` and set `core.bare=true`; the gate reported a pass for the wrong commit |
| Remediation | Local repair 2026-11-30 21:28 (owner OK); B-73: the gate and fixture tests unset the inherited git environment, `scripts/test-git-env.sh` in CI and the gate; pushes only from the main checkout; PR branch restored by force-with-lease after B-73 is on CI-green main (owner OK) |
| Status | Open until the PR branch is restored |

Update 2026-11-30: CM-01-O2 closed (E-162). B-73 on main (`8503822`, CI 46443750006 green); PR #2's branch restored by force-with-lease from the main checkout at 22:04:25 +07 as `43f7138` (the 4 commits rebased onto `058d254`, because the new gate refused the old base); gate and `git ls-remote` name `43f7138`; PR CI green. Nothing was merged in between ([INC-005](../incidents/INC-005-gate-fixtures-pushed-to-pr-branch.md))


## 2026-12-04: update, guard also compares with GitHub (B-66, A-43, round part 41, E-170)

| | |
|---|---|
| Change | The second assert in `ansible/cm01-guard.yml` adds `HEAD == git ls-remote origin refs/heads/main` (read-only, nothing fetched or changed locally), so a PC whose local origin/main is stale stops too. The run now needs GitHub reachable; offline only `-e cm01_override` |
| Test | `scripts/test-cm01-guard.sh`: a bare fixture "GitHub"; new case "HEAD == local origin/main but GitHub main differs" stops (fails against the old guard) |
| Known limits | CI green is still checked by the owner, not the guard. Unchanged: `--skip-tags always`, `-e cm01_override` with its banner and a CM-01-E entry |

## 2026-12-27: exception CM-01-E2, a real run while one CI job was red (round part 103, E-242)

| | |
|---|---|
| Date of event | 2026-12-27 |
| What happened | One check run (10:45:06 to 10:46:14 +07) and one real run (10:47:42 to 10:49:16) of `services` on `hermes` from commit `3423ea7`, while CI run 51982641257 was red. Clean tree, HEAD = GitHub's main; the guard passed and `cm01_override` was not used |
| Reason | A security fix was waiting and its code was already public. Only the job `ansible-lint` was red: Ansible Galaxy answered 503 to its download of the collections, before the job tested anything. The other 7 jobs were green |
| Approved by | Owner, in chat, 2026-12-27 about 10:32 +07, before both runs: for this commit and `hermes` only, and no push to main before the job is green |
| Skipped | The CI job `ansible-lint`: lint, generator checks, script tests, render tests, alert rule tests |
| In its place | The job's steps on CT 121, 10:35 to 10:43, in fresh clones at `3423ea7`, with the collection, ansible-core and ansible-lint versions that CI pins. All passed except the steps in the next row. One alert rule test first stopped because `/tmp` was full, and passed with its temporary files on disk |
| Not covered | The terminal render test fails without `gpg`, as it does on the older code. Not run: `fish -n` (no fish), the unreachable-host test and the USB copy test (blocked for the agent), the Galaxy download |
| CI afterwards | The job was never green on `3423ea7` itself ([run 51982641257](https://github.com/ixphat/homelab-iac/actions/runs/51982641257), not rerun). `ansible/requirements.yml` now installs the same collection versions from the official GitHub repositories, pinned by commit, not from Ansible Galaxy (`36c9f9f`, `9fa8a44`; ADR-009 update 2026-12-27). [Run 52063972857](https://github.com/ixphat/homelab-iac/actions/runs/52063972857) on `9fa8a44` is green, all 8 jobs; the run before it, 52060694092 on `36c9f9f`, was red only on our own disk tool check. The green run covers the code of `3423ea7`: `9fa8a44` contains it, and the two commits after it change only the collections' source, Renovate, the inventory, one check and docs. Those two commits are the CI fix and reached main before the job was green. The owner approved both pushes in the part 106 chat on 2026-12-27, each before it was pushed, as an exception while main was red |
| Impact | None seen: only the expected tasks changed, failed=0, and Hermes works (E-242) |
| Severity | Low (one host, approved before the run, the tests repeated locally) |
| Remediation | None: the rule stays. The guard does not check CI, so the owner's decision was the only control here |
| Status | Closed 2026-12-27 |

## 2026-12-27: exception CM-01-E3, six real runs while CI started no job (found by the [ITGC audit](itgc-full-2026-12.md), CM-05-X1)

Written after the fact. Until now these runs were recorded in the evidence log only (E-212, E-216, E-218, E-219).

| | |
|---|---|
| Date of event | 2026-12-21 and 2026-12-22 (+07) |
| What happened | Six real runs from commits with no green CI run: 2026-12-21 14:58 (`hermes`, `20da443`), 15:33 (`hermes`, `de8d350`), 16:16 (`software-drift.yml` with a baseline write, `hermes`, after `00302d8`; it writes on the controller only); 2026-12-22 14:53 (`pve`), 14:55 (`caddy`, `docker`, `monitoring`), 15:14 (`docker`, `monitoring`), all three from `e238a73` |
| Reason | GitHub started no CI job: the account's included quota was used up (E-212). On 2026-12-22 the credentials had to change before the repo became public (E-218) |
| Approved by | 2026-12-21: not on record (E-212 names one-time exceptions, not who allowed them). 2026-12-22: the owner, for that round (E-218) |
| In its place | The local pre-push gate passed for the commits, and `git ls-remote` matched (E-212); on 2026-12-22 also a check run read before every real run (E-218) |
| CI afterwards | [Run 51012575597](https://github.com/ixphat/homelab-iac/actions/runs/51012575597), attempt 2, on `8965d1c`, green on all 8 jobs (E-219). It tested the tip, which contains these commits, not each commit on its own |
| Impact | No damage is recorded. Unchecked code could have reached a host |
| Severity | Medium, as CM-01-X1 of the audit |
| Remediation | None new: the repo is public since 2026-12-22, and E-219 closed the exceptions |
| Status | Closed 2026-12-22 (E-219); entry written 2026-12-27 |

## 2026-12-27: exception CM-01-E4, a `tofu apply` from uncommitted code (2026-12-12; found by the ITGC audit, CM-05-X1 and CM-06-X1)

Written after the fact. Until now it was recorded in E-196 only.

| | |
|---|---|
| Date of event | 2026-12-12 |
| What happened | The first of two applies that removed Pi-hole (CT 114) ran from the main checkout before the agent's two staged changes were committed. The owner's state commit then took the whole index, so `ec00942` holds three items under a state message |
| Reason | The agent left files staged during a handoff |
| Approved by | Not on record as an exception. The plan was the reviewed one (1 change, `protection` only) |
| Impact | None: the applied code is the code in `ec00942`, which passed the gate and CI (E-196) |
| Severity | Low |
| Remediation | Owner commit commands name the file, and the agent stages only right before its own commits (E-196) |
| Status | Closed 2026-12-12; entry written 2026-12-27 |
