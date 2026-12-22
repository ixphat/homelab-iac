# ADR-006: Off-site copy of the vzdump backups on the Fedora PC

- Status: proposed (design only, not built; implementation is B-29)
- Date: 2026-11-21
- Related: B-09, B-29, R-009, R-028, R-038, CIS 11.4, [backup-policy.md](../policies/backup-policy.md)

## Context

- Every vzdump (nightly 03:00, keep 7/4/3) sits on `backup-hdd` (/mnt/data1tb) inside pve. Fire, theft or a pve compromise that wipes that disk loses every guest backup at once (R-009). The PCs hold camellia and the app backups via Syncthing, but no guest backup.
- The Fedora PC is an admin PC kept off-site (ADR-002), on the tailnet, LUKS2 on / and /home. It is not managed by Ansible.
- pve is reached only over the tailnet (B-10); its outbound policy is ACCEPT. pve has no route or credential to the PCs today.

## Criteria

1. Ransomware resistance: root on pve must not be able to delete or overwrite the off-site copies
2. Encryption at rest, with a key copy outside pve (restore must not need pve)
3. Tailscale only, nothing exposed to the internet
4. Least privilege on both ends
5. Restore effort
6. Cost
7. RAM on pve (about 16.9 of 23 GB allocated, ADR-004)

## Options

| | (a) Proxmox Backup Server on the Fedora PC | (b) restic push to an append-only rest-server on the Fedora PC | (c) encrypted push to a cloud bucket |
|---|---|---|---|
| 1. pve can't delete | Only if the pve user has backup rights without prune/delete; the exact PBS privilege set must be checked against the PBS docs before relying on it. Safest form is PBS pull sync, which needs a second PBS on pve | Yes: `rest-server --append-only` refuses delete and overwrite; only the owner, locally on the PC, can prune | Only with object lock / a key without delete rights; restic's lock and prune files clash with object lock, so in practice rclone crypt + versioned bucket |
| 2. Encrypted, key outside pve | Client-side encryption, key on pve + paper | restic AES-256 repo, password on pve (to push) + Vaultwarden + paper; the PC only ever holds ciphertext | rclone crypt or restic, key on pve + paper |
| 3. Tailscale only | Yes | Yes (rest-server bound to the PC's tailnet IP, one grant `tag:pve` → `fedora:8000`) | No: internet egress to a SaaS, one more account to protect |
| 4. Least privilege | PBS user + datastore ACL; the PC runs a full PBS | pve: one rest-server login, write-only in effect; PC: one unprivileged container, no shell or key on pve | Bucket key scoped to one bucket |
| 5. Restore | Best: pve GUI restores straight from the PBS storage | `restic restore` on pve (read is allowed in append-only), then `pct restore` / `qmrestore` as today | Same as (b), slower download |
| 6. Cost | Free; the PC must run a Debian VM (PBS has no Fedora build) | Free | Small monthly fee per 100 GB, grows with history |
| 7. RAM on pve | Backup client only; a second PBS on pve for pull mode adds about 1–2 GB | restic only while it runs (a few hundred MB) | Same as (b) |
| Bandwidth | Best: chunk dedup sends only changed data | Poor: vzdump's zstd output does not deduplicate, so each run sends every newest dump in full | Same as (b) |

## Decision (recommended)

**(b) restic → rest-server `--append-only` on the Fedora PC.** It meets criteria 1–4 with the least new software: no VM on the PC, no PBS on pve, no SaaS. The PC holds only ciphertext, so the AI agent running there (R-028) can't read guest data from it. Restores reuse the existing `pct restore` / `qmrestore` steps.

What it costs: bandwidth (full newest dumps each run) and the PC must be on at run time. So it runs weekly, not nightly, and copies only the newest dump of each guest. (a) stays the upgrade path if the weekly upload turns out too big for the home uplink; (c) stays the fallback if the Fedora PC stops being off-site.

No new risk entry: the restic password on pve lets an attacker who already has root on pve read old guest versions from the off-site copy, which adds little to what that attacker already holds. Filling the PC's disk is capped by `--max-size`.

## Design

- **PC (receive only)**: `restic/rest-server` container under podman, rootless, as the owner's user; repo folder on the 1 TB HDD (restic encrypts the data, whether or not that disk is LUKS); `--append-only --private-repos --max-size 400000000000` (bytes, 400 GB), htpasswd with one user `pve`; listens on the PC's tailnet IP only, plain HTTP inside WireGuard (no `tailscale cert`: it would publish the PC's name in Certificate Transparency logs). firewalld: port 8000/tcp only in the zone that holds `tailscale0`. Image pinned by digest.
- **Repo**: created once on the PC with `restic init` on the local folder (not through rest-server). Repo password generated in Vaultwarden (main account), on paper section B, and in ansible-vault as `vault_offsite_restic_password`; rest-server password the same way as `vault_offsite_rest_password`.
- **pve (push only)**: Debian's `restic` package; `/etc/offsite-copy.env` (root, 0600) with repo URL, repo password and rest-server login; `/usr/local/sbin/offsite-copy` backs up the newest `vzdump-*-<id>-*.zst` of every guest; `offsite-copy.timer` Sundays 12:00 (well clear of 02:00–03:30), `Persistent=true`. Gated by `offsite_copy_enabled` in group_vars (false until the PC side exists).
- **Monitoring**: healthchecks.io check `offsite-copy` (pinged after success), period 7 days, grace 3 days, so one missed Sunday with the PC off is quiet but two are not. Unit name avoids the `*-backup` / `*-check` patterns on purpose: a run with the PC off fails, and healthchecks.io, not JobFailed, decides when that matters.
- **Retention**: append-only, so nothing ages out by itself. Quarterly, on the PC, the owner runs `restic forget --keep-weekly 8 --keep-monthly 6 --prune` against the local folder after `restic snapshots` shows no unexpected snapshot (an attacker could add snapshots, never remove them).
- **Tailscale policy** (applied by hand, then copied into `docs/tailscale-policy.hujson`):
  - grant `{"src": ["tag:pve"], "dst": ["fedora"], "ip": ["tcp:8000"]}`
  - test `{"src": "tag:pve", "accept": ["fedora:8000"], "deny": ["fedora:22", "expertbook:8000"]}`
  - Note: the existing grant `192.168.1.0/24 → fedora *` also lets LAN hosts reach port 8000; the rest-server login is what stops them.

## Owner answers (2026-11-21)

1. The Fedora PC is usually on Sundays at 12:00: timer kept.
2. Newest dumps are 0.2–6.7 GB per guest (7 guests, so at most about 47 GB per run, likely much less; exact total read at the first run). The Fedora PC has a 1 TB SSD and a 1 TB HDD: the repo goes on the HDD, capped with `--max-size 400000000000` (bytes, 400 GB). With no dedup, 8 weekly + 6 monthly snapshots need up to 14 runs' worth; the first runs show the real size, then the cap and keep counts are checked.

## Rollout (B-29)

1. Owner, Fedora PC: rest-server container + firewalld zone, `restic init`, htpasswd user `pve`; secrets generated in Vaultwarden and on paper first (INC-001)
2. Owner, Tailscale admin console: the grant and test above
3. Agent: vault keys added by the owner (`ansible-vault edit`), `offsite_copy_enabled: true`, `host.yml --check --diff --skip-tags upgrade`; owner runs it
4. Owner: first run by hand (`systemctl start offsite-copy.service`), `restic snapshots` on the PC, a delete attempt from pve refused (evidence for criterion 1)
5. First restore from the off-site copy at the next on-site session ([restore-test.md](../runbooks/restore-test.md)); then CIS 11.4 can be rerated

## Updates

- 2026-11-21 (advisor decisions, B-29 prep): rest-server is the pinned upstream binary v0.14.0 (Fedora has no package; checksum from the release's SHA256SUMS, signature good against restic key CF8F18F2844575973F79D4E191A6868BD3F7A907) under a hardened systemd unit as system user `rest-server`, replacing the rootless podman container: the owner's user, and so the AI agent (R-028), can't write the repo without sudo. It listens on 100.106.181.19:8000 only; if that IP is not up the bind fails and systemd retries, never all interfaces; `IPAddressAllow` tailnet + localhost; `systemd-analyze security` 1.0. `--append-only --private-repos --max-size 400000000000`, htpasswd bcrypt (`-B -C 12`) in /etc/rest-server, repo at `<HDD mount>/rest-server/pve` (mount point read with findmnt and set by the owner; install.sh refuses an empty one). Plain HTTP inside WireGuard, no TLS (a `tailscale cert` would publish the name in CT logs). firewalld left as is (Fedora Workstation's zone already admits 1025–65535; unverified until the B-29 curl check). Files: admin-pc/fedora/rest-server/. Correction to the Tailscale note above: the tailnet-only bind closes the off-site LAN, not the home LAN: `192.168.1.0/24 → fedora *` arrives through CT 113's userspace subnet router with CT 113's tailnet IP as source, so it still reaches 8000 and the login is what stops it (narrowing that grant to the Syncthing ports is open for a decision). Weekly runs still send each newest dump in full (zstd vzdumps don't deduplicate); only an unchanged dump is skipped.
- 2026-11-21 (advisor review, facts and retention): (1) Fact: the home LAN reaches the Fedora PC's :8000 through CT 113 with CT 113's tailnet IP as source, under the grant `192.168.1.0/24 → expertbook, fedora *`; B-30 narrows that grant to Syncthing (tcp/udp 22000). (2) Fact: zstd vzdumps do not deduplicate, so every weekly run stores each guest's newest dump in full (about 47 GB at most). 8 weekly + 6 monthly would need about 14 × 47 ≈ 660 GB, over the 400 GB cap, and uploads would start failing around week 9. Retention is now **4 weekly + 3 monthly** (`restic forget --keep-weekly 4 --keep-monthly 3 --prune`), at most 7 snapshots ≈ 330 GB; the cap stays 400 GB. Runs pile up between prunes, so the measured per-run size S sets how often the owner prunes: (7 + runs since the last prune) × S must stay ≤ 400 GB. That means quarterly if S ≤ 20 GB, monthly if S ≤ 33 GB, after every run if S ≤ 50 GB (7 kept + the new one); above 50 GB the keep counts must shrink. The first copy gives S (runbook B29.10). If the cap is hit anyway, rest-server refuses the upload, the run fails and healthchecks.io alerts; stored snapshots are untouched. Possible later optimisation, unverified: vzdump with `zstd --rsyncable` could let restic deduplicate between weeks; not tried now.
- 2026-11-24 (B-44, E-125): "firewalld left as is" above no longer holds: `tailscale0` now sits in its own zone `tailnet` (default reject, survives a reboot), so 8000/tcp must be opened there, in that zone only (runbook B29.6). Code re-checked the same day, unchanged: host.yml "Off-site copy" block (off: `offsite_copy_enabled: false`), `admin-pc/fedora/rest-server/`.
- 2026-11-27 (ADR-012, ADR-013): the small data that can't be rebuilt (app backups, camellia originals and Immich DB dumps) is now off-site in Backblaze B2 ([ADR-012](ADR-012-offsite-backup-b2.md), restore proven E-142) and gets an offline copy on a USB drive ([ADR-013](ADR-013-usb-offline-copy.md)). This ADR now concerns only the vzdumps (B-29), whose loss is mostly rebuildable state ([R-009](../risk-register.md#r-009)).
