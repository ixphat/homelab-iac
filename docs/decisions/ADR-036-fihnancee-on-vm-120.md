# ADR-036: fihnancee, the owner's finance app, on VM 120

- Status: accepted (owner, 2027-01-02, before the code); live on VM 120 since 2027-01-02 (E-251)
- Date: 2027-01-02
- Related: ADR-003, ADR-009, ADR-012, [ADR-035](ADR-035-polka-install-backup-watch.md), R-011, R-027, R-043, R-075, R-084, B-62, B-146; CIS 3.3, 4.1, 11.1–11.5; CSF PR.DS-11, PR.AA-05; ISO 27001 A.5.15, A.8.13

## Context

fihnancee is a small web app the owner wrote for one person's money. Its source stays private. It comes as one image plus deploy files: a compose file with the app and PostgreSQL, and scripts for update, backup and restore. It uses about 130 MB of memory.

## Decision

| # | Decision | Reason |
|---|---|---|
| 1 | VM 120, a role of its own, `fihnancee.ixphat.xyz` through Caddy, no Authelia in front. The app has its own login: a passkey, or a password plus an authenticator code | The owner's iPhone on the home Wi-Fi cannot reach Authelia (A-28). Vaultwarden is reachable the same way |
| 2 | It is the last of `docker_apps`. Its first task finishes the restarts that the roles before it asked for, then it checks everything it needs, and only then it changes a file | A problem with fihnancee must not leave another app half done |
| 3 | The owner builds the image and sends it over SSH. The repo names its commit and its ID, as Docker on VM 120 shows it. The five deploy files that run on the server come from the same commit and are not changed here | No registry holds the image, so it has no digest: an exception to HL-01 until 2027-02-15 (B-146), as for Polka |
| 4 | Before every run: all four secrets have the right form and differ, the admin password opens the existing database, and the login secret is the one in use. If `.env` is gone, nothing is left to compare the login secret with, and the vault counts | PostgreSQL takes the admin password only on its first start. A new login secret would end the authenticator app and the backup codes |
| 5 | The app's `update.sh` is the only thing that installs, updates or applies settings. `update.yml` only looks whether the app answers, and warns. A check run shows the files and does not run `update.sh` | It makes a backup before an update and takes a failed one back. `update.yml` would offer to roll back the whole VM for one app |
| 6 | A backup every night at 02:37, 14 days, in `/opt/backups/fihnancee`. A wrapper runs the app's `backup.sh`, then lets group 1102 read the dumps. It sets the rights after a failed backup too and ends with the backup's error | The app makes its files readable for root only; Syncthing needs the group. `JobFailed` needs the error |
| 7 | The app reads the visitor's address from `X-Forwarded-For` | It slows down password tries per address. Caddy trusts no proxy, so it replaces what a visitor sends; `scripts/test-caddy-guard.sh` proves that with the pinned Caddy |

## Consequences

- **Tailnet devices share one address** (CT 113's), so they share the limit on password tries. Accepted by the owner.
- **The first visitor gets the only account.** The site is open to the home network and the tailnet only, so the owner signs up right after the first run. If someone was first, the empty database is wiped.
- **Dumps are plain at home**: on VM 120, in the VM's image and on both PCs, like ezBookkeeping's. In B2 they are encrypted.
- **A stop in fihnancee also skips the last play**, log shipping (Alloy), on every host of that run (E-251). The next good run catches up.
- **A new PostgreSQL image starts only after the backup**, since e7d6673, as long as the old database container still exists. `update.sh` refuses another main version, such as 18 to 19.
- **A failed update leaves the app stopped**, with the data as before ([runbook](../runbooks/fihnancee.md)).
- **Nobody scans the app's own image** in the time of the exception. Its PostgreSQL image is in the weekly scan.
- **Renovate does not see the PostgreSQL version**: it comes with the app's deploy files.

## Alternatives

- **A play of its own after Alloy**, outside `docker_apps`: a stop would skip nothing at all. But then it is the only app on VM 120 that is not in the list, for one play that the next run repeats.
- **A VM of its own**, like Polka: about 1 GB more memory and one more machine to update, for an app that only the owner reaches.
- **Authelia in front**: one more lock, but not usable from the iPhone at home.
- **Compose tasks of our own instead of `update.sh`**: the usual pattern here, but it would repeat the backup and the way back that the app already has.
- **A default access list (ACL) on the backup folder**: no wrapper, but Linux then ignores the `umask` that keeps the dumps private, and the folder would differ from the other apps'.

## Proof

- `roles/fihnancee/tests/render.yml`: one port, no admin password in the app, every secret only as a reference, each wrong value stops with its own message, a waiting restart of another app runs first, the rights after a good and a failed backup and update.
- Not tested before the first run: `update.sh`, `backup.sh` and `restore.sh` on real Docker, and the password check on a real PostgreSQL. The app's own tests used Podman.
- On VM 120 (E-251): first install, backup and restore work on real Docker; a backup from B2 came back in a separate install, login included. Not tried there yet: an update to a new version, the way back, and the password check on an existing database.
