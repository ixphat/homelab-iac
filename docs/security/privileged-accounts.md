# Privileged accounts

The main accounts that can change a machine, the code or the backups: what each may do, how it is protected, and where its use leaves a trace. Covers CIS 5.4 and 6.5, ISO 27001 A.8.2.

- Every account, with names, credentials and how to revoke it: [account inventory](../inventories/asset-inventory.md#51-accounts). Risks: only in the [risk register](../risk-register.md).
- One person holds all human accounts here.
- A review of 2026-12-27 is the [ITGC audit](../audit/itgc-full-2026-12.md), which compared the accounts with the inventory and the code.
- "Log" is Loki: every machine sends its journal there, kept 30 days ([log management](../log-management.md)).

## In the lab

| Account | What it may do | How it is protected | Where its use leaves a trace | Last review |
|---|---|---|---|---|
| Owner on Proxmox | Everything: the host, every guest, the disks | SSH only with a key that has a passphrase, only through Tailscale; sudo asks for a password; the web page asks for a second factor | Logins, sudo and changes in the log and in Proxmox's own logs; an alert for SSH from outside Tailscale | 2026-12-27 |
| Built-in root of Proxmox | Everything, only in the web page | No SSH login; second factor; recovery codes offline | Proxmox's access and task logs | 2026-12-27 |
| root on the containers | Everything inside that container | SSH only with the owner's keys, only from the places that the machine's firewall names | SSH logins in the log | 2026-12-27 |
| Administrator on the VMs and one container | Everything inside that machine, through sudo | As above | SSH logins and every sudo command in the log; an alert for sudo by an account that is not expected to use it | 2026-12-27 |
| Owner's shell in the web terminal | Starts the playbooks, so indirectly every machine | Password and passkey; no sudo; secrets are unlocked per run and locked again | Login alert; each run keeps its own log | 2026-12-27 |
| OpenTofu | Creates and changes guests in Proxmox, not the host's settings or accounts | One token per admin PC, own roles with only the rights it needs, each token revocable alone | Proxmox's access and task logs, with the token's name | 2026-12-27 |

The monitoring token of Proxmox can only read, so it is not in this table.

## Login services and apps

| Account | What it may do | How it is protected | Where its use leaves a trace | Last review |
|---|---|---|---|---|
| Owner in Authelia | Opens every site behind the login page | Password and passkey; locked after wrong tries; accounts exist only in code | An alert for every login, good or failed | 2026-12-27 |
| Administrator of authentik (trial) | Accounts and settings of the second login service | Two passkeys, no password; settings come from code | An alert for logins and for changes of accounts or settings | New: with the end of the trial |
| Emergency administrators in the apps | Settings and users of that app | Password login is off in code and is switched on for one run, or sits behind the login page | The app's own log | 2026-11-15 |
| Owner in the password manager | The owner's own secrets; the automation's items are in a separate account with only those | Master password and second factor; the admin page is off | The app's log | 2026-11-15 |

## Outside the lab

| Account | What it may do | How it is protected | Where its use leaves a trace | Last review |
|---|---|---|---|---|
| Owner on GitHub | The code of every machine; also the login for Tailscale | Passkey and second factor; no other collaborator | GitHub's security log; every change is a commit | 2026-12-27 |
| GitHub tokens in the web terminal | Write to this repository | One token per user, limited to named repositories, with an end date; a change reaches a machine only when the owner starts a run from a checked `main` | Commits and CI runs | 2026-12-27 |
| Owner in Tailscale | Who reaches the lab at all | GitHub login; new devices wait for approval | Tailscale's own log; a daily check compares the rules with the code | 2026-12-27 |
| Owner at the DNS provider | Where the names point; certificates | Second factor; the lab itself has a token for one zone only | The provider's own log | 2026-11-27 |
| Owner at the backup provider | The backup outside the house | The lab's key cannot delete files | The provider's console; a daily check looks for a fresh backup | 2026-11-28 |

## How it is kept true

- **Every day**: `homelab-check` compares the accounts, keys and rights in Proxmox and on every machine with the code. Unknown access is an Urgent message ([what to do](../runbooks/alert-help.md#unknown-access), [design and limits](../decisions/ADR-014-continuous-compliance-monitoring.md#build-notes-2026-12-27-c2-b-52-round-part-109)).
- **Every quarter**: the owner reviews this page with the [account review](../inventories/asset-inventory.md#53-dormant-accounts-quarterly), which also covers GitHub and the users inside the apps. Next: 2027-02-15.
- **At each change**: a new privileged account gets a row here in the same commit.
