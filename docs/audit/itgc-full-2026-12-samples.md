# ITGC test sheet (2026-12)

Test sheet of the [ITGC workpaper](itgc-full-2026-12.md). One row per tested item. "Exception" means that the test failed for this item; its level is in section 8 of the paper.

## Commits (25 of 602): CM-02 and CM-03

Every author is the owner's account, except C15 (Renovate). No commit is signed. "Not proven" means that no source shows the owner's approval. "Recorded" means that the repo notes an approval; in the evidence log this is the agent's own report of the chat, not independent proof. "Chat only" means that a private session record on CT 121 has an approval by the owner in the 30 minutes before the commit. It is matched by time, not by commit, and a reader of this repo cannot check it.

| ID | Commit | CI on the first run that contains it (CM-02) | Reason given | Approval (CM-03) |
|---|---|---|---|---|
| C01 | 9a47ba6 | Pass, run 46122626033 | E-147 | Not proven |
| C02 | 7f90fe6 | Pass, run 46126290273 | B-58 | Not proven |
| C03 | e65d462 | Pass, run 46128264803 | E-146 | Not proven |
| C04 | d2b1a4c | Pass, run 46279809761 | A-21, R-008 | Not proven |
| C05 | 3145d8c | Pass, run 46429840216 | B-71 | Not proven |
| C06 | 39351d8 | Pass, run 47262440982 | E-165 | Not proven |
| C07 | d6fcd39 | Exception: red, run 47389755167; green 12 minutes later on 1f65d66; no host run in between | E-170 | Not proven |
| C08 | fc19715 | Pass, run 47538209503 | B-88 | Recorded, E-178 |
| C09 | ad564a2 | Pass, run 47625115769 | B-92 | Recorded, E-182 |
| C10 | 561cf19 | Pass, run 48610148594 | B-93 | Not proven |
| C11 | 39af0cf | Pass, run 48951703021 | ADR-017 | Recorded, E-190 |
| C12 | 6af1d19 | Pass, run 48964098602 | B-98 | Recorded, E-192 |
| C13 | 36ac507 | Pass, run 49083304844 | E-200 | Recorded, E-200 |
| C14 | 943c125 | Pass, run 49145239384 | B-104 | Not proven |
| C15 | 988d9c4 | Pass, run 49492064656 | ADR-024 | Recorded: merged by a bot under a written rule, PR 4 |
| C16 | 8965d1c | Exception: no job started, run 51012575597; green on attempt 2; no host run in between | B-116 | Recorded for the whole round, not for this commit, E-218 |
| C17 | c0d1764 | Pass, run 51019801953 | Only in the diff: E-219 | Not proven |
| C18 | 0b45562 | Pass, run 51046448745 | ADR-027 | Not proven |
| C19 | ab40ff0 | Pass, run 51118813397 | ADR-027 | Not proven: records exist for this time, no approval found |
| C20 | 37dca8b | Pass, run 51323215591 | ADR-027, R-064 | Chat only, 2026-12-23 18:36 |
| C21 | 0fa66b1 | Pass, run 51404386525 | E-228 | Chat only, 2026-12-24 01:14 |
| C22 | 9b966a0 | Pass, run 51504581335 | Exception: none | Chat only, 2026-12-24 10:51 |
| C23 | ceb277d | Pass, run 51627011381 | ADR-032 | Chat only, 2026-12-24 23:29 |
| C24 | 42ea7d2 | Pass, run 51814442321 | B-134 | Not proven: records exist for this time, no approval found |
| C25 | 9499cd1 | Pass, run 51964412361 | ADR-024 | Chat only, 2026-12-26 21:52 |

## Real host runs (25 of 98): CM-01 and CM-04

The sample was drawn from the 98 real runs recognised at that time; a 99th was found later and would not have been drawn (section 7 of the paper). The unknown groups are not covered. CM-01 asks whether the newest push before the start was green. CM-04 asks for a check run before the real run. "Group" is a group of lines in the Loki export that starts at that time.

| ID | Start (+07) | Hosts | CM-01 | CM-04 |
|---|---|---|---|---|
| R01 | 2026-11-28 15:16:12 | Five containers | Exception: ran before the push (CM-01-E1) | Exception: the check, group 14:59:59, ran before its code was committed (CM-01-E1) |
| R02 | 2026-11-28 22:29:55 | monitoring | Pass, a29dfcf | Pass, named in E-154 without a time; probably merged into this group |
| R03 | 2026-12-01 00:04:55 | docker | Pass, 22eb27f | Pass, group 00:00:40 |
| R04 | 2026-12-01 00:14:17 | monitoring | Pass, 22eb27f | Pass, group 00:11:50 |
| R05 | 2026-12-04 21:44:41 | monitoring | Pass, 335a81b | Pass, group 21:39:50 |
| R06 | 2026-12-05 01:01:07 | tailscale | Pass, 1f65d66 | Pass, two passes 64 seconds apart in one group, E-171 |
| R07 | 2026-12-05 19:05:56 | pve | Pass, da98a6b | Pass, group 19:03:54 |
| R08 | 2026-12-06 00:12:21 | pve | Pass, 706bf7f | Pass, group 00:08:22 |
| R09 | 2026-12-06 00:13:32 | Eight guests | Pass, 706bf7f | Pass, group 00:09:22 |
| R10 | 2026-12-10 13:38:18 | docker | Pass, 43234a1 | Pass, group 13:35:18 |
| R11 | 2026-12-12 21:26:21 | Six guests | Pass, 3fc8f53 | Pass, group 21:19:41 |
| R12 | 2026-12-13 23:27:10 | gatus | Pass, 9c92ddd | Pass, group 23:24:08 |
| R13 | 2026-12-14 20:27:57 | Seven guests | Pass, 40a0758 | Exception: the check run covered two of the seven guests, E-207 |
| R14 | 2026-12-14 21:19:36 | monitoring | Pass, 3a9d9f7 | Pass, group 21:16:23 |
| R15 | 2026-12-21 14:58:09 | hermes | Exception: CI started no job, 20da443 | Exception: no check run from this commit found, E-212 |
| R16 | 2026-12-21 15:33:54 | hermes | Exception: CI started no job, de8d350 | Exception: no check run from this commit found, E-212 |
| R17 | 2026-12-22 15:14:10 | docker, monitoring | Exception: CI started no job, e238a73 | Pass, group 15:08:56 |
| R18 | 2026-12-22 17:56:52 | pve | Pass, fa3663e | Pass, group 17:52:55 |
| R19 | 2026-12-22 19:48:21 | Five guests | Pass, a2e1675 | Pass, group 19:40:30 |
| R20 | 2026-12-22 19:53:27 | tailscale | Pass, a2e1675 | Pass, group 19:40:30 |
| R21 | 2026-12-23 00:24:55 | pve | Pass, ab40ff0 | Pass, group 00:16:16 |
| R22 | 2026-12-23 11:16:55 | terminal | Pass, 6ea121d | Pass, E-222 (11:11:13) |
| R23 | 2026-12-24 00:54:52 | caddy, hermes | Pass, 9ba4123 | Pass, group 00:51:29 |
| R24 | 2026-12-24 11:39:50 | terminal | Pass, 9162e7c | Pass, E-229 (11:36) |
| R25 | 2026-12-25 00:47:00 | docker, gatus | Pass, 317c213 | Pass, saved log 00:34:45 |

## Changes to the server list (8 of 8): CM-06

| ID | State commit | Change | Time until pushed | CI | Result |
|---|---|---|---|---|---|
| S01 | e810313 | CT 119 created | 47 seconds | Green | Pass |
| S02 | ec00942 | CT 114 protection off | 30 seconds | Green | Exception: applied from code that was not committed yet, E-196 |
| S03 | 65de0f9 | CT 114 destroyed | 31 seconds | Green | Pass |
| S04 | be90ce5 | CT 121 created | 55 seconds | Green | Pass |
| S05 | 57b61ac | VM 122 created | 52 seconds | Green | Pass |
| S06 | 815226d | CT 121 memory and disk | 30 seconds | Green | Exception: the apply failed halfway; the message names memory that only S07 brought |
| S07 | 5543756 | CT 121 memory | 30 seconds | Green | Pass |
| S08 | a06125f | VM 120 and VM 122 memory | 188 seconds | Green | Pass |

"Pass" covers the push, CI and the live result. For these six, nothing was found that shows from which commit the apply started.

## Exceptions and incidents (all)

| ID | Control | Item | Result | Source |
|---|---|---|---|---|
| X01 | CM-05 | CM-01-E1 | Pass: the guard is the first play of every playbook and has a test | `ansible/cm01-guard.yml` |
| X02 | CM-05 | CM-01-E2 | Pass: collections pinned by commit from GitHub; CI green on 9fa8a44 | `ansible/requirements.yml` |
| X03 | CM-05 | CM-01-O1 | Pass: ad-hoc Ansible is denied for the agent | `.claude/settings.json` |
| X04 | CM-05 | CM-01-O2 | Pass: the gate clears the git environment and has a test; PR 2 restored and merged | `scripts/test-git-env.sh` |
| X05 | CM-05 | Six real runs without CI, 2026-12-21 and 22, and one apply from uncommitted code, 2026-12-12 | Exception: no entry in the change paper | E-196, E-212, E-216, E-218, E-219 |
| X06 | AM-02 | AM-02-E1, old key on VM 120 | Pass: root has no key file there | E-135, live list |
| X07 | AM-03 | AM-03-E1, review coverage | Pass: procedure written, review done 2026-11-27 | E-136, E-137 |
| X08 | AM-10 | AM-10-E1, no alert on access changes | Exception: not built | B-52 |
| X09 | OP-06 | INC-005 | Pass: cause proven, four of four actions done | INC-005 |
| X10 | OP-06 | INC-006 | Exception: action 3 is open without a date | INC-006, B-126 |

## Accounts and access (live, 2026-12-27)

| ID | Control | Item | Result |
|---|---|---|---|
| L01 | AM-01 | Proxmox users | Pass: four, all in the inventory |
| L02 | AM-01 | Logins on pve and nine guests | Pass: `root`; `phat` on pve, CT 117, CT 121, VM 120, VM 122; `claude` on CT 121; all in the inventory |
| L03 | AM-01 | Tailscale | Pass: eight machines, all in the inventory and known to the owner |
| L04 | AM-01 | User lists inside the apps | Not tested: services on VM 120 were paused |
| L05 | AM-02 | SSH keys per host | Pass by number: three on each host, two on CT 121, as in the inventory. Not tested: which keys they are |
| L06 | AM-04 | Admin rights on pve | Pass: Administrator only for `phat@pam`; sudo only for `phat`; no root login over SSH |
| L07 | AM-04 | Rights on the guests | Pass: as designed; `phat` has sudo without a password on CT 117, VM 120 and VM 122 |
| L08 | AM-05 | SSH on ten hosts | Pass: no password login anywhere; no guest account has a password |
| L09 | AM-05 | GitHub sign-in | Pass: passkey, authenticator app, GitHub app and recovery codes |
| L10 | AM-06 | Proxmox tokens | Pass: one per admin workplace and one for monitoring; none expires (accepted in ITGC-AM-01) |
| L11 | AM-06 | GitHub tokens | Pass: three, each with an expiry date. GitHub shows two of them as never used |
| L12 | AM-03 | GitHub app grants | Exception: 13 OAuth apps (11 on 2026-11-27) and 7 GitHub Apps (4 on 2026-11-27). At least 10 OAuth apps and 5 GitHub Apps show no use in the last quarter |
| L13 | AM-08 | Firewall of nine guests | Pass for incoming and outgoing rules, including CT 121, Hermes and the trap ports. Not read: the Docker rules on VM 120 and the address lists |
| L14 | AM-08 | Firewall of pve | Pass for the settings: default drop; admin ports only from the tailnet, plus CT 116. Not read: the loaded rules. The live Tailscale policy is compared with the code by a daily check on pve |
| L15 | AM-07 | Secrets | Pass: gitleaks finds nothing in 1,200 commits; all 36 vault versions are encrypted |

## Operations (2026-11-28 to 2026-12-27)

| ID | Control | Item | Result |
|---|---|---|---|
| O01 | OP-01 | Nightly backup of all guests | Pass: 30 of 30 nights OK; CT 121 is excluded with a written reason |
| O02 | OP-01 | App backups | Pass: Vaultwarden and ezBookkeeping 30 of 30 nights; Seafile every night since its start on 2026-12-14. Not read: Immich's nightly database copies |
| O03 | OP-03 | Off-site copy | Pass: 30 of 30 days |
| O04 | OP-03 | USB copy | Pass: 2026-12-23, with a restore test of one file |
| O05a | OP-02 | Restore of app data | Pass: Seafile from the off-site copy in 65 seconds, 2026-12-14 (E-202); Vaultwarden database file from USB, 2026-12-23 (E-225). Exception: the Seafile test is not in the restore log |
| O05b | OP-02 | Restore of one full guest, with its time | Not tested: none is in the log; first due on 2027-02-15, phase B |
| O06 | OP-04 | Daily checks on pve and VM 120 | Pass: 30 of 30 days, no failed unit on any host |
| O07 | OP-04 | No-touch windows | Pass: none of the 227 groups touches a window, and CT 121 has no line inside one |
| O08 | OP-04 | Run logs | Exception: logs before 2026-12-25 were deleted |
| O09 | OP-04 | Age of the oldest log on each host | Exception: CT 115 and CT 116 have about a week; Loki has 30 days |
| O10 | OP-05 | Proxmox's own alert rule | Exception: never worked from 2026-11-14 to its repair on 2026-12-26 |
| O11 | OP-05 | Hosts and sites covered | Pass: all ten hosts send logs; every site has a check. Exception: no alert for a full disk on VM 122 (B-137) |
| O12 | OP-05 | healthchecks.io | Pass for today: every check is up. Days with a missed check were not reported |

## New and removed systems (all)

| ID | System | NS-01 decision first | NS-02 tested | NS-03 looked after |
|---|---|---|---|---|
| N01 | AdGuard Home | Pass: 16 minutes before the first code | Pass, E-175 | Pass |
| N02 | Minecraft | Exception: same commit as the code; the ADR names no risk | Pass, E-184 | Not needed: removed on the same day |
| N03 | Seafile | Pass: same day, before the build | Pass, E-201, E-202 | Pass |
| N04 | CT 121 | Pass: 2 minutes before the first code | Pass, E-210 | Pass |
| N05 | Hermes | Pass: recorded with its risks on 2026-12-19, first code on 2026-12-20. Accepted only on 2026-12-21 | Exception: accepted with one failed test and some not run, E-212; most closed on 2026-12-23, E-227, three moved to B-119 | Exception: no alert for a full disk (B-137) |
| N06 | Pocket ID | Pass: code only, not installed | Not needed yet | Not needed yet |
| N07 | Travel router | Exception: installed on 2026-12-20, risks signed on 2026-12-21, ADR-029 still "proposed" | Exception: checks on another network are open, E-214, E-215, B-111 | Pass: in the inventory; updates by hand; no backup, with a written reason (ADR-029 A1). Exception, low: Tailscale 1.92.5 from the vendor firmware 4.11.5 is old (R-073) |

| ID | Removed system | NS-04 |
|---|---|---|
| N08 | Pi-hole (CT 114) | Pass: no guest, no Proxmox right, no backup file and no role left, E-196 |
| N09 | Minecraft | Pass: no container and no role left, E-185 |
