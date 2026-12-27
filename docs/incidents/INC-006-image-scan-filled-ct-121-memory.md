# INC-006: image scan filled CT 121's memory and slowed the whole lab

Blameless postmortem. Date: 2026-12-23 (round part 84). Severity: SEV3 (availability; the owner asked for a file, although SEV3 needs only an evidence entry). Handler: owner. Evidence: E-224 in the [evidence log](../evidence-log.md); follow-up: B-126.

## Summary

The AI coding agent ran a Grype scan of three container images on CT 121. The unpacked image layers went to `/tmp`, which is kept in memory, and filled the container's 4 GB. CT 121 then kept rereading its files from the SSD that all guests share, and every guest slowed down for about 21 minutes. No data loss and no security impact are known.

## Timeline (2026-12-23, Asia/Bangkok)

| Time | Event | Source |
|---|---|---|
| 19:11:13 | The agent starts one command that scans three images, one after the other | session log |
| 19:13 | First scan done, the scan of the Hermes image starts | file times |
| about 19:15 | The lab gets slow | owner's estimate |
| 19:17:54–19:32 | The web terminal drops and reconnects many times | ttyd log |
| 19:29:27 | Load 26.54, IO pressure 80% (some, avg10) | pve |
| about 19:33:10 | The owner kills the Hermes scan from pve; the agent's command goes on to the third image by itself | 30 s before the next row; file times |
| 19:33:40 | IO pressure still 77%, CT 121 at its 4 GB limit, 3.98 GB of it files in memory (shmem) | pve |
| about 19:35:50 | The owner deletes the two leftover `stereoscope-*` folders; the agent stops the third scan at 19:35:50 | 45 s before the next row; session log |
| 19:36:34 | IO pressure 1.5%, `/tmp` at 92 MB | pve |

## Impact

- Every guest slow or stalled for about 21 minutes (start estimated); the web terminal hardly usable
- No host run was active, and nothing was half-applied
- The Hermes scan was cut off. Its result is not needed: CI scans every image

## Root cause

- `/tmp` on CT 121 is a tmpfs, so its files use the container's memory. Its size limit was 12 GB, because Debian's default is half of the RAM it sees, and that is pve's, not the container's 4 GB
- Files in a tmpfs cannot be dropped to free memory, and CT 121 has no swap. The kernel dropped programs and libraries instead and read them again from the SSD, over and over
- The agent chose to scan on CT 121 although CI does the same scan. No rule said not to

## Detection

By the owner, who noticed the slow lab. No alert covers IO pressure on pve or the memory of a container.

## Containment, eradication, recovery

Killing the scan alone did not help: a killed scan leaves its files behind, and they kept the memory full. Deleting the leftover files did. No restart was needed.

## Corrective actions

| # | Action | Status |
|---|---|---|
| 1 | Limit `/tmp` on CT 121 to 1 GB, ttyd's private `/tmp` included, so that a big download fails by itself (`roles/terminal`, B-126) | Open until the host run proves the size. Done 2026-12-23: 1073741824 bytes read at 20:01:46 (E-224 addendum) |
| 2 | Rule in `CLAUDE.md`: image scans run in CI only | Open, same commit as 1. Done 2026-12-23 (`710345e`) |
| 3 | Decide whether IO pressure on pve needs an alert (B-126) | Open. Decide by 2027-01-10 |

**What stays possible**: a program that itself needs too much memory can still slow CT 121.

## What to do differently

- After a killed job, look for the files it left in `/tmp`
- Do heavy work in CI, not in a container that shares its disk with the lab
