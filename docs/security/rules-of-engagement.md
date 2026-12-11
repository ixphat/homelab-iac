# Rules of engagement: in-lab security testing

Written authorization and limits for active security tests (layer 4 of the audit method, ADR-018) and for host-side scans (layer 1). The owner is the only tester and the only person who runs tools on hosts; the AI agent plans, prints commands and reads results, and never runs a test tool against a host (CLAUDE.md block list, R-028). Follows NIST SP 800-115 (planning, rules of engagement, data handling).

## 1. Scope

In scope, all owned and run by the owner (addresses as in [inventory.md](../inventories/asset-inventory.md)):

| Target | Address |
|---|---|
| Proxmox host pve | 192.168.1.42, its tailnet name |
| CT 113 tailscale, 114 pihole, 115 caddy, 116 monitoring, 117 gatus, 118 authelia, 119 adguard | 192.168.1.13–.19 |
| VM 120 docker and its apps | 192.168.1.20 |
| Public names that resolve to Caddy | `*.ixphat.xyz` (only through Caddy at .15) |
| The owner's tailnet devices | ExpertBook, Fedora PC, iPhone, iPad (as devices; not the networks they are on) |

## 2. Out of scope

- The router (.1) and the ISP's equipment and network.
- Every household device: the DHCP pool .50–.99 and anything not in section 1. No scan of the whole 192.168.1.0/24; target single in-scope addresses only.
- Other networks: the off-site network, any network the ExpertBook travels to, public Wi-Fi, mobile networks, other tailnets.
- Third-party services (healthchecks.io, Backblaze B2, Discord, GitHub, Tailscale, the DNS provider, Let's Encrypt): only read-only API calls on the owner's own accounts; no scanning, load or auth testing.
- Vaultwarden data: vault contents, its database, its backups, the off-site and USB copies.
- `/mnt/data1tb`: no test writes to, formats or mounts it differently (CLAUDE.md hard rule, R-008).

## 3. Techniques

Allowed:

- Port and service discovery against in-scope addresses at default timing (for example `nmap -sT -sV -T3`), from an owner PC over the LAN or the tailnet.
- TLS scans (testssl.sh) of Caddy and the pve GUI.
- Configuration benchmarks run read-only on a host: Lynis, docker-bench-security. Run from a temporary folder and remove the folder afterwards; nothing stays installed.
- Unauthenticated and own-session web checks of the owner's apps: headers, redirects, Authelia access rules, Caddy routes, the tailnet policy tests (B-57).
- Login tests only with a disposable test account made for the test and deleted afterwards, at most 10 attempts per run, never against a real account.

Forbidden:

- Denial of service, load or flood tests, high-rate fuzzing, anything meant to exhaust CPU, RAM, disk or connections (pve RAM, INC-003).
- Deleting, changing or encrypting data; exploits that change state without the rollback in section 6.
- Credential attacks on real accounts: brute force, spraying, stuffing, phishing, token or session theft.
- Reading or copying secrets: vault values, rbw items, keys, tokens. A secret that shows up in output is a stop condition.
- LAN attacks that touch other people's traffic: ARP or DNS spoofing, rogue DHCP, Wi-Fi attacks.
- Persistence: backdoors, new accounts or keys left behind, changed configuration not made by Ansible or OpenTofu.

## 4. Time windows

- Never during the no-touch windows 02:00–03:30 and 04:15–04:50 Asia/Bangkok ([backup policy](../policies/backup-policy.md#no-touch-windows)); start no test after 01:45.
- Avoid the scheduled jobs: Sunday `offsite-check` 10:00–10:05, security updates 06:00–07:00, homelab-check 08:00.
- Not on a component under an open watch window in the [backlog](../cis-ig1-assessment.md) (for example B-84 for DNS until it closes).
- Only while the owner is at a keyboard and can stop the test.

## 5. Stop conditions

Stop at once, note the time, and go to section 6 if any of these happens:

- An alert fires (Discord, Alertmanager) or a Gatus endpoint turns red.
- A service stops answering, or a household member reports a network problem.
- Unexpected data or configuration change, or a test reaches an out-of-scope target.
- A secret, account e-mail or other person's data appears in output.
- A no-touch window is near, or pve RAM or CPU stays high.

## 6. Rollback

- Before a test that can change state: a fresh vzdump of the target guest (owner), and the target's role and OpenTofu config as on main.
- After a stop: restore by rerunning the role (`--check --diff` first, [playbook-run](../../.claude/skills/playbook-run/SKILL.md)) or from the vzdump ([restore runbook](../runbooks/restore-test.md)); then prove the service with Gatus and the alert going quiet.
- Real impact on a service or data is an incident: INC-nnn and the [incident response](../incident-response.md) steps.

## 7. Evidence handling

- Raw tool output stays outside the repo, on the owner PC that ran it, and is deleted once the report is accepted.
- The report in `docs/audit/` quotes only redacted excerpts: no secrets or their digests, no account e-mails, serials or MACs, no addresses beyond those already in the repo, no other people's devices.
- Each report names the tool, version, command, target and time of every run, so the result can be repeated.

## 8. Sign-off

Each layer 4 engagement adds to its report: targets, techniques, date and time window, and the owner's sign-off before the first test.

Approved for the scope above: Phat (owner), entered by the agent on the owner's one-time written instruction in chat. Date 2026-12-06

Re-signed 2026-12-11 by the owner in person for the scope above; it replaces the agent-entered sign-off for future engagements. Signed: Phat (owner), 2026-12-11
