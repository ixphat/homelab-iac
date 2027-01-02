# Threat model

- Date: 2026-11-21 (first version). Review with the risk register each quarter, and when a trust boundary changes (B-20, B-25, B-28, B-29).
- Method: system context → trust boundaries → data flows → STRIDE per boundary (existing control, residual gap) → attack surface → top gaps.
- Sources: repo config only (inventory, roles, group_vars, docs/tailscale-policy.hujson, router-baseline.md, pve-firewall-plan.md). Anything not proven by config or evidence is marked **unverified**. Risks live in [risk-register.md](../risk-register.md); this page only links to them.

## 1. System context

| Part | What it is | Holds |
|---|---|---|
| pve (192.168.1.42) | Proxmox host, one node; Tailscale `tag:pve`; host firewall default drop | All guests, `/mnt/data1tb` (photos, vzdumps), PVE API |
| CT 113 tailscale | Subnet router (userspace), advertises 192.168.1.0/24 | Tailnet → LAN path for the owner's devices |
| CT 114 pihole | DNS for the owner's devices only (ADR-001) | Query logs |
| CT 115 caddy | Reverse proxy, wildcard cert `*.ixphat.xyz` (DNS-01, Cloudflare token) | TLS keys, Cloudflare token, every request in clear |
| CT 116 monitoring | Prometheus, Alertmanager, Grafana, blackbox, pve-exporter, Loki | Metrics, logs, Discord webhook, PVE auditor token |
| CT 117 gatus | Status page, self-built binary (R-031); only Alloy log shipper so far | Probe results |
| CT 118 authelia | SSO + 2FA portal, OIDC provider | Password hash, TOTP secrets, OIDC signing key |
| VM 120 docker | Vaultwarden, Immich ×2, Syncthing, ezBookkeeping, Homepage, Seafile, fihnancee | Password vault, photos (virtiofs), finances, app backups |
| Admin PCs | ExpertBook (Windows + WSL), Fedora PC (off-site, LUKS2); each runs the AI agent as the owner (R-028) | SSH keys, rbw (`ops`), repo, Syncthing copies of backups |
| Tailscale | Control plane (SaaS), tailnet of the owner's devices + pve | Device keys, ACL policy |
| Router (ISP CPE) | CGNAT, no port forwards, UPnP off, TR-069 by the ISP (R-034) | DHCP, household Wi-Fi |
| Travel router | GL-MT3000 for use on other networks; tailnet `tag:travel-router`, DNS to .19 only; no device reaches it (ADR-029, R-072, R-073) | The owner's Wi-Fi there, its config backup (kept in Vaultwarden) |
| GitHub + CI | Public repo (E-219); CI = gitleaks, tofu validate, tflint, checkov, ansible-lint, render tests; no secrets | Config, encrypted tofu state, evidence |
| SaaS outbound | Cloudflare (DNS-01), Discord (alerts), healthchecks.io (dead man's switch), apt/GitHub/Docker registries | Webhook URLs, ping key |
| Off-site copy (B-29, being built) | restic from pve → append-only rest-server on the Fedora PC (ADR-006) | Encrypted vzdumps |

## 2. Trust boundaries

| ID | Boundary | Crossed by |
|---|---|---|
| TB1 | Internet ↔ home LAN | Nothing inbound (CGNAT, no forwards, no Funnel); outbound SaaS, updates, Tailscale DERP |
| TB2 | Tailnet ↔ home LAN | Per-device grants via CT 113 (E-146): PCs all LAN ports, phone and iPad only Caddy 443 + Pi-hole 53; PCs → pve (22/443/8006); new devices need approval |
| TB3 | Household / IoT LAN ↔ servers | Flat 192.168.1.0/24 (R-027) |
| TB4 | Caddy ↔ backends | HTTPS terminated at Caddy; plain HTTP to most backends (B-21); forward_auth to Authelia over pinned TLS |
| TB5 | Guest ↔ pve | Unprivileged LXC, VM 120 with virtiofs (R-008) |
| TB6 | Admin PC (owner + AI agent) ↔ infrastructure | SSH keys, rbw, Ansible vault, PVE tokens |
| TB7 | Supply chain ↔ hosts | apt, Docker images, Caddy plugin build, Gatus build, CI actions |
| TB8 | pve ↔ off-site copy | restic over the tailnet, tcp:8000 (B-29) |

## 3. Data flows

| # | Flow | Path | Protection |
|---|---|---|---|
| F1 | Owner uses an app | device → Tailscale → CT 113 → Caddy :443 → backend | WireGuard, wildcard TLS, app login or Authelia (2FA) |
| F2 | Owner DNS | device → Tailscale DNS → Pi-hole :53 | WireGuard (via CT 113); none on the LAN leg |
| F3 | Admin | PC → tailnet → pve :22/:443/:8006; PC → CT 113 → CT/VM :22 | SSH keys (passphrase in rbw), pve sudo password, PVE TOTP |
| F4 | Backups | vzdump 03:00 → `/mnt/data1tb`; app/Immich dumps → Syncthing (VM 120 → PCs, :22000); weekly restic → Fedora PC (B-29) | Local disk; Syncthing TLS; restic AES-256 |
| F5 | Monitoring | CT 116 → probes (HTTPS, DNS, ping), node_exporter :9100, pve API :8006; Loki push :3100 (TLS) | IP allow-lists, pinned Loki cert, verified pve CA |
| F6 | Alerts | Alertmanager / pve / timers → Discord, healthchecks.io | HTTPS; webhook URL and ping key in vault |
| F7 | Change | owner → repo → GitHub CI; owner runs Ansible/tofu from a PC | CI scanners, `--check --diff`, encrypted state |
| F8 | Cert | Caddy → Cloudflare API (DNS-01) | Scoped token in vault |

## 4. STRIDE per boundary

S spoofing, T tampering, R repudiation, I information disclosure, D denial of service, E elevation of privilege.

| TB | STRIDE | Threat | Existing control | Residual gap |
|---|---|---|---|---|
| TB1 | S/E | Inbound attack on a home service | CGNAT, no port forwards/DMZ/UPnP (router-baseline.md), no Tailscale Funnel | IPv6 inbound filtering on the CPE untested (R-032); ISP controls the CPE over TR-069 (R-034) |
| TB1 | I | Service names leak via CT logs | Wildcard cert only (E-036); leaked names never reused | Public wildcard record points to a private IP: reveals the LAN range only |
| TB1 | D | ISP/SaaS outage | DHCP DNS 1.1.1.1 for the household; healthchecks.io for silence | Alerting depends on Discord + one SaaS (R-019) |
| TB2 | S | Rogue device joins the tailnet (stolen account, control plane) | Tailscale sign-in via GitHub (R-037); per-device grants (no `autogroup:member` grant), device approval on (E-146); pve only from the two PCs | No Tailnet Lock (B-11); an approved new device gets no access until it is added to the policy; a stolen PC keeps full LAN access (R-017) |
| TB2 | R | Tailnet clients all appear as .13 | Tailscale logs in the admin console | R-006: per-device attribution lost in app logs |
| TB2 | E | LAN host reaches an admin PC | No LAN → PCs grant since B-30 (2026-11-23) | Removed: E-102 showed no LAN host has a route to 100.64.0.0/10 (the router's WAN is in that range), so the grant carried nothing; Syncthing works because the PC dials VM 120 (removed, still 100% synced: E-103). The earlier "fact" that the LAN reached every PC port was not reproduced (E-102). If a LAN route via CT 113 is ever added, a grant would be needed again |
| TB3 | S/T | IoT device spoofs ARP/DNS, intercepts LAN traffic | Owner's devices use Pi-hole over WireGuard; HTTPS to Caddy | Flat LAN (R-027); plain HTTP on Caddy → backend legs (B-21); router admin default password (R-026) |
| TB3 | E | LAN device attacks guest SSH | Key-only SSH on all guests (CIS 4.3/4.6); pve 22/8006 tailnet only (B-10); CT nftables default drop | Root login by key on CTs (B-28, ADR-007). Since 2026-11-28 guest SSH only from CT 113 and VM 120 default-drop input (B-58, E-148) |
| TB3 | D | LAN flood / rogue DHCP | DHCP pool outside the static range; static guest IPs | Household and servers share one broadcast domain (B-20, B-25) |
| TB4 | S | Bypass Authelia by calling a backend directly | CT nftables and DOCKER-USER allow backend ports only from Caddy (.15) | Same-LAN spoofing of .15 not prevented (B-20) |
| TB4 | T/I | Read or alter traffic between Caddy and a backend | TLS only to Authelia (pinned `backend_cert`) | Every other leg plain HTTP (B-21); Caddy sees all plaintext and its plugin build is unsigned (R-004) |
| TB4 | R | Who logged in to what | Authelia logs, regulation, AutheliaLoginFailures/AuthBanned alerts | Loki not yet fed by Authelia/Caddy (B-23) |
| TB5 | E | Guest escape to pve | Unprivileged LXC, only `nesting`; Docker only in the VM | virtiofsd runs as root, no uid mapping (R-008); four apps share VM 120 (R-011) |
| TB5 | T | Guest writes into pve-backup | virtiofs maps only the two Immich folders, never `/mnt/data1tb` itself (R-008) | — |
| TB6 | S/E | Compromised admin PC or AI agent acts as the owner | rbw locked except while the agent is idle, per-command ssh-agent, settings deny ssh/tofu apply/rbw (R-028, ADR-005); LUKS2 on both PCs | Agent runs as the owner's user; ExpertBook daily account is local admin (R-024); one master guards key passphrase + sudo (R-038) |
| TB6 | R | Change without a record | Git history, evidence log, CI on push | Any push reaches `main` without review, CI only after push (R-039); force push and deletion blocked since 2026-12-22 (E-219) |
| TB6 | I | Secret pasted or echoed | INC-001/INC-002 rules, gitleaks in CI, `no_log` | Human discipline; paper copies (R-030) |
| TB7 | T | Malicious build or package | Pins + checksums (Grafana, Loki, Authelia, Immich digests, rest-server), Gatus reproducible build (R-031), actions pinned by SHA | Caddy plugin build unsigned (R-004); Pi-hole installer unpinned, as root (R-005); scanners pinned by version (R-021) |
| TB8 | T/D | pve root deletes or encrypts the off-site copy | rest-server `--append-only --private-repos --max-size` (ADR-006); a full cap only refuses new uploads | Not built yet (R-009, B-29); restore from it untested. Fact: zstd vzdumps don't deduplicate, so each run stores up to ~47 GB; keep 4 weekly + 3 monthly under the 400 GB cap, and the owner prunes on time (ADR-006 update) |
| TB8 | I | Off-site PC reads guest data | restic encryption; repo owned by a system user, not the owner (ADR-006 update) | Repo password on pve and paper; anyone with root on pve reads old snapshots (accepted in ADR-006) |

## 5. Attack surface inventory

From repo config. "LAN" = 192.168.1.0/24 (`firewall_lan`), which includes household and IoT devices; tailnet members reach all of it through CT 113.

| Host | Port | Service | Reachable from | Source in repo |
|---|---|---|---|---|
| pve | 22/tcp | OpenSSH (phat, key only; root off) | tailnet (`tailscale0`), PCs only per ACL | pve-firewall-plan.md, host.yml, tailscale-policy.hujson |
| pve | 443/tcp | `tailscale serve` → GUI | tailnet, PCs only | same |
| pve | 8006/tcp | PVE GUI/API | tailnet (PCs); CT 116 (pve-exporter) | same |
| pve | 9100/tcp | node_exporter | CT 116 only (systemd IPAddressAllow + pve firewall) | roles/node_exporter |
| pve | other (e.g. 111, 3128) | Proxmox defaults | dropped by the host firewall (default DROP); **unverified** which of them listen | pve-firewall-plan.md |
| CT 113 | 22/tcp | OpenSSH (root, key) | tailnet only: arrives on lo (userspace); LAN dropped (B-58) | roles/firewall, inventory |
| CT 113 | 41641/udp | WireGuard | anywhere that can reach it (LAN; the internet only via NAT traversal) | inventory |
| CT 114 | 22/tcp, 53/tcp+udp | SSH (CT 113 only, B-58), DNS (LAN) | as stated | inventory |
| CT 114 | 80/tcp | Pi-hole web | Caddy only | inventory |
| CT 115 | 22, 80, 443/tcp | SSH (CT 113 only, B-58), Caddy (LAN) | as stated | inventory, caddy_proxies |
| CT 116 | 22/tcp | SSH | CT 113 only (B-58) | roles/firewall |
| CT 116 | 3000/tcp | Grafana | Caddy only | inventory |
| CT 116 | 3100/tcp | Loki push (TLS) | pve + guests (`loki_senders`; .13 carries tailnet clients, R-035) | inventory |
| CT 116 | 9090/tcp | Prometheus, no login | VM 125 only (ADR-015); the firewall is the only lock | inventory, roles/monitoring |
| CT 116 | 9093, 9115, 9221 | Alertmanager, blackbox, pve-exporter | localhost only | roles/monitoring |
| CT 117 | 22/tcp, 8080/tcp | SSH (CT 113 only, B-58), Gatus (Caddy only) | as stated | inventory |
| CT 118 | 22/tcp | SSH | CT 113 only (B-58) | roles/firewall |
| CT 118 | 9091/tcp | Authelia (TLS) | Caddy only | inventory |
| CT 118 | 9959/tcp | Authelia metrics | CT 116 only | inventory |
| VM 120 | 22/tcp | OpenSSH (phat, key) | CT 113 only (default-drop input, B-58); IPv6 off (B-16) | roles/firewall, B-16 |
| VM 120 | 9100/tcp | node_exporter | CT 116 only (nftables + systemd IPAddressAllow) | roles/node_exporter, inventory |
| VM 120 | 2283, 2284, 8081, 8082, 8083, 8084, 8085 | Immich ×2, Vaultwarden, ezBookkeeping, Homepage, Seafile, fihnancee | Caddy only (DOCKER-USER) | roles/docker, caddy_proxies |
| VM 120 | 22000/tcp+udp | Syncthing sync | LAN (`docker_lan_ports`) | inventory |
| VM 120 | 8384/tcp | Syncthing GUI | localhost (SSH tunnel) | CLAUDE.md, roles/syncthing |
| Fedora PC | 8000/tcp | rest-server (after B-29) | tailnet sources only, bound to its tailnet IP; ACL: pve; no LAN grant since B-30 (E-102) | admin-pc/fedora/rest-server |
| Admin PCs | Syncthing, SSH between PCs | tailnet members + LAN via CT 113 | tailscale-policy.hujson; host firewalls **unverified** (B-02 for the Fedora PC) |
| Router | admin UI, TR-069 | LAN; ISP | router-baseline.md |
| Internet | none inbound | — | CGNAT, no forwards (router-baseline.md); IPv6 inbound **unverified** (R-032) |

Guest IPv6: CT rulesets are `table inet` (IPv4 and IPv6 drop alike); VM 120 has no IPv6 address (B-16).

Fedora PC anti-malware: SELinux boolean `antivirus_can_scan_system` is on, so the scanner's domain (`antivirus_t`) may read all files; any AV needs that, accepted 2026-11-25 (E-131).

## 6. Top 5 gaps

Ranked by what an attacker gains and how likely the path is in this lab.

1. **Caddy plugin binary is unsigned and has no checksum**: it sees every request in plaintext, Vaultwarden included. → R-004 (residual 10, highest in the register; fix planned there).
2. **An admin PC is the root of trust**: the AI agent runs as the owner (R-028), the ExpertBook daily account is a local admin (R-024), one rbw master guards key passphrase and pve sudo (R-038). → R-024, R-028, R-038; hardware keys B-22.
3. **Flat LAN**: any household or IoT device reaches every guest's SSH, Caddy, DNS and Syncthing, and can try to intercept the plain-HTTP Caddy → backend legs. → R-027, B-20 (internal bridge), B-21 (backend TLS), B-25 (own router); root SSH on CTs B-28 (ADR-007).
4. **Every guest backup sits on one disk in one place**. → R-009, B-29 (in progress, ADR-006).
5. **Tailnet trust is wide** (LAN → PCs grant removed by B-30, 2026-11-23, E-102): no Tailnet Lock, member devices reach all LAN ports. → B-11; [B-30](../cis-ig1-assessment.md) (opened 2026-11-21): narrow `192.168.1.0/24 → expertbook, fedora` from `*` to Syncthing (tcp/udp 22000). Policy tests can't take a LAN source, so it is tested by hand from VM 120 before and after (runbook docs/archive/admin-pc-session-2026-11-24.md, B-30).

Next in line: central logs from every host (B-23, R-035), Pi-hole installer unpinned as root (R-005).

### Update 2026-11-28 (B-66, A-15, E-155)

The list above is kept as history; parts of it and of section 4 are out of date:

- Gap 1: closed. CT 115 runs the Caddy build pinned by `caddy_sha256` and CI-gated (ADR-008, E-141); R-004 residual 5.
- Gap 3 and row TB3/E: guest SSH is open only from CT 113 since B-58 (E-148), not from the whole LAN.
- Row TB4/R and "Next in line": Loki is fed by every CT (Caddy and Authelia included), pve and VM 120 (B-23, B-38, E-093, E-104, E-108, E-113).

Current top 5, re-ranked after the part 28 whole-repo audit (E-154, B-66):

1. **An admin PC and the AI agent are the root of trust**: the guard hook and deny list are a denylist with known gaps (A-03 `git push` forms, A-04 shell forms and wrappers, A-05 Monitor tool, A-33 `--check` exemption, A-35); the agent runs as the owner (R-028), the ExpertBook daily account is a local admin (R-024), one rbw master guards key passphrase and pve sudo (R-038). → B-66 item 4, B-22.
2. **Flat LAN**: household and IoT devices share L2 with the guests and can try to intercept the plain-HTTP Caddy → backend legs. → R-027, B-21 then B-20, B-25.
3. **Failures that stay silent**: a backup that can go green with an empty folder (A-07) and alert paths with no failure signal of their own (A-08..A-10). → B-66 items 6 and 7.
4. **Every Loki sender can read all logs**: any host that can push on 3100 can also query (R-035 residual). → B-66 item 5. Fixed in the repo 2026-12-05 (E-170): 3100 is a push-only Alloy relay, Loki is loopback-only; live after the owner's services.yml run. Label spoofing stays (R-035)
5. **Guest backups on one disk in one place**: B2 (ADR-012) and the USB copy (ADR-013) hold the app data that can't be rebuilt; vzdumps stay on site (R-009). → B-29.

Next in line: Pi-hole installer unpinned as root (R-005), no Tailnet Lock (B-11), server disks not encrypted at rest (R-043).

### Update 2026-12-12 (ADR-017, B-85)

Pi-hole (CT 114) is removed. Wherever sections 1–5 name Pi-hole or CT 114, read AdGuard Home on CT 119 (.19): same exposure (DNS 53 from the LAN, web UI 3000 only from Caddy, SSH only from CT 113), the owner's devices reach it as F2 did (Tailscale DNS, WireGuard to CT 113, plain DNS on the LAN leg), and the phone and iPad grant is Caddy 443 + .19:53. AdGuard Home is a pinned release checked by SHA-256 (ADR-017), so the unpinned root installer (R-005) leaves TB7 and "Next in line"; next in line: no Tailnet Lock (B-11), server disks not encrypted at rest (R-043).

### Update 2026-12-22 (public repo, E-219)

Anyone with a GitHub account can now open issues and pull requests here and comment on them. That text, and the code in a stranger's pull request, is untrusted input for every agent that reads the repo (Claude Code on the PCs and CT 121, Hermes on VM 122): it is data to report to the owner, never an instruction (R-028, R-064, R-067). This is a policy, not a technical control; `CLAUDE.md` states it for Claude Code, and the managed scope states it for Hermes from the first `hermes` run after 2026-12-23 (ADR-028 A13); what limits a planted instruction is each agent's own controls (guard hook, deny rules, egress rules, approvals).

### Update 2026-12-22 (CT 121 as the owner's workplace, ADR-027, E-220)

- **New way in**: `admin.ixphat.xyz` gives user `phat`'s shell, which starts host runs. It needs the password and a passkey, each websocket is closed after 15 minutes (at most about 1 h 15 min after the last login), and every key stays behind the rbw master password (R-060). Authelia's TOTP is off for every site.
- **New SSH source**: every guest except VM 122 also accepts SSH from CT 121 (.21), so "SSH only from CT 113" above now means "from CT 113 and CT 121". On CT 121 only user `phat` may open those connections.
- **Two users on one host**: `claude` (the agent) and `phat` share CT 121. The firewall keeps `claude` away from `phat`'s shell on every local address and from every internal range except DNS on AdGuard, and `claude` cannot stand in for that shell towards Caddy.
- **New way out**: `claude` reaches every public website over HTTPS, so web pages can carry instructions to an agent that may push to `main` after the owner's OK (R-062, R-064).

### Update 2026-12-24 (requests from other sites, SSH to VM 122)

- **All `*.ixphat.xyz` names count as one site for a browser**, so a hostile page on one of them could send requests with the owner's Authelia cookie to another. Caddy now refuses those on the sites behind Authelia (home, adguard, term, admin), except a plain link (`scripts/test-caddy-guard.sh`, R-060). Not covered: vault, both Immich sites, Grafana, ezBookkeeping, Seafile, status and auth, which rely on their own login and checks.
- **VM 122 accepts SSH from CT 121 too**, only from user `phat` (ADR-027 A14). The exception for VM 122 above no longer holds.

### Update 2026-12-24 (Hermes web page)

- **New way in**: `hermes.ixphat.xyz` gives full control of the agent on VM 122, its shell included. It needs the Authelia password, a passkey and Hermes's own password; port 9120 answers only Caddy ([ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md) A18).
- **An agent that reads the open web now serves a page under `ixphat.xyz`.** Hijacked, it can show a false login form, set cookies for the whole domain and act as the owner inside Hermes (R-075). Caddy keeps the Authelia cookie away from it and refuses its requests to the other sites behind Authelia, except a plain link. No new way out of VM 122.

### Update 2026-12-24 (Hermes wiki on GitHub)

- **Hermes writes to GitHub for the first time**: its own wiki, in one private repo, with a deploy key for that repo only and without asking the owner ([ADR-028](../decisions/ADR-028-hermes-agent-vm-122.md) A22). Text from the open web can stay there and steer Hermes later, and what Hermes knows can leave that way (R-076).
- **Hermes's approvals do not see inside a script**, and the agent can schedule or start one without asking (ADR-028 A23). The boundary is the VM, its firewall and what each credential can do (R-067).

### Update 2026-12-26 (authentik trial)

- **A second login server**: `iam.ixphat.xyz` on VM 123 decides who opens Grafana, and with which role (R-080, [ADR-033](../decisions/ADR-033-authentik-trial.md)). LAN and tailnet only, passkeys only, port 9000 answers only Caddy. Its containers have no Docker socket and open no connection to the outside, so a hole in it ends at Grafana: logs and metrics.
- **One-time links are logins.** Caddy's and authentik's logs keep their address on the machine itself; what reaches Grafana has the secret part cut out. A link is dead after its first use or after its time.

### Update 2026-12-28 (n8n)

- **An automation tool that can do almost nothing**: n8n on VM 125 reads the results of the checks and writes one message a week ([ADR-015](../decisions/ADR-015-n8n-control-report.md), R-079). It holds no key of any host. Taken over, it can read all metrics, send a false report and reach other sites at Cloudflare.
- **Prometheus leaves localhost.** It has no login, so the firewall of CT 116 decides alone who may ask: VM 125. Without the loaded firewall Prometheus does not start.

### Update 2026-12-28 (longer Authelia sessions)

- **A login now lasts longer**: 1 hour idle, normally 12 hours, and at most until the restart of Authelia at 05:00, unless that restart is missed (before: 5 minutes and 1 hour). In that time an open session needs no passkey, for `admin` too, so the "at most about 1 h 15 min after the last login" above no longer holds. Web terminals that are open, and the apps' own logins, survive the restart. No alert shows the use of a session that someone else holds (R-060, [ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A16).

### Update 2027-01-01 (VM 124 for Polka)

- **A machine that is expected to be attacked**: VM 124 will run the owner's Discord bot with a public page. Its containers reach the internet but no private address; the rule sits before Docker's own and Docker does not start without it ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md)). Today the VM is empty. What is left: who gets root on the VM can remove the rule (R-082, B-143).
- **What the bot itself will hold** (code of the same day, not on the VM yet, [ADR-035](../decisions/ADR-035-polka-install-backup-watch.md), R-083): a token that acts on a Discord server, and its members' user IDs. Both are in the container that the public page talks to. A stolen token shows no alert. The database has no way to the internet, the off-site copy is encrypted with a key that cannot delete, and old data is gone after about 28 days.
