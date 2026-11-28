# CLAUDE.md

# homelab-iac
OpenTofu (bpg/proxmox) + Ansible for a Proxmox homelab. Two admin PCs, each with repo, tofu and Ansible in ~/homelab-iac (ADR-002, R-028):
- ExpertBook: Fedora WSL, bash, Windows interop off
- Fedora PC (off-site): native Fedora, niri + DMS, fish shell: commands the owner runs there must work in fish or be wrapped in `bash -c '...'`; no interop wall, so the agent has the owner's full user
- Each PC has its own SSH key (passphrase), PVE token and Tailscale node, revocable on their own; no tfvars or token files: `PROXMOX_VE_API_TOKEN` and `TF_VAR_state_passphrase` come from rbw per command (`scripts/rbw-tofu`), or are typed with `read -s` as fallback; never put in shell config
- rbw (Vaultwarden account `ops`, only the ten `homelab-*` items; docs/runbooks/rbw.md): pinentry-curses, lock_timeout 300. The owner unlocks it only while the agent is idle (no Claude Code task running) and locks it right after (`rbw unlock && …; rbw lock`): rbw's socket is open to any process of the owner's user (R-028). Per-PC item names in `HOMELAB_RBW_TOKEN_ITEM` and `HOMELAB_RBW_SSH_ITEM` (not secrets); the helpers fail closed when rbw is locked or one is unset. Only the rbw master is typed in normal work (ADR-005, R-038); admin-PC sudo, fallbacks and the paper test stay typed
- pve: 192.168.1.42 (`pve_lan_ip`), node "pve", one unprivileged LXC per service
- Pi-hole 192.168.1.14 (CT 114, DNS only) serves only the owner's devices: Tailscale DNS global nameserver .14, override on (ADR-001); service IPs .11–.49, VMID = 100 + last octet
- Caddy 192.168.1.15 (CT 115): reverse proxy, wildcard cert *.ixphat.xyz via Cloudflare DNS-01 (token in vault)
  - Keep the wildcard cert: never per-name certs (they publish names in Certificate Transparency logs); never reuse the leaked names vaultwarden.ixphat.xyz and uptime.ixphat.xyz (E-036)
  - Custom binary with caddy-dns/cloudflare via dpkg-divert + alternatives: built from caddy/ (go.mod + go.sum), only `caddy_sha256` is installed (ADR-008, live 2026-11-27); update = bump go.mod, `scripts/build-caddy.sh`, new hash, CI match, update.yml; never `caddy upgrade` or apt
  - `caddy_proxies` in group_vars/all/main.yml is the single source for Caddyfile and Pi-hole local DNS; `dns: false` keeps a name out of Pi-hole and needs its own Cloudflare A record (DNS only), else the public wildcard sends it to .15 (browsers with secure DNS skip Pi-hole)
- Risks: docs/risk-register.md is the single source (R-001…); add or change risks there, never here. Day-to-day note from R-007: before stopping CT 113 keep Tailscale on (subnet routes off at home), reach pve over its own tailnet node and guests via `pct exec`/`qm guest exec 120` (guest SSH needs CT 113, B-58)
- Docker VM 192.168.1.20 (VM 120, `docker`): Debian 13 cloud image, cloud-init user phat (passwordless sudo), `protection` on, CPU type host, 6 cores, 12 GB, 64 GB disk
  - Docker from Docker's apt repo, `journald` log driver (tag = container name, Alloy ships it, E-113). DOCKER-USER (systemd unit `docker-user-firewall`) lets only Caddy reach published ports, except `docker_lan_ports` (whole LAN); phat is not in the docker group, use sudo. Each compose app is its own role, listed in `docker_apps` (inventory); the docker role runs their update/health in update.yml
  - Vaultwarden: vault.ixphat.xyz → .20:8081, data in /opt/vaultwarden/data, ADMIN_TOKEN argon2 hash in vault, signups off, IP_HEADER=X-Forwarded-For. Image tag pinned in roles/vaultwarden/defaults; bump it deliberately, update.yml then pulls it
  - virtiofs: `pve_dir_mappings` (group_vars) is the single source; host.yml creates folders, mappings and tofu's PVEMappingUser ACL, OpenTofu attaches them. Tested: disk-only `qm snapshot` and vzdump work with virtiofs; vzdump never includes the shared folders. Adding/removing needs a full VM stop/start
  - virtiofsd runs as root with no uid mapping or read-only option: host uids show as-is in the VM, `ro` is only a guest mount option. Never map all of /mnt/data1tb (pve-backup lives there) (R-008)
  - Immich: two separate instances, family (immich.ixphat.xyz, /mnt/data1tb/immich-family) and camellia (camellia.ixphat.xyz, /mnt/data1tb/immich-camellia); keep their folders apart. Originals imported with immich-cli (old folders deleted 2026-11-14)
  - Immich login: Authelia OIDC (clients immich-family/immich-camellia), settings only from roles/immich/templates/immich-config.json.j2 (`IMMICH_CONFIG_FILE`, admin UI read-only; keep map off, passkey off, storage template y/MM/dd). Daily account (user, mobile app) linked by hand; admin account is break-glass via `-e immich_password_login=true`
  - `immich` role loops over `immich_instances` (inventory): compose project immich-<name> in /opt/immich-<name> (Postgres there), server runs as uid 1101/1102 and owns its data folder, own ML container, ports 2283/2284. Version + all image digests pinned in roles/immich/defaults (server/ML digests: update.yml fails if they do not match the tag; postgres/valkey copied from the release docker-compose.yml)
  - Syncthing (camellia backup, one-way to the PCs; receivers: ExpertBook and Fedora PC, E-120/E-123; of the two only the Fedora PC counts as off-site, R-009; B2 is the other off-site copy, ADR-012): image pinned in roles/syncthing/defaults, runs as uid 1102 with camellia mounted :ro. Hardening written into config.xml by Ansible (no discovery/relays/NAT/reporting/auto-upgrade, GUI login bcrypt in vault: `docker run --rm -it httpd:2-alpine htpasswd -nBC 12 phat`, store only the part after `phat:`); folder camellia kept send-only with marker `upload` (no .stfolder on a ro mount). GUI only via SSH tunnel: `ssh -N -L 8384:127.0.0.1:8384 phat@192.168.1.20`. Sync port 22000 tcp/udp open to the LAN (`docker_lan_ports`); PCs: receive-only, staggered versioning, ignoreDelete
  - App backups: `app-backup` (roles/docker) does SQLite `.backup` + integrity check into /opt/backups/<app>/<date> (root:1102 0750, keep `backup_keep`); apps add a timer via `tasks_from: timer` (also used by syncthing-check). Syncthing folder `backups` sends it to both PCs (Syncthing's off-site copy: Fedora PC only, R-009; B2 daily, ADR-012); `syncthing-check` (daily 08:00) alerts on PC unseen >3 days, connected PC not 100% synced or folder paused, folder errors, VM / >85%, any failed unit
  - Off-site backup (ADR-012, `roles/offsite_backup`): restic (pinned release + sha256) to a private B2 bucket, daily 04:30 (`offsite-backup`: /opt/backups + camellia without thumbs/encoded-video, forget 7/4/6) and Sun 10:00 (`offsite-check`: prune + check 5%); both refuse 02:00–03:30. User `offsite-backup` with only CAP_DAC_READ_SEARCH under ProtectSystem=strict; repo URL, key and password in vault (`vault_offsite_backup_*`), /etc/offsite-backup.env root 0600. Restore needs the restic password (Vaultwarden + paper)
  - Homepage dashboard: home.ixphat.xyz → .20:8083, uid 1104 (PUID), config YAML rendered by Ansible from `caddy_proxies` + `homepage_cards`, mounted :ro, no docker.sock, no state (nothing to back up). No login of its own: Authelia forward_auth (`auth: true`), so in a break-glass it is open to the LAN/tailnet (read-only); widgets read-only: Immich keys with only `server.statistics`, Gatus, Proxmox + Grafana cards = PromQL through Grafana's datasource proxy with a Viewer service-account token (`homepage`, made by hand in the Grafana UI; Prometheus stays on 127.0.0.1, pve API stays firewalled); no Pi-hole widget (v6 has no read-only key). Image tag+digest pinned in roles/homepage/defaults
  - ezBookkeeping: ezb.ixphat.xyz → .20:8082, uid 1103, SQLite in /opt/ezbookkeeping/data, registration off, trusted proxy = Caddy only, secret_key in vault (reused from the old install, signs logins). Image tag+digest pinned in roles/ezbookkeeping/defaults; DB schema updates itself on start
  - ezBookkeeping login: Authelia OIDC only (client `ezbookkeeping`, matched by username, auto-register off; account linked by hand in Security → Third-Party Login); password login is break-glass via `-e ezbookkeeping_password_login=true`. Not behind forward_auth; its own token lasts 30 days
- OpenTofu token tofu@pve: role TofuLXC on /, role TofuVM (Cloudinit, HWType; CDROM and GuestAgent.Audit tested unneeded) only on /vms/<id> from `tofu_vm_ids`. A deeper ACL replaces /, so TofuLXC is repeated there. New VM = add its ID to `tofu_vm_ids` and run host.yml first
- Monitoring LXC 192.168.1.16 (CT 116, `roles/monitoring`): Prometheus (Debian pkg, 127.0.0.1:9090, 90 days), pve-exporter (pip venv, pinned, 127.0.0.1:9221), blackbox + Alertmanager (Debian, localhost only, cluster port off), Grafana (apt.grafana.com, pinned via /etc/apt/preferences.d, grafana.ixphat.xyz)
  - UIs other than Grafana only via SSH tunnel: `ssh -N -L 9090:127.0.0.1:9090 root@192.168.1.16` (9093 Alertmanager)
  - pve-exporter: token prometheus@pve!exporter (PVEAuditor on /, privsep; host.yml creates it, secret in vault), TLS verified against pve-root-ca.pem in roles/monitoring/files
  - node_exporter (Debian pkg, `roles/node_exporter`) only on pve and VM 120; systemd IPAddressAllow limits it to .16. Debian's build hides /mnt and /media, so the role sets the exclude list without mnt
  - systemd IPAddressAllow does nothing in an unprivileged LXC: CT 116 uses roles/firewall (default drop, SSH only from CT 113, 3000 only from Caddy)
  - Uptime checks: every `caddy_proxies` site over HTTPS (optional `probe:` path) and Pi-hole DNS (blackbox `dns_local`: first proxy name must resolve to Caddy, job `blackbox-dns`); Prometheus alerts (roles/monitoring/files/rules.yml, Alertmanager → Discord): SiteDown, DnsDown, GuestDown, TargetDown (5 min), LokiNotReady (20 min), CertExpiringSoon (<14 days), JobFailed, AuthFailures, AuthBanned; Watchdog goes to healthchecks.io only. Disk/backup/sync alerts stay in homelab-check/syncthing-check
  - Loki 3.7.10 (apt, pinned, ADR-004, B-23): TLS on .16:3100 with a pinned self-signed cert (made on CT 116; reference copy for API reads `roles/monitoring/files/loki-tls.crt`, not deployed: `curl --cacert` it, never `-k`), 30 days, push only from pve and guests; Grafana datasource provisioned. Ruler alerts (templates/loki-rules.yml.j2, tested in CI incl. `lokitool rules lint`): AutheliaLoginFailures, PveSshNotFromTailnet, SudoUnexpected; deployed (E-094, E-096)
  - Alloy (`roles/alloy`, group `alloy` in inventory): log shipper per host, journald → Loki with redaction; user alloy only in systemd-journal (homelab-check flags drift). Group holds all 8 servers (authelia, caddy, docker, gatus, monitoring, pihole, pve via host.yml, tailscale), deployed (E-093, E-104, E-108, E-113)
  - Dashboards and datasource are provisioned from roles/monitoring/files/dashboards (UI edits can't be saved). Grafana admin password from vault only applies on first start; later: `grafana cli admin reset-admin-password`
  - Daily Grafana login via Authelia OIDC (generic_oauth, client secret in vault), role Editor for group admins (Explore needs Editor in OSS), strict: no admins group = no login; local `admin` is break-glass only (Vaultwarden)
- Status page CT 117 192.168.1.17 (`roles/gatus`, status.ixphat.xyz, LAN/tailnet only): Gatus built from source on the controller (R-031), no package or release binary exists. Pins in roles/gatus/defaults; update: bump tag + commit, `scripts/build-gatus.sh` twice (hashes must match), put the hash in `gatus_sha256`, run update.yml. Ansible refuses any other binary. Config from `caddy_proxies` + inventory (sites, Pi-hole DNS, pings incl. pve LAN IP), SQLite, no alerts (Alertmanager only); runs as user gatus, ping only for its group (sysctl), 8080 only from Caddy
- Alerts → Discord (webhook URL in vault): PVE target `discord` + matcher `discord-alerts` (warning/error, incl. backup failures; create-only, delete in GUI to change), and `homelab-check` timer on pve 08:00 (data disk or local-lvm thin pool data/metadata >85%, any guest without a vzdump <2 days, any Immich instance without a DB dump <2 days, monitoring CT's Prometheus/Alertmanager not healthy, apt-daily-upgrade.timer inactive, user alloy in any group besides systemd-journal on a log shipper, Grafana homepage token (B-13) within 30 days of 2027-11-16, Grafana apt key within 30 days of 2027-08-22, an `nftables` line in pve's host.fw or any nft table (B-43, idle proxmox-firewall), no successful off-site backup on VM 120 in 48 h (ADR-012); `--test` sends one message)
- Dead man's switch (healthchecks.io, alerts by email + ntfy, not Discord): homelab-check, syncthing-check and timer.yml jobs ping `hc-ping.com/<vault_healthchecks_ping_key>/<unit name>` after success (ExecStartPost, key in root-only /etc/healthchecks.env); the nightly vzdump job's hook (`--script /usr/local/sbin/vzdump-hook`, host.yml) pings `vzdump/start`, then `vzdump` only if every guest succeeded, else `vzdump/fail`; Alertmanager's always-firing Watchdog pings check `watchdog` every 5 min. New timer job = add a check with the same slug. node_exporter's systemd collector + rule JobFailed alert on failed *-check/*-backup units
- pve: unattended-upgrades Debian-Security only (no PVE repo, no reboot) + Tailscale origin, same files as the guests via roles/base `tasks_from: updates` (never the whole base role on pve: its keys task is for guests), pings healthchecks `apt-daily-upgrade`; phat's password is create-only (`update_password: on_create`)
- Time zone Asia/Bangkok everywhere (roles/base `timezone.yml`, `homelab_timezone`; pve via `tasks_from`): timers are local time: Immich dumps 02:00, app backups 02:30/02:35, vzdump 03:00, checks 08:00
- Authelia CT 118 192.168.1.18 (`roles/authelia`, auth.ixphat.xyz, LAN/tailnet only): SSO + MFA portal. Apt package, key pinned by sha256 and version via /etc/apt/preferences.d (update: bump `authelia_version`, run update.yml)
  - Own config /etc/authelia/homelab.yml via a unit drop-in (package's sandbox kept, ProtectSystem=strict added); /etc/authelia root:authelia read-only (package tmpfiles masked); secrets in /etc/authelia/secrets (0440, `*_FILE` env), all from vault
  - File backend, single user phat (group admins, argon2id hash in vault), password reset off, notifier filesystem (`cat /var/lib/authelia/notification.txt` for 2FA registration codes); regulation per user only (tailnet = .13, R-006)
  - Caddy → Authelia is TLS: self-signed cert made on CT 118, Caddy trusts only that cert (`backend_cert` in `caddy_proxies`, no skip-verify), so services.yml runs Authelia before Caddy
  - Sites with `auth: true` in `caddy_proxies` get Caddy forward_auth (two_factor, group admins); their `probe:` path is bypassed only for CT 116/117 (GET/HEAD, exact path). Caddy strips the `authelia_session` cookie from every upstream and closes idle connections to Authelia after 5 s (Authelia's read timeout is 6 s, else 408 noise)
  - Break-glass: `-e authelia_forward_auth=false` on services.yml --limit caddy removes every forward_auth (template uses `| bool`: -e passes a string); docs/incident-response.md, tested E-038
  - Session: 5 min idle, 1 h max (single sign-on window; owner's choice over per-login prompts, 2026-11-18); OIDC consent once per app (1y)
  - OIDC provider, clients Grafana, immich-family, immich-camellia (`authelia_oidc_clients`, policy admins_2fa, PKCE S256): signing key made on CT 118 (/etc/authelia/oidc.key, vzdump only), HMAC secret and client digest from vault, read via the template filter (`X_AUTHELIA_CONFIG_FILTERS=template`)
  - 9091 only from Caddy, metrics 9959 only from CT 116 (alerts AuthFailures, AuthBanned); DB backup = vzdump only (lost DB = re-enrol 2FA; restore needs `storage_key`)
- Single user: the owner is the only user of every app and of Pi-hole; the household is not filtered (router DNS, ISP IPv6 RA DNS accepted, R-032)
- DHCP stays on the router (DNS 1.1.1.1, 1.0.0.1) so the household never depends on pve; Pi-hole DHCP off. If CT 113/114 is down, owner devices lose DNS. Pi-hole is the only Tailscale global nameserver on purpose (no 1.1.1.1: parallel queries would leak blocked domains). Break-glass: `tailscale set --accept-dns=false` on the affected device (tailnet stays up; reach hosts by 100.x or LAN IP), revert with `--accept-dns=true`; if no device works, turn "Override DNS servers" off in the Tailscale admin console from a phone on mobile data. Never turn Tailscale itself off: that cuts the way in to fix it
- Tailscale subnet router 192.168.1.13 (CT 113, userspace mode) advertises 192.168.1.0/24; split DNS ixphat.xyz → .14
- Router 192.168.1.1, its DHCP pool is .50–.99; never assign static IPs in that range
- /mnt/data1tb (sdb1, UUID 7f4eeac8-b26a-46f5-9b6a-a0c350671b8e) holds photos and backups: NEVER format, partition or wipe it
- AI coding agent (R-028): runs as the owner on both admin PCs, so it is not isolated from hosts; it never starts or uses an ssh-agent; `.claude/settings.json` denies ssh/scp/sftp, ~/.ssh, tofu apply/destroy, rbw and its helper scripts and folders, and asks before ansible-playbook. It only edits, lints, runs plan and --check; every real change is run by the owner
- pve admin only via the tailnet (B-10, docs/pve-firewall-plan.md): Tailscale on pve (`tag:pve`, policy in docs/tailscale-policy.hujson, applied by hand), GUI https://pve.<tailnet>.ts.net (tailscale serve); Ansible and OpenTofu use that name. pve firewall (`pve_firewall_enabled`) drops 22/8006 from the LAN except .16 (monitoring); console recovery: `pve-firewall stop`. /etc/pve refuses Ansible's copy, so host.yml stages files in /root/pve-firewall and `cat`s them in
- Never run tofu apply/destroy yourself; run plan and summarize the result for me to review first
- tofu state is committed, encrypted with TF_VAR_state_passphrase (enforced); apply only from a clean, up-to-date main (`git pull --ff-only`), then commit and push terraform.tfstate at once (two PCs, no locking; never merge state by hand). Token comes from env PROXMOX_VE_API_TOKEN; `tofu init` also needs TF_VAR_state_passphrase (encryption block), so read the passphrase before init (`scripts/rbw-tofu init` does it)
- Always run ansible-playbook with --check --diff first; I run the real playbook myself
- CM-01 guard (`ansible/cm01-guard.yml`, first play of host/services/update/software-drift.yml): stops every run, `--check` too, unless the tree is clean and HEAD == the local origin/main (no fetch: `git pull --ff-only` first, CI green); emergency only `-e cm01_override='<reason>'`, then a CM-01-E<n> entry in docs/audit/itgc-change-management-2026-11.md
- Monday CI (ADR-014): image-scan fails on a fixable Critical without an unexpired row in docs/vuln-triage/ignore.md (rows keyed to image:tag, basis R-nnn/N/A/SLA; an image bump drops or redoes its rows); the roadmap step fails on overdue and warns on items due within 14 days. Push/PR runs only report
- Never hardcode secrets; use tfvars or ansible-vault
- Never paste secret values into the chat (INC-002); to ask about vault entries show key names only, to compare secrets use hashes
- Never create a secret with echo/printf of a typed string in a shell (`$`, `!` get expanded, INC-001); generate it in Vaultwarden, copy it to paper, and test the stored copy at once
- Ansible vault password lives only in Vaultwarden (`ops` account) + paper (no password file); `scripts/rbw-vault-pass` prints it from rbw, `--ask-vault-pass` is the fallback. Quarterly secrets recovery test in docs/backup-policy.md
- Running playbooks (from ansible/): `rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook <playbook>.yml --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock` (same on both PCs, works in fish and bash); the ssh-agent lives only for that command (R-028); host.yml (pve, user phat) and update.yml (snapshots on pve) also need `--become-password-file ../scripts/rbw-become-pass`. Fallback without rbw: `ssh-add -t 30m ~/.ssh/id_ed25519`, `--ask-vault-pass` and `-K`
- Root on pve (from repo root): `rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "<cmd>"'; rbw lock` (sudo -S on stdin, no TTY); interactive commands: `ssh -t phat@pve.tail35e118.ts.net 'sudo …'` typed. SSH tunnels: `… 'scripts/rbw-ssh-add && rbw lock && ssh -N -L …'`
- Running tofu (from repo root): `rbw unlock && scripts/rbw-tofu -chdir=terraform plan; rbw lock`; fallback: `read -s` both variables
- Pre-push gate, both PCs: `git config core.hooksPath hooks` once per clone. hooks/pre-push runs scripts/pre-push-check.sh on each pushed commit in a temp worktree: vault.yml header, the generators `--check`, shellcheck, tofu fmt, ansible-lint (production), gitleaks on the pushed commits; any failure or missing tool = no push. Needs `sudo dnf install ShellCheck` and gitleaks 8.30.1 in `~/.local/bin` (URL and sha256 as in .github/workflows/security.yml)
- Keep code comments short and easy to read
- LXC features: only nesting via OpenTofu (token cannot set others); Docker goes in a VM; root-only features (keyctl, fuse...) only via Ansible `pct set` + `ignore_changes`, last resort
- Possible refactor of the near-identical LXC .tf files into one for_each resource: B-54 (plan only, needs `tofu state mv` per CT)
- Guests ignore_changes their template and user_account (create-only, would force replacement); SSH keys come from `phat_ssh_keys` via roles/base (exclusive)

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
