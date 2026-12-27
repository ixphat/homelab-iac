# Security audit: Seafile on VM 120 (2026-12-27)

Status 2026-12-27: SF-1 and three places with the same cause are fixed: live on pve, and on VM 120 proven by a check run ([Fixes](#fixes)). SF-1's `file:line` is the code before the fix, `3423ea7`. This report holds the fixed and the accepted findings. Update 2026-12-28: the rest is fixed and live, or accepted, see the [addendum](#addendum-2026-12-28-second-round); nothing of this audit is open.

| | |
|---|---|
| Scope | `ansible/roles/seafile`, `scripts/seafile-restore-test.sh`, and what they depend on: the roles `docker`, `offsite_backup`, `firewall`, `caddy`, `authelia`, `alloy`, `monitoring`, `syncthing`, the inventory, ADR-012, ADR-023, the risk register. After SF-1: every role, script and timer in the repo, for the same cause. Out of scope: Seafile's own source beyond what a finding needs, Authelia itself, active tests |
| Layers run | L1 CI scanners and the newest image scan, L2, L3; L4 none |
| Baseline | HEAD `3423ea7`. Its CI run 51982641257 was red in `ansible-lint` only, because Ansible Galaxy was down (E-242) |
| Method | [method.md](method.md); RoE n/a (no active test) |
| Cost | One `disprover` run, 326,006 tokens, 109 tool calls, 216 s, 63 files read. The main agent's review was not recorded |
| Result | 20 candidates: 16 confirmed (1 Med, 6 Low, 9 Info), 4 disproved |

## What was tested

- **Can a hijacked Seafile container reach other apps or root on VM 120?** Not directly (SF-15). Through SF-1 it could have, at a real run by the owner; fixed.
- **Who can log in?** Only the owner's Authelia account and the local break-glass admin. The SSO account cannot log in to the API with a password (SF-20). Sign-up, share links and upload links are off (SF-17).
- **Can the container change its own backups?** No (SF-16).
- **Live, one read-only command and a look by the owner:** the container is not privileged, has no added capabilities and one mount, `/opt/seafile-data`. Its settings file has mode 0600 in a folder with mode 0700. There are no share or upload links. The Seafile and the off-site backup jobs of 2026-12-27 ended without an error.

## Fixed

| ID | Sev | Position | File:line | Finding | Impact | Fix | CIS / CSF / ISO |
|---|---|---|---|---|---|---|---|
| SF-1 | Med | P3 + a real run by the owner | `ansible/roles/seafile/tasks/main.yml:54-69` | Root's Ansible task edited `seahub_settings.py` in a folder that the Seafile container controls, and followed links there | A hijacked container could have had a file of its choice on VM 120 overwritten at the next real run, and so become root there, with every app on it | The block is written from inside the container | 4.1 / PR.PS-01 / 8.9 |

A search for the same cause in the whole repo found three more places. They were fixed in the same round and not rated separately.

## Fixes

| Commit | Place | What changed | Proof |
|---|---|---|---|
| `43f5eab` | Seafile settings (SF-1) | `docker exec` with the block on stdin; a link can only point inside the container | Scratch test with a planted link: the old code changes the host file, the new code does not. The file it writes is byte-identical to the old module's. Check run on VM 120: compared in the real container, no difference |
| `383ac51` | Syncthing settings | Set through Syncthing's API; root no longer edits `config.xml` | The same test with a real Syncthing 2.2.0: old changes the host file, new does not. Check run on VM 120: all five groups of settings read live, no difference |
| `143ff2f` | Alloy's read access to log files | The access list is set on the named path only, never on a link's target | Scratch test of `setfacl` with planted links to a file and a folder: without the option that `follow: false` adds, the target changes; with it, it does not. The Ansible module itself was only read. Check run and real run on pve: no change, the access is as before |
| `894ef2e` | Results file of `homelab-check` on pve | Prepared in a folder that only root can write, then moved into place | Scratch test: the old code changes the planted link's target, the new code does not. `scripts/test-homelab-check.sh` checks that no temporary file is left. Live on pve: the unit succeeded, all 14 checks of a Sunday arrived in Prometheus |
| `6681b01` | Policy rule HL-07 | CI and the pre-push gate refuse a role task that writes below an app's own folder as root ([policy as code](../compliance/policy-as-code.md)) | Eight unit tests; green on the repo |

Nothing had to change on VM 120: the problem was in what a run would do, not in the state of the machine. The run logs on CT 121 show no run on VM 120 between the finding and the fix; the logs on the PCs were not looked at.

Limits of the first round (the look for signs and the first real write came later, see the [addendum](#addendum-2026-12-28-second-round)):

- SF-1 is proven from source and in a scratch test, not on VM 120. Nobody looked for signs that it was ever used; the settings in both apps are as the repo says.
- The step that writes has not yet run in the two real containers, because no setting differed.
- HL-07 sees the module tasks of roles. It does not see scripts, shell commands or `host.yml`.

## Accepted

The owner's decision of 2026-12-27. In the risk register: SF-5 as [R-081](../risk-register.md#r-081), SF-14 under R-027 and R-035, the two without a number under [R-058](../risk-register.md#r-058).

| ID | Sev | Finding | Why accepted |
|---|---|---|---|
| SF-5 | Low | No alert rule reads Seafile's own log lines, so a mass delete is noticed late | One user, who would notice by looking. Way back: the off-site copy in B2 and the nightly VM backup |
| SF-14 | Info | The container may connect out to the LAN and the internet | Accepted before for the apps on VM 120 (R-027, R-035, [zero trust](../zero-trust-gap-assessment.md)) |
| - | - | Alloy's access list on pve: a very short moment between looking at a path and changing it remains | Needs a hijacked `www-data` on pve at the moment of a run; the gain is read access for Alloy only |
| - | - | Some root scripts read files that an app owns (`app-backup`, `syncthing-check`, the Immich dump check, the restore test) | What they read does not go back to the app: they print a result for the owner, or keep the copy where the app cannot read it. At worst one hangs: healthchecks.io reports the missing ping of `app-backup` and `syncthing-check`; the restore test is run by hand |

## Disproved

| ID | Claim | Disproved by |
|---|---|---|
| SF-15 | The container reaches other apps' data or VM 120's SSH directly | Own network and one mount (`compose.yml.j2:44-47,61-63`); no app database is published; SSH only from .13 and .21. Direct access to published ports from a container stays open as [DS-9](security-docker-2026-12-06.md#unverified) |
| SF-16 | The container can change its own backups or read their keys | Neither `/opt/backups` nor the B2 credentials are in the container |
| SF-17 | Sign-up, share links or upload links are open | `seahub_settings.py.j2:21,27-35`; Seahub refuses both |
| SF-20 | The SSO user can log in to the API with a password, without the second factor | The account has an unusable password, which the server always rejects, and cannot set one |

## Evidence

- E-243: commits, CI, the three host runs and the live proof.
- L1 on `3423ea7`: checkov on `roles/seafile` 0 failed; Conftest 57 of 57 and 16 of 16; shellcheck and gitleaks clean. On `6681b01`: the whole pre-push gate, checkov 3.4.15 with 0 failed, all 8 CI jobs green.
- Image scan in CI run 51968154868 (2026-12-26), Critical / High: seafile-mc 13.0.32 0 / 18, mariadb 10.11.20 0 / 0, redis 8.12.2 2 / 65. No SLA warning for these three.
- Sources read: seahub and seafile-server at `v13.0.32-server`, ansible-core 2.21.6.

## Backlog

- **B-139** (done): SF-1, the three places with the same cause, and rule HL-07.
- **B-140** (done 2026-12-28): the other findings, see the addendum.

## Addendum 2026-12-28: second round

B-140, E-245. Live on VM 120 and CT 116 since the runs of 2026-12-27, 23:26 to 23:50.

| ID | Sev | Finding | What changed | Proof |
|---|---|---|---|---|
| SF-2, SF-3 | Low, Info | The written sign-out did not end every Seafile login, and a lost phone had no steps | `seafile-sign-out` and [one page of steps](../runbooks/seafile-lost-device.md) | Scratch MariaDB 10.11.20 with the tables of 13.0.32: logins gone, every other table identical, a failed delete undone, the dump brings all back. Live 2026-12-28 00:03: 9 browser sessions and 1 app key deleted, all eight tables at 0, and the browser asked for a new login |
| SF-4 | Low | A signed-in device could shorten the history and empty the trash | Two settings | Written into the live container, Seafile restarted and opens. Nobody has looked at the menus |
| SF-6 | Low | A dump without data counted as good | The job needs a library and a user in the dump | Empty, cut-off and good dump tested. Live: a run by hand on the real data ended with success and three new files |
| SF-7, SF-8 | Low | No size limit; one 10 GB space in B2 for all apps | A limit of 2000 MB for the daily user; `RootDiskFull` covers VM 120 | Set by the owner in the admin page; promtool test |
| SF-9 | Info | Values saved in the admin page won over the repo | Saving settings in that page is off | As SF-4 |
| SF-12 | Info | Four risk texts left out Seafile | R-011, R-050, R-054 and R-058 name it | [Risk register](../risk-register.md) |
| SF-13 | Info | After a hijack more secrets are lost than the steps named | The steps name all of them | Text only, not tested |
| SF-18, SF-19 | Info | What must stay if Syncthing changes; a two-way client is not a backup | One line in ADR-023 | Text only |

Accepted by the owner on 2026-12-27:

- SF-10 (Info): the API login skips the captcha. A long random password and a one-time code stay in front of it, with at most 60 tries a minute per address, and only the home LAN and the tailnet reach it.
- SF-11 (Info): the restore of Seafile was tried once. B-119 repeats it.
- With the limit: old versions of files do not count towards it, so the disk alert and the failed-backup alert are the safety net. A dump that lost only some of its data still counts as good.

**Look for signs of earlier use**, 2026-12-28, read-only: no link that leaves its folder and no pipe in the app folders below `/opt` on VM 120 and in the backups there, and none in the two log and metrics folders and the two photo folders on pve. A link that was removed again leaves no trace.

Not tested: a real phone or PC with the Seafile app; deleting sync keys on the live system, because there were none.
