# CLAUDE.md

# homelab-iac
OpenTofu (bpg/proxmox) + Ansible for a Proxmox homelab. I work on Windows; Ansible runs in WSL
- pve: 192.168.1.42 (pve.ixphat.xyz), node "pve", one unprivileged LXC per service
- Pi-hole 192.168.1.14 (CT 114, DNS only), service IPs .11–.49, VMID = 100 + last octet
- Caddy 192.168.1.15 (CT 115): reverse proxy, wildcard cert *.ixphat.xyz via Cloudflare DNS-01 (token in vault)
  - Custom binary with caddy-dns/cloudflare via dpkg-divert + alternatives; updated by `caddy upgrade`, not apt
  - `caddy_proxies` in group_vars/all/main.yml is the single source for Caddyfile and Pi-hole local DNS; `dns: false` keeps a name out of Pi-hole and needs its own Cloudflare A record (DNS only), else the public wildcard sends it to .15 (browsers with secure DNS skip Pi-hole)
  - proxmox.ixphat.xyz → Caddy → pve:8006 (daily use); pve.ixphat.xyz stays direct → .42 (Pi-hole + Cloudflare A record) as fallback when Caddy is down
- Known risks (accepted)
  - pve.ixphat.xyz:8006 (fallback only) uses Proxmox's self-signed cert: TLS still encrypts, LAN/tailnet only, but clicking through warnings could hide a LAN MITM. Use proxmox.ixphat.xyz (real cert) day to day
  - Caddy → pve uses tls_insecure_skip_verify (self-signed backend): a LAN MITM between .15 and .42 would go unnoticed. Fix if needed: pin pve-root-ca.pem with tls_trust_pool
  - OpenTofu → pve uses `insecure = true` (self-signed cert): a LAN MITM could capture the tofu@pve token. Fix if needed: point the provider at pve-root-ca.pem instead
  - Caddy's plugin build comes from caddyserver.com's build service (`caddy add-package` / `caddy upgrade`): HTTPS download, but no checksum or signature on the binary. A compromised build service could swap the proxy that sees all TLS traffic (Vaultwarden included). Fix if needed: build with xcaddy and pin the hash
  - Pi-hole installs from basic-install.sh on GitHub master (roles/pihole) and update.yml runs `pihole -up`, both as root, unpinned and unchecksummed: a compromised pi-hole repo gets root on CT 114 (DNS for the whole LAN). Fix if needed: pin a release tag and check the script's hash
  - Tailnet clients show up as .13 in app logs (Tailscale userspace mode masquerades); LAN clients show their real IP
  - A PC with Tailscale on routes 192.168.1.0/24 through CT 113 even at home: stopping 113 cuts it off the LAN (seen 2026-11-14). Disconnect Tailscale on the PC first, or turn off "use subnet routes" while at home
- Docker VM 192.168.1.20 (VM 120, `docker`): Debian 13 cloud image, cloud-init user phat (passwordless sudo), `protection` on, CPU type host, 6 cores, 12 GB, 64 GB disk
  - Docker from Docker's apt repo, `local` log driver. DOCKER-USER (systemd unit `docker-user-firewall`) lets only Caddy reach published ports, except `docker_lan_ports` (whole LAN); phat is not in the docker group, use sudo. Each compose app is its own role, listed in `docker_apps` (inventory); the docker role runs their update/health in update.yml
  - Vaultwarden: vault.ixphat.xyz → .20:8081, data in /opt/vaultwarden/data, ADMIN_TOKEN argon2 hash in vault, signups off, IP_HEADER=X-Forwarded-For. Image tag pinned in roles/vaultwarden/defaults; bump it deliberately, update.yml then pulls it
  - virtiofs: `pve_dir_mappings` (group_vars) is the single source; host.yml creates folders, mappings and tofu's PVEMappingUser ACL, OpenTofu attaches them. Tested: disk-only `qm snapshot` and vzdump work with virtiofs; vzdump never includes the shared folders. Adding/removing needs a full VM stop/start
  - virtiofsd runs as root with no uid mapping or read-only option: host uids show as-is in the VM, `ro` is only a guest mount option. Never map all of /mnt/data1tb (pve-backup lives there)
  - Immich: two separate instances, family (immich.ixphat.xyz, /mnt/data1tb/immich-family) and camellia (camellia.ixphat.xyz, /mnt/data1tb/immich-camellia); keep their folders apart. Originals imported with immich-cli (old folders deleted 2026-11-14)
  - `immich` role loops over `immich_instances` (inventory): compose project immich-<name> in /opt/immich-<name> (Postgres there), server runs as uid 1101/1102 and owns its data folder, own ML container, ports 2283/2284. Version + all image digests pinned in roles/immich/defaults (server/ML digests: update.yml fails if they do not match the tag; postgres/valkey copied from the release docker-compose.yml)
  - Syncthing (camellia backup, one-way to the home PCs): image pinned in roles/syncthing/defaults, runs as uid 1102 with camellia mounted :ro. Hardening written into config.xml by Ansible (no discovery/relays/NAT/reporting/auto-upgrade, GUI login bcrypt in vault: `docker run --rm -it httpd:2-alpine htpasswd -nBC 12 phat`, store only the part after `phat:`); folder camellia kept send-only with marker `upload` (no .stfolder on a ro mount). GUI only via SSH tunnel: `ssh -N -L 8384:127.0.0.1:8384 phat@192.168.1.20`. Sync port 22000 tcp/udp open to the LAN (`docker_lan_ports`); PCs: receive-only, staggered versioning, ignoreDelete
  - App backups: `app-backup` (roles/docker) does SQLite `.backup` + integrity check into /opt/backups/<app>/<date> (root:1102 0750, keep `backup_keep`); apps add a timer via `tasks_from: timer` (also used by syncthing-check). Syncthing folder `backups` sends it to the PCs; `syncthing-check` (daily 08:00) alerts on PC unseen >3 days, connected PC not 100% synced or folder paused, folder errors, VM / >85%, any failed unit
  - ezBookkeeping: ezb.ixphat.xyz → .20:8082, uid 1103, SQLite in /opt/ezbookkeeping/data, registration off, trusted proxy = Caddy only, secret_key in vault (reused from the old install, signs logins). Image tag+digest pinned in roles/ezbookkeeping/defaults; DB schema updates itself on start
- OpenTofu token tofu@pve: role TofuLXC on /, role TofuVM (Cloudinit, HWType; CDROM and GuestAgent.Audit tested unneeded) only on /vms/<id> from `tofu_vm_ids`. A deeper ACL replaces /, so TofuLXC is repeated there. New VM = add its ID to `tofu_vm_ids` and run host.yml first
- Monitoring LXC 192.168.1.16 (CT 116, `roles/monitoring`): Prometheus (Debian pkg, 127.0.0.1:9090, 90 days), pve-exporter (pip venv, pinned, 127.0.0.1:9221), blackbox + Alertmanager (Debian, localhost only, cluster port off), Grafana (apt.grafana.com, pinned via /etc/apt/preferences.d, grafana.ixphat.xyz)
  - UIs other than Grafana only via SSH tunnel: `ssh -N -L 9090:127.0.0.1:9090 root@192.168.1.16` (9093 Alertmanager)
  - pve-exporter: token prometheus@pve!exporter (PVEAuditor on /, privsep; host.yml creates it, secret in vault), TLS verified against pve-root-ca.pem in roles/monitoring/files
  - node_exporter (Debian pkg, `roles/node_exporter`) only on pve and VM 120; systemd IPAddressAllow limits it to .16. Debian's build hides /mnt and /media, so the role sets the exclude list without mnt
  - systemd IPAddressAllow does nothing in an unprivileged LXC: Grafana's port 3000 is limited to Caddy by nftables in CT 116
  - Uptime checks: every `caddy_proxies` site over HTTPS (optional `probe:` path); alerts (Alertmanager → Discord) are availability only: SiteDown, GuestDown, TargetDown (5 min), CertExpiringSoon (<14 days). Disk/backup/sync alerts stay in homelab-check/syncthing-check
  - Dashboards and datasource are provisioned from roles/monitoring/files/dashboards (UI edits can't be saved). Grafana admin password from vault only applies on first start; later: `grafana cli admin reset-admin-password`
- Alerts → Discord (webhook URL in vault): PVE target `discord` + matcher `discord-alerts` (warning/error, incl. backup failures; create-only, delete in GUI to change), and `homelab-check` timer on pve 08:00 (data disk or local-lvm thin pool data/metadata >85%, any guest without a vzdump <2 days, any Immich instance without a DB dump <2 days, monitoring CT's Prometheus/Alertmanager not healthy; `--test` sends one message)
- Dead man's switch (healthchecks.io, alerts by email + ntfy, not Discord): homelab-check, syncthing-check and timer.yml jobs ping `hc-ping.com/<vault_healthchecks_ping_key>/<unit name>` after success (ExecStartPost, key in root-only /etc/healthchecks.env); Alertmanager's always-firing Watchdog pings check `watchdog` every 5 min. New timer job = add a check with the same slug. node_exporter's systemd collector + rule JobFailed alert on failed *-check/*-backup units
- Time zone Asia/Bangkok everywhere (pve; guests via roles/base, `homelab_timezone`): timers are local time: Immich dumps 02:00, app backups 02:30/02:35, vzdump 03:00, checks 08:00
- DHCP stays on the router (DNS .14, fallback 1.1.1.1) so the network works when pve is down; Pi-hole DHCP off
- Tailscale subnet router 192.168.1.13 (CT 113, userspace mode) advertises 192.168.1.0/24; split DNS ixphat.xyz → .14
- Router 192.168.1.1, its DHCP pool is .50–.99; never assign static IPs in that range
- /mnt/data1tb (sdb1, UUID 7f4eeac8-b26a-46f5-9b6a-a0c350671b8e) holds photos and backups: NEVER format, partition or wipe it
- Never run tofu apply/destroy yourself; run plan and summarize the result for me to review first
- tofu state is committed, encrypted with TF_VAR_state_passphrase (enforced); commit terraform.tfstate after every apply. Token comes from env PROXMOX_VE_API_TOKEN
- Always run ansible-playbook with --check --diff first; I run the real playbook myself
- Never hardcode secrets; use tfvars or ansible-vault
- Keep code comments short and easy to read
- LXC features: only nesting via OpenTofu (token cannot set others); Docker goes in a VM; root-only features (keyctl, fuse...) only via Ansible `pct set` + `ignore_changes`, last resort
- Possible future refactor (audit 3, skipped for now): merge the near-identical LXC .tf files into one resource with for_each; needs `tofu state mv` per CT so nothing is replaced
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
