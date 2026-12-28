# Zero trust gap assessment (NIST SP 800-207) and least-privilege review

| | |
|---|---|
| Date | 2026-11-27 |
| Code reviewed | `main` at `c1ea12f` (CI 46024285858 green) |
| Prepared by | Phat (owner); repo reading by the AI coding agent (R-028) |
| Evidence | E-145 |
| Next review | 2027-02-15, with the [risk register](risk-register.md) |

## 1. Scope and method

**Scope**: pve, CTs 113–118, VM 120 and its apps, the tailnet, the two admin PCs as clients, and the service identities that reach them (PVE tokens, B2 keys, SaaS keys, GitHub). Out of scope: the router (R-026, R-034) and household devices, as in [ITGC-AM-01](audit/itgc-access-management-2026-11.md).

**Method**: each of the seven zero trust tenets in NIST SP 800-207, section 2.1, is compared with what the repo builds. Every claim cites a `file:line` at `c1ea12f` or an E-ID. What the repo cannot show (live consoles, SaaS settings) is marked **not verified (needs owner)**, with the read-only check that would settle it (section 5). No host was touched and nothing was scanned.

**Severity** (same scale as ITGC-AM-01): **High** = access by someone else is likely; **Medium** = a material gap, but a second control blocks use; **Low** = design or record gap with little access impact.

**Limits**: self-assessment, single operator, no independence (R-012, R-028). The result is a gap list, not a certification. It changes no CIS, NIST CSF or ISO rating.

**Short answer**: the admin plane is close to zero trust (pve only over the tailnet from two named PCs, MFA on every human login, scoped tokens). The data plane is not: inside the LAN, trust still comes from network location (whole-LAN SSH to the guests, plain HTTP behind Caddy, a whole-LAN tailnet grant, IP-based bypasses).

## 2. Tenet by tenet

### Tenet 1: every data source and computing service is a resource

| Current state | Evidence | Gap | Severity | Proposed control | Maps to |
|---|---|---|---|---|---|
| Every host, guest, app and owner device is listed; software and data have their own inventories | [inventory.md](inventories/asset-inventory.md) 1.1, [software-inventory.md](software-inventory.md), [data-inventory.md](inventories/data-inventory.md); `ansible/inventory.yml:1-78` | None in the repo. Household and IoT devices are known but not managed (out of scope) | — | — | CIS 1.1, 2.1; CSF ID.AM-01, ID.AM-02 |
| Network flows are written down | [threat-model.md](security/threat-model.md) sections 2–3 (TB1–TB8, F1–F8) | Flow list is prose, not checked against the firewall code | Low | None now; re-read at the quarterly review | CSF ID.AM-03 |

### Tenet 2: all communication is secured regardless of network location

| Current state | Evidence | Gap | Severity | Proposed control | Maps to |
|---|---|---|---|---|---|
| Owner device → Caddy: WireGuard + wildcard TLS; tailnet only | threat-model F1; `ansible/roles/caddy/templates/Caddyfile.j2:23`; E-036 | — | — | — | CSF PR.DS-02 |
| Caddy → Authelia: TLS, Caddy trusts only Authelia's own cert | `Caddyfile.j2:13-19,38-45`; `ansible/roles/authelia/templates/configuration.yml.j2:7-9` | — | — | — | |
| Caddy → every other backend (Vaultwarden, Immich ×2, ezBookkeeping, Homepage, Grafana, Gatus, Pi-hole UI): **plain HTTP** on the flat LAN | `Caddyfile.j2:46-51`; `ansible/group_vars/all/main.yml:79-98`; threat-model TB4 | Session cookies and photos cross the shared L2 in clear; ARP spoofing by a LAN device (R-027) | Medium | **B-21** (existing): backend TLS with pinned per-backend certs | R-027, B-21; CIS 3.10 (IG2); CSF PR.DS-02 |
| Logs (Alloy → Loki) TLS with a pinned cert; pve API from pve-exporter verified against pve's CA; OpenTofu → pve verified | `ansible/roles/alloy/templates/config.alloy.j2:59`; `terraform/providers.tf:2-4`; ADR-004 | — | — | — | |
| Prometheus scrapes node_exporter and Authelia metrics over plain HTTP, limited by IP | `ansible/roles/monitoring/templates/prometheus.yml.j2:19-24,41-44`; `ansible/roles/node_exporter/tasks/main.yml:35-36`; `ansible/inventory.yml:48` | Metrics (no secrets) readable on the LAN; source IP is the only check | Low | Accept; revisit with B-21 | |
| DNS from the owner's devices to Pi-hole: WireGuard to CT 113, then plain DNS on the LAN | threat-model F2 | LAN leg in clear | Low | Accept (ADR-001) | |

### Tenet 3: access to each resource is granted per session

| Current state | Evidence | Gap | Severity | Proposed control | Maps to |
|---|---|---|---|---|---|
| Authelia: 5 min idle, 1 h max, no remember-me, `same_site: strict` | `configuration.yml.j2:49-57` | — | — | — | CIS 4.3; CSF PR.AA-05 |
| Apps keep their own sessions after the OIDC login (ezBookkeeping 30 days, Immich until logout) | R-050 | A disabled SSO account does not end them | Low | Accepted (R-050) | R-050 |
| OpenTofu tokens have no expiry; revoked per PC instead | ITGC-AM-01 AM-06 and section 9; `ansible/host.yml:719-742` | Long-lived API credentials | Low | Accepted at ITGC-AM-01 follow-up; reviewed quarterly (inventory 5.3) | B-51 |
| Network access is **not** per resource: any tailnet member (both PCs and the phone) reaches every port of the whole LAN through CT 113 | `docs/tailscale-policy.hujson:19` | The phone can open SSH on every CT and VM 120; a stolen, unlocked phone or a compromised app on it gets a LAN foothold | Medium | **Proposed B-57**: phone grant only to Caddy `:443` and Pi-hole `:53`; PCs keep what Ansible needs; add `tests` lines that deny the phone port 22 | R-007; CIS 4.4, 12.2 (IG2); CSF PR.IR-01 |
| Guest SSH (port 22) is open to the whole LAN on every firewalled CT; VM 120 has no host input filter at all (only DOCKER-USER for published ports) | `ansible/roles/firewall/templates/nftables.conf.j2:13`; `ansible/services.yml:43-54` (no `firewall` role on VM 120); `ansible/roles/docker/templates/docker-user-firewall.service.j2:20` | Any household or IoT device can reach SSH on the guests (key-only, so a second control holds) | Medium | **Proposed B-58**: SSH only from the admin path (CT 113 and the PCs' reserved LAN IPs, needs check N-4), and a default-drop input filter on VM 120 that leaves Docker's chains alone | R-027; CIS 4.4; CSF PR.IR-01 |

### Tenet 4: access is decided by dynamic policy (identity, device, behaviour)

| Current state | Evidence | Gap | Severity | Proposed control | Maps to |
|---|---|---|---|---|---|
| Authelia: `default_policy: deny`; `group:admins` + `two_factor` for every site; OIDC clients use the same rule with PKCE S256 (Seafile without PKCE: Seahub's OAuth cannot send it, ADR-023) | `configuration.yml.j2:35-47,76-104`; `ansible/roles/authelia/defaults/main.yml:13-45` | Policy uses identity and group only, no device state | Low | Accept: one user, few devices; device posture would need a paid MDM or Tailscale posture integration | CSF PR.AA-05 |
| Authelia bypass for the probe path of `auth: true` sites, by source IP (CT 116, CT 117), GET/HEAD, exact path | `configuration.yml.j2:38-44`; `group_vars/all/main.yml:97-100` | Trust by IP. Today it covers one path, `home` `/api/healthcheck` (no data). Spoofing .16/.17 on the flat LAN (R-027) reaches only that path | Low | Accept; keep the exact-path rule. Re-check when a new `auth: true` site gets a `probe:` | R-027 |
| pve firewall lets CT 116 reach 8006 and 9100 from the LAN | `ansible/host.yml:828`; [pve-firewall-plan.md](security/pve-firewall-plan.md) | A compromised CT 116 reaches the pve login page (still needs password + TOTP) and holds a read-only token | Low | Accept; re-test at the 2027-02-15 review (ITGC-AM-01 section 9) | R-052; CIS 4.4 |
| Tailscale device approval, key expiry and posture | E-134 (owner saw key expiry off only on the two servers) | Device approval and posture settings are **not verified (needs owner)**, check N-2 | — | — | CIS 6.4 |
| Tailscale policy kept in the repo, applied by hand; console `tests` block on save | `docs/tailscale-policy.hujson:1-2,37-42`; ITGC-AM-01 AM-08 (live = repo on 2026-11-27) | No CI check and no drift alert: a console edit is seen only at the next manual compare | Medium | Part of **proposed B-57**: compare the live policy with the repo copy at each quarterly review and keep the result under `docs/evidence/`. A GitOps action is possible but adds a write credential to GitHub Actions (today: none, R-051), so it is not proposed | B-52 |

### Tenet 5: the integrity and security posture of every asset is monitored

| Current state | Evidence | Gap | Severity | Proposed control | Maps to |
|---|---|---|---|---|---|
| Daily `homelab-check` on pve: disks, backups, monitoring health, alloy groups, token expiry, firewall drift (B-43) | `ansible/host.yml:298-461`; E-119 | — | — | — | CIS 8.2; CSF DE.CM-09 |
| Disk health of pve: smartd every 30 min with weekly and monthly self-tests, alert `DiskProblem`; a stopped smartd is in `homelab-check` (B-128) | `ansible/host.yml`, `ansible/roles/monitoring/templates/loki-rules.yml.j2` | The system SSD reports no real temperature; a disk can die without a SMART sign | Low | Accept; backups cover it ([backup policy](policies/backup-policy.md)) | CIS 11.2 (backups; no IG1 safeguard covers disk health); CSF DE.CM-09 |
| Software drift and versions as code; image scans in CI; unattended security updates | `ansible/software-drift.yml`; [vulnerability-management.md](policies/vulnerability-management.md); `scripts/scan-images.sh` | — | — | — | CIS 7.x; CSF ID.RA-01 |
| No alert when pve users, tokens, ACLs or any `authorized_keys` file change | ITGC-AM-01 AM-10-E1 | An added credential stays unseen until the quarterly review | Medium | **B-52** (existing): daily access-drift check | B-52; CIS 5.3, 6.2 |
| Admin PCs' posture is checked at points in time, not continuously | E-009, E-126, E-128 | A PC drifting out of baseline is seen at the next manual run | Low | Accept; rerun `scripts/pc-evidence.sh` / `.ps1` at each quarterly review | R-024, R-028 |

### Tenet 6: authentication and authorization are enforced before every access

| Current state | Evidence | Gap | Severity | Proposed control | Maps to |
|---|---|---|---|---|---|
| MFA on every human login: pve GUI TOTP, Authelia passkey/TOTP, Pi-hole TOTP, Vaultwarden TOTP, GitHub (also Tailscale) | ITGC-AM-01 AM-05; E-001, E-004, E-006, E-072 | Break-glass logins without MFA (Grafana `admin`, Vaultwarden `/admin`), off by default | Low | Accepted (R-023) | R-023; CIS 6.5 |
| SSH is key-only with a passphrase; pve root SSH off; Ansible `become` on pve needs a password | `ansible/host.yml:848-859`; ADR-005 | A key alone gives root on the CTs (root login) and on CT 117 / VM 120 (passwordless sudo) | Medium | **B-28** (existing, ADR-007): sudo user and no root login on the CTs; **B-22** (existing): FIDO2 keys | R-038; CIS 5.4, 6.5 |
| Sites without Authelia in front: `status` (Gatus) has **no login at all**; `pihole` has its own password + TOTP; Vaultwarden, Immich, ezBookkeeping, Grafana use their own login or OIDC | `group_vars/all/main.yml:79-100` (only `home` has `auth: true`) | Any LAN or tailnet device can read the status page: every host name, IP and health result | Low | **Proposed B-59**: `auth: true` on `status`, with its `/health` probe path left open to CT 116/117 as for `home` | R-027; CIS 3.3 |
| Published container ports reachable only from Caddy (except Syncthing 22000 from the LAN) | `docker-user-firewall.service.j2:13-20`; `ansible/inventory.yml:74` | — | — | — | CIS 4.4 |

### Tenet 7: collect information about assets, network and communication, and use it

| Current state | Evidence | Gap | Severity | Proposed control | Maps to |
|---|---|---|---|---|---|
| Central logs from all 8 servers to Loki (30 days); auth alerts (AutheliaLoginFailures, PveSshNotFromTailnet, SudoUnexpected, AuthBanned); Caddy access log | ADR-004; E-094, E-096, E-113; `ansible/inventory.yml:50-59` | — | — | — | CIS 8.2; CSF DE.CM-03 |
| Every tailnet client shows as 192.168.1.13 in guest and app logs | R-006 | Per-device attribution lost below CT 113 | Low | Accepted (R-006) | R-006 |
| Firewalls drop silently, except five trap ports on VM 120 and VM 122, which log and alert (`TrapTouched`, [ADR-031](decisions/ADR-031-trap-ports.md)) | `trap_rule` in `ansible/group_vars/all/main.yml`; `ansible/host.yml:798-833` | Blocked probes of other ports, the CTs or pve leave no trace | Low | Accept (R-078); reconsider with B-25 (own router, where flow logs belong) | CIS 13.3; CSF DE.CM-01 |
| No outbound filter anywhere (`policy_out: ACCEPT` on pve; CT nftables has only an input chain) | `ansible/host.yml:811`; `nftables.conf.j2:7-8` | A compromised guest can send data anywhere | Low | Accept for now; reconsider with B-25 | R-027 |
| Logs live on the host they watch | R-035 | — | — | Accepted (R-035) | R-035 |

## 3. Least-privilege review of identities

"Needed" is the smallest grant that still does the job. Gap severity uses the scale in section 1.

| Identity | Kind | Granted | Needed | Gap | Ref |
|---|---|---|---|---|---|
| `phat` (owner) everywhere | Human, single operator | PVE `Administrator` on `/`, sudo on pve, Authelia group `admins`, GitHub admin | Same: one operator | No separation of duties | `ansible/host.yml:652-653`; R-012 (accepted) |
| `root@pam` | Built-in | GUI only, TOTP, SSH off | Break-glass | — | ITGC-AM-01 AM-05 |
| `root` on CTs 113–116, 118 | Admin login | SSH with either PC key | A sudo user | Direct root login | `ansible/inventory.yml:13-17`; B-28 |
| `phat` on CT 117 and VM 120 | Admin login | Passwordless sudo | sudo | Key alone = root | `ansible/inventory.yml:41,61-64`; ITGC-AM-01 AM-04 (observation, revisit 2027-02-15) |
| SSH keys (3, ed25519, one per PC and CT 121) | Credential | Root or sudo on every guest (CT 121's key: not on CT 121); phat on pve | Same | Passphrase in rbw, no hardware factor | `group_vars/all/main.yml:40-42`; R-038; B-22 |
| `tofu@pve!expertbook`, `!fedora`, `!terminal` | API tokens, privsep 0 | Role TofuLXC on `/` (incl. `VM.Allocate`, `Datastore.AllocateTemplate`), TofuVM on `/vms/120`, TofuNode (`Sys.AccessNetwork`, template download) on `/nodes/pve`, PVEMappingUser on the two mappings | Same (no `Sys.Modify` since A-11, E-170) | No expiry | `group_vars/all/main.yml:45-71`; `ansible/host.yml:656-742`; accepted at ITGC-AM-01 section 9 |
| `prometheus@pve!exporter` | API token, privsep 1 | PVEAuditor on `/` | Read-only | — | `ansible/host.yml:744-772`; R-052 |
| `alloy` (log shipper, every host) | Service user | Group `systemd-journal`; ACL on pve's pveproxy log | Same | — | `ansible/inventory.yml:9-11`; drift checked by homelab-check |
| `offsite-backup` (VM 120) | Service user | `CAP_DAC_READ_SEARCH` only, `ProtectSystem=strict`, sandboxed | Same | — | `ansible/roles/offsite_backup/templates/offsite.service.j2:9-29`; E-144 |
| B2 key on VM 120 | Cloud key | One bucket, "Read and Write" incl. bucket-setting rights | Files only (list, read, write, delete) | Root on VM 120 could change bucket settings, then delete prior versions | R-054; ADR-012; **B-56** (existing), Medium |
| B2 key for the USB copy (ExpertBook) | Cloud key | Same bucket, read-only | Same | — | ADR-013 |
| Cloudflare API token (CT 115) | Cloud token | "Scoped" (DNS-01) | Zone `DNS:Edit` on one zone | Exact permissions, zones and IP filter **not verified (needs owner)**, check N-3 | threat-model F8; inventory 5.1 |
| Discord webhook | URL | Post to one channel | Same | — | inventory 5.1 |
| healthchecks.io ping key | Key | Ping checks in one project | Same | — | inventory 5.1 |
| Grafana service account `homepage` | Token | Viewer, expires 2027-11-16 | Lowest Grafana role | — | inventory 5.1; B-13 |
| Immich `homepage` keys | API keys | `server.statistics` | Same | — | inventory 5.1; E-033 |
| Authelia OIDC clients (5) | OAuth clients | Confidential, `admins_2fa`, code flow only; PKCE S256 except Seafile (Seahub's OAuth sends none; confidential client with `client_secret_basic`, ADR-023) | Same | — | `ansible/roles/authelia/defaults/main.yml:13-45` |
| App containers | Process identity | Immich uid 1101/1102, ezBookkeeping 1103, Homepage 1104 + `no-new-privileges`, Syncthing 1102 with camellia `:ro` | Non-root | **Vaultwarden runs as the image default (root in the container)**: no `user:`. **Seafile also runs as root in the container** (`NON_ROOT=true` crash-looped on a fresh install, E-201; ADR-023), daemon-wide `no-new-privileges` (A-31) still applies | `ansible/roles/vaultwarden/templates/compose.yml.j2:3-11`, `ansible/roles/seafile/templates/env.j2:6`; **proposed B-60**, Low |
| virtiofsd | Host daemon | Root, no uid mapping | Read-only, mapped | Not possible with this virtiofsd | R-008 (accepted) |
| Tailscale members (both PCs, phone) | Network | Every port on 192.168.1.0/24 | Phone: Caddy 443 and Pi-hole 53; PCs: also SSH | Too broad for the phone | `docs/tailscale-policy.hujson:19`; **proposed B-57**, Medium |
| Tailscale `tag:pve` | Network | 22/443/8006 only from the two PCs | Same | — | `docs/tailscale-policy.hujson:22` |
| Renovate GitHub App | Third-party app | Write: contents, PRs, issues, workflows, checks | Open PRs only | Write reaches `main` (no branch protection) | R-051, R-039 (accepted) |
| CI `GITHUB_TOKEN` | CI | `contents: read`, no Actions secrets | Same | — | `.github/workflows/security.yml:11-12`; ITGC-AM-01 AM-07 |
| `gh` CLI token (ExpertBook) | Personal token | `repo`, `workflow` | Read runs, push | Broader than daily use | ITGC-AM-01 AM-07; R-028 |
| AI coding agent | Process (owner's user) | Owner's files and network; deny list for ssh, sudo, rbw, apply | Edit, lint, plan | Not isolated; relies on the deny list | `.claude/settings.json:3-43`; R-028 |
| Break-glass logins (Grafana `admin`, Vaultwarden `/admin`, Immich admin, ezBookkeeping password) | Human, emergency | Full app admin, no MFA | Same, off by default | — | R-023; ITGC-AM-01 AM-06 |

## 4. Prioritized remediation

Updated 2026-11-27 (advisor decision): the order below is agreed, and B-57 to B-60 are open in the [CIS backlog](cis-ig1-assessment.md#prioritized-backlog) as proposed. B-57 also turns Tailscale device approval on (N-2).

| # | Item | Severity | Effort | Status |
|---|---|---|---|---|
| 1 | **B-56**: files-only B2 key for VM 120 | Medium | Small (owner in the B2 console) | Existing |
| 2 | **B-57**: narrow the tailnet → LAN grant (phone: `.15:443`, `.14:53` only); add policy `tests` that deny the phone port 22; device approval on; quarterly live-vs-repo policy compare kept under `docs/evidence/` | Medium | Small (repo + console paste) | Done (2026-11-28, E-146) |
| 3 | **B-58**: guest SSH only from `.13` (N-4); default-drop input filter on VM 120 that keeps Docker's chains | Medium | Medium (lockout risk: `pct enter` and the VM 120 console ready first) | Done (2026-11-28, E-148) |
| 4 | **B-52**: daily access-drift alert (pve users, tokens, ACLs, key fingerprints) | Medium | Medium | Done (2026-12-28, E-246) |
| 5 | **B-21**: TLS on the Caddy → backend legs | Medium | Large | Existing (plan) |
| 6 | **B-28**: sudo user and no root SSH on the CTs | Medium | Medium | Existing (phase 1 on CT 117) |
| 7 | **B-59**: Authelia in front of the status page | Low | Small | Open (2026-11-27) |
| 8 | **B-60**: Vaultwarden container as a non-root uid | Low | Small (data folder owner change, restart) | Open (2026-11-27) |
| 9 | **B-22**: FIDO2 SSH keys | Low | Purchase | Existing (plan) |
| 10 | **B-20 / B-25**: segment the LAN (internal bridge, own router with VLANs); deny logging and egress filtering belong there | Medium | Large, purchase | Existing (plan) |

Update 2026-11-28 (B-66, A-41, E-155): item 1 (B-56) is done, 2026-11-28 (E-147): VM 120's B2 key is files-only.

Accepted without a new item: IP bypass for probes (tenet 4), CT 116 → pve exception, no device posture, silent drops, no egress filter, plain metrics scrapes, LAN DNS in clear.

## 5. Open checks (not verified, needs owner)

All read-only. None was run for this document.

| ID | Question | Check |
|---|---|---|
| N-1 | Live Tailscale policy still equals `docs/tailscale-policy.hujson` | Tailscale admin console → Access controls: compare line by line (last done 2026-11-27, ITGC-AM-01 AM-08) |
| N-2 | Device approval and posture in the tailnet | Tailscale admin console → Settings → Device management: "Device approval" on or off; Machines: key expiry per device |
| N-3 | Cloudflare token scope | Cloudflare dashboard → My Profile → API Tokens → the Caddy token → permissions, zone resources, client IP filtering, TTL (names only, never the value) |
| N-4 | Which source IP a PC at home uses to reach a guest (needed for B-58) | On the ExpertBook in PowerShell: `Find-NetRoute -RemoteIPAddress 192.168.1.17 \| Select-Object InterfaceAlias -First 1`; on the Fedora PC at home: `ip route get 192.168.1.17` |
| N-5 | Current capabilities of VM 120's B2 key | First step of B-56 |

## 6. Owner check results (2026-11-27, appended)

Sections 1–3 and 5 are unchanged; section 4 was updated with the advisor decision. Owner-observed in the consoles and on the ExpertBook; screenshots not stored (they show account e-mails).

| ID | Result | Effect |
|---|---|---|
| N-1 | Live Tailscale policy equals the repo copy | No drift; the compare in proposed B-57 stays (quarterly) |
| N-2 | Device approval is **off** | Any device signed in with the owner's GitHub identity joins the tailnet without approval (GitHub needs passkey + TOTP, E-007). Low. Add to proposed B-57: turn device approval on, record it in inventory 5.1 |
| N-3 | Token `caddy-ixphat-dns`: Zone `Read` + DNS `Edit`, zone `ixphat.xyz` only; **no expiry**; **all IP addresses allowed** | Scope matches what DNS-01 needs. No expiry and no IP filter: Low, accept (the home IP sits behind CGNAT and changes, so an IP filter would break renewals); review in the quarterly account review |
| N-4 | The ExpertBook at home reaches guests over the Tailscale interface (source `100.90.26.108`), so the guests see it as CT 113 (.13) | Proposed B-58 can limit guest SSH to `.13` (plus localhost); if CT 113 is down, the fallback is `pct enter` from pve (R-007). The Fedora PC is off-site and always uses the tailnet |
| N-5 | Open: first step of B-56 | — |

Update 2026-11-28 (E-147): N-5 closed. VM 120's old key `homelab-offsite` had 18 capabilities incl. `writeBuckets`, `writeBucketLifecycleRules` and `deleteFiles`; replaced by the files-only key `vm120-offsite-backup-files` (`listFiles`, `readFiles`, `writeFiles`, `readBuckets`) and deleted. The B2 key row in the least-privilege table is done (B-56).

Update 2026-11-28 (E-148): B-58 done. Guest SSH is accepted only from CT 113 (`.13`) on every CT and on VM 120; VM 120 has a default-drop input filter (`inet homelab`) beside Docker's own tables. The tenet 3 row "Guest SSH open to the whole LAN" is closed. N-4 confirmed from the guests' side: in 30 days of Loki logs every guest login came from `.13`.

Update 2026-11-28 (E-146): B-57 done. Closed: tenet 3 row "Network access is not per resource" (grants are per device: PCs every LAN port, phone and iPad only Caddy 443 and Pi-hole 53, no `autogroup:member` grant), tenet 4 row "Tailscale device approval, key expiry and posture" for device approval (now on; no device posture stays accepted, as listed under "Accepted without a new item"), identity row "Tailscale members" (same grants), N-1 (live policy equals the repo copy, `diff -B` empty) and N-2 (device approval on). The rows above keep their 2026-11-27 text as the record of the finding.

Update 2026-12-12 (ADR-017, B-85, E-196): Pi-hole (CT 114) is removed. Wherever the rows above name Pi-hole, read AdGuard Home on CT 119 (.19): the owner's DNS path is the same (Tailscale DNS, WireGuard to CT 113, plain DNS on the LAN leg), the phone and iPad grant is Caddy 443 + `.19:53` (`docs/tailscale-policy.hujson`), and its UI sits behind Authelia (`auth: true`) instead of Pi-hole's own password + TOTP.

Update 2026-12-22 (ADR-027, E-220): guest SSH has a second source. Every guest except VM 122 accepts it from CT 113 (`.13`) and from CT 121 (`.21`), where only user `phat` may open it; pve accepts CT 121 over the tailnet only (`tag:terminal`). Authelia takes passkeys only, TOTP is off for every site.

Update 2026-12-24 (ADR-027 A14): VM 122 accepts SSH from CT 121 too, also only from user `phat`.

- 2026-11-27, advisor decision on N-3: no expiry and no IP filter on the Cloudflare token are accepted (one zone, DNS-01 only, home IP behind CGNAT). The token's scope is now a line in the quarterly account review ([inventory.md](inventories/asset-inventory.md#github-third-party-access-review) 5.3).
