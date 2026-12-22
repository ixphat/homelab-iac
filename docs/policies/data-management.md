# Data management process (CIS 3.1)

How data in this homelab is classified, where each class may live, and how it is protected, kept and destroyed. Owner of all data: Phat (single operator, single user). Written 2026-11-21. Review: quarterly with the [risk register](../risk-register.md) and the [backup policy](backup-policy.md); also whenever a new app or data store is added (add its row to the [data inventory](../inventories/data-inventory.md) in the same commit).

Related: [data-inventory.md](../inventories/data-inventory.md) (CIS 3.2, every store with its class), [backup-policy.md](backup-policy.md) (CIS 11), [data-disposal.md](data-disposal.md) (CIS 3.5), [log-management.md](../log-management.md) (CIS 8), [ADR-006](../decisions/ADR-006-offsite-backup.md) (off-site copy).

## Classes

Defined for a one-person homelab: the only people whose data is stored are the owner and family members in photos. There is no customer data. A store takes the class of the most sensitive data in it (a vzdump of VM 120 is Secret because it holds the Vaultwarden DB).

| Class | Meaning | Examples |
|---|---|---|
| **Secret** | Gives access to other data or systems if read | Vaultwarden DB and backups, ansible-vault, OpenTofu state, rendered secrets on hosts (`.env`, `/etc/authelia/secrets`, Caddy's wildcard cert key, Syncthing device keys, `rsa_key.pem`), SSH keys, rbw cache, paper key sheet |
| **Personal** | About the owner or family; harm if exposed or lost, but grants no access | Photos and their Immich DB (faces, places), finances (ezBookkeeping), DNS query history (AdGuard Home), access logs with client IPs and paths, Authelia login history |
| **Internal** | Infrastructure and operational data; low harm, but helps an attacker map the setup | Metrics, uptime history, what the dashboards show, sent alert messages (their definitions are in this repo, so Public) |
| **Public** | Already public or meant to be | This repo outside the vault and state, with its CI logs and artifacts (public since 2026-12-22, E-219), upstream software and images, public DNS records, certificate transparency entries for `*.ixphat.xyz` |

## Handling rules

| Rule | Secret | Personal | Internal | Public |
|---|---|---|---|---|
| May live in | Vaultwarden; ansible-vault and encrypted OpenTofu state in git; the host that uses it, readable only by root or the service user (0600/0440); encrypted admin PCs; paper key sheet | pve data disk, VM 120 and CT disks; encrypted admin PCs (Syncthing copies) | Private git repos, hosts, SaaS alerts (Discord, healthchecks.io) | Anywhere |
| Never in | Chat, shell history, plain files on a PC, logs, CI, Discord/ntfy messages, the repo outside the vault (INC-002, gitleaks in CI) | Git, CI, chat, alert messages, any SaaS (except via end-to-end-encrypted apps) | Public places, this repo and its CI included, until the owner decides to publish it | — |
| At rest | Encrypted: Vaultwarden items end-to-end, ansible-vault AES-256, state AES-GCM, PC disks BitLocker/LUKS2. Exception: secrets rendered onto server disks, which are not encrypted (accepted as [R-043](../risk-register.md#r-043)) | Encrypted on PCs; **not** encrypted on pve (same exception) | No requirement | — |
| In transit | TLS or SSH only; never pasted between machines by hand | TLS (Caddy, Syncthing mutual TLS, Loki pinned TLS). Exception: Caddy → backend legs on the LAN are plain HTTP (B-21, R-027) | TLS where offered | — |
| Who/what may read | The owner; the one service that needs it | The owner (through Authelia/app login with 2FA); the app's own uid on the host | The owner; monitoring and CI | Anyone |
| Backup | Yes (vzdump; Vaultwarden app backups to the PCs); source of truth for host secrets is ansible-vault | Yes ([backup-policy.md](backup-policy.md)) | Git, vzdump | Not needed (re-downloadable); this repo: full git clones on both PCs |
| Off-site and offline (ADR-006, ADR-012, ADR-013) | Only as ciphertext whose key is not stored at the destination (restic to the Fedora PC, B-29; restic to Backblaze B2, ADR-012; restic copy on an unplugged USB drive, ADR-013) | Same | Git on GitHub is the off-site copy | This repo: Git on GitHub |
| Retention | Until rotated; the old value is destroyed once the new one is tested ([backup-policy.md](backup-policy.md#secrets-recovery-test)) | Live data: kept by owner choice (photos, finances, passwords have no end date). Backups: per [backup-policy.md](backup-policy.md). Logs with personal data: capped by age or size, target about 90 days ([log-management.md](../log-management.md)). DNS query history: AdGuard Home query log **1 day**, statistics (counts only) 30 days (owner decision 2026-12-05, ADR-017; Pi-hole's 30 days from 2026-11-21, B-33, until its removal 2026-12-12, E-196) | Per tool setting (see inventory) | This repo: forever |
| Disposal | Rotate first, then [data-disposal.md](data-disposal.md); paper: cross-cut shred | [data-disposal.md](data-disposal.md) | Normal delete | — |

## Rules for changes

- **New data store** (new app, new volume, new log file): add a row to [data-inventory.md](../inventories/data-inventory.md) with its class, path (file:line), encryption, backup and retention, in the same commit. A store with no retention setting is a finding, not a silent default.
- **Retention values are code**: where a tool lets us set retention, the value lives in the repo; a value left at the tool's default is marked "default, not set in repo" in the inventory.
- **Secrets**: generated in Vaultwarden, never typed into a shell (INC-001), never shown in chat (INC-002); host copies only come from ansible-vault.
- **Old secrets in git history**: ansible-vault and the state stay in git history encrypted with the password of that time; a leaked vault password or state passphrase means rotating every secret it protected, not only the current ones.
- **Moving a class off-site or to a new SaaS** needs an ADR (as ADR-006 did).

## Control mapping

| Framework | Control | Here |
|---|---|---|
| CIS Controls v8.1 | 3.1 data management process | classes, handling, owner, retention, disposal, review |
| CIS Controls v8.1 | 3.2 data inventory | [data-inventory.md](../inventories/data-inventory.md) |
| ISO/IEC 27001:2022 | A.5.12 classification, A.5.33 records, A.8.10 deletion | classes, handling, retention, disposal |
| NIST CSF 2.0 | ID.AM-07 (data inventory), PR.DS-01/02 (at rest, in transit) | inventory, at-rest and in-transit rows |
