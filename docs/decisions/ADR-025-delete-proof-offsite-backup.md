# ADR-025: Delete-proof off-site backup: keep the files-only key, 60 days of prior versions, recover from versions

- Status: accepted, option D (owner, 2026-12-14, round part 68); docs done, lifecycle switch in a later round after Part 65. Switch plan steps 1–3 done 2026-12-14 (E-206); step 4 is the next backup and Sunday check
- Date: 2026-12-14
- Amends: [ADR-012](ADR-012-offsite-backup-b2.md) (lifecycle 30 → 60 days, [amendment 2026-12-14](ADR-012-offsite-backup-b2.md#amendment-2026-12-14-adr-025))
- Related: R-054, B-104, ADR-013, ADR-006, E-147, CIS 11.3, 11.4; NIST CSF PR.DS-11, RC.RP-03

## Context

- The round brief starts from "VM 120's B2 key can delete or overwrite every snapshot". Since B-56 (E-147, [ADR-012 amendment 2026-11-28](ADR-012-offsite-backup-b2.md#amendment-2026-11-28-b-56-files-only-key)) that key has only `listFiles`, `readFiles`, `writeFiles` and `readBuckets`, with no `deleteFiles`. It can hide or overwrite the current files, but it can't delete a file version, and the bucket keeps every hidden or replaced version for 30 days. The "no-delete key" from the advisor's lean is already deployed.
- What is still open:
  1. **Recovery is unwritten.** Root on VM 120 can hide every file or overwrite it with junk, and restic then sees an empty or broken repo. The data survives as prior versions for 30 days, but restic can't read prior versions, and no runbook says how to get them back.
  2. **Detection may be too late.** Root on VM 120 controls every success signal from that host: the healthchecks.io pings, the `homelab-check` stamp and the weekly `offsite-check`. The first check from outside is the monthly USB copy from the ExpertBook (ADR-013). Its `restic copy` fails on a hidden repo. Junk written over older packs may go unseen until a later read-back reaches them (the 10% read on the USB, the quarterly restore test). That copy is monthly, so if one copy runs late, the 30 days can run out before anyone notices.
  3. **Takeover of the B2 account** (or a leaked master key) can still delete everything (R-054 threat 2); only the USB copy covers it.

## Research

restic 0.20.0 as pinned in `offsite_backup_restic_version`; sources read on 2026-12-14.

### (a) Key capabilities restic needs, and what breaks without delete

- restic's S3 backend needs `listFiles`, `readFiles`, `writeFiles` and `readBuckets`; the call-by-call list is in the ADR-012 amendment (E-147).
- restic removes files only by name (`RemoveObject` without a version ID, `internal/backend/s3/s3.go`). On B2 that is a hide: "If no versionId is included in the request, a delete marker will be inserted" ([B2 S3 DeleteObject](https://www.backblaze.com/apidocs/s3-delete-object)). Only a delete *with* a version ID is permanent, and that needs `deleteFiles` (`b2_delete_file_version`, [key capabilities](https://www.backblaze.com/docs/cloud-storage-application-key-capabilities)).
- `writeFiles` grants upload **and** hide: its API list includes `b2_hide_file` (same page). B2 has no capability that uploads but can't hide. So no B2 key can add snapshots without also being able to make files disappear from restic's view; VM 120's key is already the narrowest one that works.
- Lock handling: restic removes its own lock on exit, and any stale lock the same way, by name. A lock is stale when it is older than 30 minutes, or when it comes from the same host and its process is gone (`staleLockTimeout`, `internal/repository/lock_file.go`). With the files-only key this is a hide, so backup, check, forget, prune and unlock all work. E-147 proved it: `forget` removed a snapshot and `prune` ran without `deleteFiles`.
- With a backend that refuses every removal (only rest-server `--append-only`), restic can't remove its own locks or any file, and `forget`/`prune` need a second access without append-only ([rest-server README](https://github.com/restic/rest-server#readme)).
- restic's docs recommend the lifecycle "Keep only the last version" on B2 to save space (restic 0.20.0 `doc/030_preparing_a_new_repo.rst`, Backblaze B2). This repo deliberately keeps prior versions instead; they are the safety net.

### (b) B2 Object Lock

From [Object Lock](https://www.backblaze.com/docs/cloud-storage-object-lock):
- It can be enabled on an existing bucket and can never be disabled. Retention is 1 to 3,000 days.
- **Governance** mode can be bypassed by a key with `bypassGovernance`. **Compliance** mode can't be shortened by anyone: "If you locked your file for longer than you intended, you need to close your Backblaze B2 account".
- There is no fee, but locked bytes are billed like any storage, and lifecycle rules can't delete a locked version.
- Default bucket retention applies only to files uploaded after it is set ("Existing files in the bucket are not affected"). It runs N days from each file's upload.

How restic behaves with it:
- restic works unchanged. It sends Content-MD5 on every upload (`SendContentMd5: true`, `s3.go`), and its deletes are by name, so they become hide markers, which a lock does not block. The clash with lock files and prune that [ADR-006](ADR-006-offsite-backup.md) and ADR-012 *Risks* assumed does not exist on B2.
- The catch is age. restic uploads a data pack once and keeps it for months; camellia's originals have been in packs since 2026-11-27. Default retention protects a pack only for N days after its upload, so most of the repo would not be locked. To lock it, every file's retention would have to be extended regularly, which needs a key with `writeFileRetentions` and a job to run it. The alternative is an N longer than the repo's life: then every pruned pack stays billed for up to N days, and in compliance mode nothing can be freed when the $0 storage cap at 10 GB is hit.
- Against root on VM 120 it adds nothing, because that key already can't delete a version. It only adds protection against a takeover of the account, and only for files uploaded in the last N days.

### (c) Lifecycle rules

From [Lifecycle Rules](https://www.backblaze.com/docs/cloud-storage-lifecycle-rules) and [File Versions](https://www.backblaze.com/docs/cloud-storage-file-versions):
- `daysFromHidingToDeleting`: "Files are automatically hidden when they are replaced with a new version of the file, or they can be explicitly hidden using `b2_hide_file`". They are deleted N days later. This covers both things root on VM 120 can do: hide and overwrite.
- Changing a rule needs a bucket-write capability (`writeBuckets` for `b2_update_bucket`, or `writeBucketLifecycleRules`). The old UI key had both; VM 120's files-only key has neither (E-147).
- Prior versions can be read by file ID with `readFiles` and listed with `listFiles` (`b2_list_file_versions`). rclone reads a whole bucket "as it was at a certain point in time" with `--b2-version-at` ([rclone B2 docs](https://rclone.org/b2/#versions)). Recovery therefore needs only the read-only key ADR-013 already has, and no key that can delete.

### (d) rest-server `--append-only` (completeness)

"Prevents deletion and modification of existing backups" (rest-server README), but it needs a server we run off-site. That is ADR-006's Fedora PC path (B-29), which is not built. Not an option for the B2 copy.

## Options

| | Option | What root on VM 120 can still do | New keys / jobs | Verdict |
|---|---|---|---|---|
| A | Keep as is | Hide or overwrite; recoverable 30 days, no runbook | None | Gaps 1–2 stay open |
| B | Advisor's lean: monthly forget/prune from an admin PC with a full-rights key in Vaultwarden | **Same as A**: VM 120 keeps `writeFiles`, which includes hide | A stored key that **can** hard-delete (Vaultwarden + a PC); a monthly manual job that must avoid VM 120's 04:30 lock and the USB copy | More risk, more work, no gain. prune doesn't even need `deleteFiles` (E-147); a second files-only key would still change nothing for VM 120 |
| C | Object Lock (governance, default retention N days) on the existing bucket | Same as A for old packs; recent uploads locked | Irreversible bucket setting; a retention-extension job and key to cover old packs | Not simpler: partial protection, or ceremony plus locked-in cost |
| D | **A + prior versions kept 60 days + recovery runbook** | Hide or overwrite; recoverable 60 days from any admin PC with the read-only key | None | **Recommended** |
| E | rest-server `--append-only` | Nothing | An off-site server | Not available (ADR-006, B-29) |

## Decision: option D (proposed, accepted by the owner 2026-12-14)

1. **Key and timers stay as they are**: the files-only key, daily `forget` and weekly `prune` + `check` on VM 120. No new key, nothing changes on VM 120.
2. **Lifecycle "keep prior versions" goes from 30 to 60 days** on the bucket (owner, B2 web console). 60 days covers two USB copy cycles, so one late copy still leaves time. The only extra cost is hidden bytes kept 30 days longer: pruned packs, replaced index files, lock and snapshot files. Current data doesn't change. The $0 storage cap at 10 GB stays the hard stop.
3. **Recovery runbook** in [restore-a-backup.md](../runbooks/restore-a-backup.md#b2-repository-hidden-or-overwritten), "B2 repository hidden or overwritten":
   - revoke VM 120's key, then shut down or isolate VM 120;
   - copy the bucket as it was before the attack to a local disk with `rclone copy --b2-version-at <time>`, using ADR-013's read-only key;
   - run `restic check` on that copy, then `restic copy` it into a fresh bucket.
   - The damaged bucket stays untouched as evidence. rclone is a pinned release installed at that point, not before.
4. **Detection stays the monthly USB copy**, the one check that runs outside VM 120; no new monitoring.
5. Once accepted: R-054 update, an ADR-012 amendment (60 days), and in the backup policy the threat row and its 2026-11-28 note move to 60 days and point to the recovery runbook.

## Consequences

- Root on VM 120 can still make the B2 repo look empty or broken. The data stays recoverable for 60 days from an admin PC, but through rclone and a new bucket, not by restic in place: a slower restore in exchange for no new delete-capable key.
- B2 account takeover still deletes everything; the offline USB copy stays the net for it (R-054). Object Lock gets another look if the repo moves to a new bucket (for example at the 10 GB decision), where default retention would cover every pack from the start.
- No healthchecks.io, alert or roadmap change: no new job exists.
- To undo: set the lifecycle back to 30 days in the B2 console and remove the runbook section.

## Switch plan (later round, after Part 65; not handed over yet)

1. **B2 web console** (owner): bucket → Lifecycle Settings. Confirm that today's rule is "keep prior versions for 30 days", then set 60 days with an empty file name prefix. Note the bucket size. Object Lock stays off. There is no new key and no Vaultwarden or vault change.
2. **Account check** (owner): the B2 web console shows 2FA on for the account login, and no master application key is stored in Vaultwarden, the vault, or any file on an admin PC or lab host (E-147's master keys were typed and not stored). The account, not VM 120, is the remaining path to permanent deletion. Result as owner-observed in the evidence entry.
3. **Harmless proof on VM 120** (owner, outside the no-touch windows), with VM 120's own key from `/etc/offsite-backup.env`, `curl --aws-sigv4` only, and one throwaway file under `scratch-proof/`. That prefix is outside restic's `config`, `data/`, `index/`, `keys/`, `locks/` and `snapshots/`. The command prints status codes only: [`scripts/offsite-delete-proof.sh`](../../scripts/offsite-delete-proof.sh), copied to VM 120 by the owner. Expected:
   - PUT → 200 with a version ID;
   - DELETE by name → 204 (hidden);
   - GET of that version ID → 200 (still readable);
   - DELETE with the version ID → 403 AccessDenied.
   - The lifecycle removes the hidden throwaway file after 60 days.
4. The next 04:30 backup and the Sunday check succeed as usual; under option D nothing on VM 120 changed.
5. Evidence entry, R-054 update, B-104 closed.

If the owner picks B instead, the plan adds these steps before step 4:
- a full-rights key made with `scripts/b2-keys.sh` and kept only in Vaultwarden;
- moving `forget`/`prune` out of `offsite-backup.sh.j2`;
- the monthly admin-PC command and its roadmap date.
