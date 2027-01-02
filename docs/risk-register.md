# Risk register

Single source of truth for risks in this homelab. Other docs link here instead of repeating them.
Owner of every risk: Phat. Last review: 2026-11-15. Next review: **2027-02-15** (quarterly, with the restore test and secrets recovery test in [backup-policy.md](policies/backup-policy.md)).

## Method

ISO/IEC 27005:2022-style, scaled to a single-operator homelab:

1. **Identify**: asset, threat, and the weakness that lets the threat hit the asset
2. **Analyse**: likelihood (L) and impact (I), each 1–5; score = L × I (1–25)
   - L: 1 rare (not expected in 5 years) · 2 unlikely · 3 possible (once in 1–2 years) · 4 likely · 5 expected (several times a year)
   - I: 1 negligible · 2 minor (annoyance, quick fix) · 3 moderate (a service down for a day, or limited data exposure) · 4 major (loss or exposure of personal data, or LAN-wide outage) · 5 severe (passwords, finances or all photos lost or exposed; full infrastructure takeover)
3. **Evaluate**: **inherent** = score with no controls; **residual** = score with the existing controls listed
   - Residual 1–8: may be accepted
   - Residual 9–14: accept only with a reason and a planned fix
   - Residual ≥ 15: must be treated before acceptance
4. **Treat**: accept (retain), mitigate (modify), transfer (share) or avoid
5. **Monitor**: review every quarter, and whenever a change touches the asset

## Summary

| ID | Risk | Inherent | Residual | Treatment |
|---|---|---|---|---|
| [R-001](#r-001) | pve fallback URL uses a self-signed cert | 10 | 3 | Accept |
| [R-002](#r-002) | Caddy → pve skips TLS verification | 10 | — | Closed 2026-11-15 (B-10) |
| [R-003](#r-003) | OpenTofu → pve skips TLS verification | 10 | — | Closed 2026-11-15 (B-10) |
| [R-004](#r-004) | Caddy plugin build unsigned, no checksum | 10 | 5 | Mitigated (ADR-008, 2026-11-27) |
| [R-005](#r-005) | Pi-hole install/update unpinned, as root | 8 | — | Closed 2026-12-12 (B-85, E-196) |
| [R-006](#r-006) | Tailnet clients all show as .13 in logs | 6 | 6 | Accept |
| [R-007](#r-007) | PC with Tailscale routes the LAN via CT 113 | 6 | 4 | Accept |
| [R-008](#r-008) | virtiofsd runs as root, no uid mapping | 8 | 6 | Mitigate + accept |
| [R-009](#r-009) | No off-site copy of the vzdumps | 5 | 3 | Accept (signed 2026-11-27) |
| [R-010](#r-010) | Backup RPO depends on a PC being on | 9 | 6 | Mitigate + accept |
| [R-011](#r-011) | Five apps share VM 120 | 10 | 8 | Mitigate + accept |
| [R-012](#r-012) | No separation of duties | 6 | 3 | Mitigate + accept |
| [R-013](#r-013) | Four cold archives of old CTs kept on backup-hdd | 3 | 3 | Accept (review quarterly) |
| [R-014](#r-014) | Monitoring history only in vzdump | 4 | 4 | Accept |
| [R-015](#r-015) | Monitoring runs on the host it watches | 12 | 4 | Mitigate |
| [R-016](#r-016) | Old DB dumps pile up on the PCs | 3 | 3 | Accept |
| [R-017](#r-017) | Stolen PC exposes the backups (both PCs now encrypted) | 8 | 4 | Mitigate |
| [R-018](#r-018) | ntfy topic is secret-by-obscurity | 4 | 4 | Accept |
| [R-019](#r-019) | Dead man's switch depends on one SaaS | 6 | 4 | Accept |
| [R-020](#r-020) | Health probes use plain HTTP | 1 | 1 | Accept |
| [R-021](#r-021) | CI scanners installed by version, not hash | 4 | 2 | Mitigate + accept |
| [R-022](#r-022) | IaC scanner has no Proxmox rules | 6 | 6 | Accept |
| [R-023](#r-023) | Some admin web UIs have no MFA (break-glass Grafana `admin`, Vaultwarden `/admin`) | 10 | 5 | Accept |
| [R-024](#r-024) | ExpertBook daily account is a local admin | 12 | 8 | Accept |
| [R-025](#r-025) | Router is an ISP-managed ONT with old firmware | 12 | — | Closed 2026-11-17 (router replaced, see R-034) |
| [R-026](#r-026) | Router admin uses the default password | 12 | — | Closed 2026-12-12 (E-192) |
| [R-027](#r-027) | IoT devices share the LAN with pve and the router | 12 | 8 | Mitigate + accept |
| [R-028](#r-028) | AI coding agent proposes or runs a harmful change; two admin PCs, one off-site | 15 | 5 | Mitigate + accept (G2 accepted outside rbw) |
| [R-029](#r-029) | Tailscale on pve is the only remote admin path | 10 | 5 | Mitigate + accept |
| [R-030](#r-030) | A critical secret has only one working copy | 20 | 5 | Mitigate + accept |
| [R-031](#r-031) | Gatus binary is built from source on the admin PC | 6 | 3 | Mitigate + accept (planned fix) |
| [R-032](#r-032) | Router IPv6 RA gives the household ISP DNS; LAN hosts get public IPv6 | 16 | 6 | Mitigated (B-16 done); household DNS accepted (ADR-001) |
| [R-033](#r-033) | DHCP clients hold addresses in the static range | 6 | — | Closed 2026-11-19 (B-15, E-079) |
| [R-034](#r-034) | New router is ISP-managed CPE the owner can't fully control | 12 | 8 | Accept |
| [R-035](#r-035) | Logs live on the host they monitor (central Loki on the same pve, ADR-004) | 6 | 6 | Accept |
| [R-036](#r-036) | pve can need hands-on recovery that remote access can't give | 9 | 6 | Mitigate + accept |
| [R-037](#r-037) | Shared password pattern across the owner's online accounts | 20 | 4 | Mitigated (E-083) + accept |
| [R-038](#r-038) | SSH key passphrase and pve sudo in rbw: one master password guards two factors (ADR-005) | 10 | 5 | Mitigate + accept |
| [R-039](#r-039) | main takes any push without review; CI runs only after push (force push and deletion blocked since 2026-12-22) | 6 | 6 | Accept |
| [R-040](#r-040) | ezbookkeeping 2.1.1: Go HTTP/2 server bug (GO-2026-6612), fixed in 2.2.0 (exception, B-32) | 6 | — | Closed 2026-12-04 (E-163) |
| [R-041](#r-041) | immich-server v3.4.3 (was v3.4.2): OpenEXR CVEs fixed in Debian, no rebuilt image (exception, B-32) | 8 | 4 | Accept (extension signed 2026-12-11, expires 2027-02-15) |
| [R-042](#r-042) | syncthing 2.1.7: KEV brotli + curl CVEs in the base image, no rebuilt image (exception, B-32) | 4 | — | Closed 2026-12-11 (E-186) |
| [R-043](#r-043) | Server disks (pve system disk, /mnt/data1tb) not encrypted at rest | 8 | 8 | Accept (review 2027-11-21) |
| [R-044](#r-044) | Immich PostgreSQL 14 past EOL (exception, B-35) | 8 | 4 | Accept (expires 2027-02-21 or B-35) |
| [R-045](#r-045) | No idle timeout for non-shell SSH sessions (tunnels, Ansible) | 6 | 3 | Accept (review 2027-11-21) |
| [R-046](#r-046) | One off-pve copy of camellia and the app backups (ExpertBook only) | 10 | — | Closed 2026-11-24 (E-120) |
| [R-047](#r-047) | Third-party apt repo apt.grafana.com on pve and the CTs (Alloy, Grafana, Loki) | 10 | 5 | Accept (review 2027-11-23) |
| [R-048](#r-048) | journald rate limit can drop container log bursts on VM 120 | 6 | 4 | Accept (review 2027-02-15) |
| [R-050](#r-050) | App sessions outlive the Authelia account (ezBookkeeping, Immich, Grafana, Seafile) | 6 | 3 | Accept (review 2027-02-15) |
| [R-051](#r-051) | Renovate GitHub App has write access to the IaC repo (ADR-009) | 10 | 5 | Mitigate + accept (review 2027-02-15) |
| [R-052](#r-052) | pve-exporter's Python dependencies are not pinned (CT 116) | 6 | 3 | Accept (review 2027-02-15) |
| [R-053](#r-053) | Tailscale apt package unpinned on pve and CT 113 (owner decision) | 10 | 5 | Accept (review 2027-02-15) |
| [R-054](#r-054) | Third-party cloud (Backblaze B2) holds the encrypted off-site backup (ADR-012) | 10 | 5 | Mitigate + accept (signed 2026-11-27, review 2027-02-15) |
| [R-055](#r-055) | Secrets briefly on a process command line (PVE Discord webhook; Pi-hole part gone 2026-12-12) | 4 | 2 | Accept (signed 2026-12-05, review 2027-02-15) |
| [R-056](#r-056) | Traffic without a measured hybrid key exchange (tailnet until Tailscale 1.106+, two LAN TLS legs) | 3 | 2 | Mitigate (B-89) + accept (review 2027-02-15) |
| [R-057](#r-057) | Login lockout of the only user from the tailnet or a guest (public username, per-user ban) | 4 | 2 | Accept (signed 2026-12-06, review 2027-02-15) |
| [R-058](#r-058) | Docker daemon defaults kept on VM 120 (no user-namespace remap, no auditd rules, writable root filesystems, no live restore) | 10 | 4 | Accept (signed 2026-12-11 and 2026-12-28, review 2027-02-15) |
| [R-059](#r-059) | Fixable image CVEs past the SLA with no fixed upstream image (Immich server, ML, Postgres; ezBookkeeping; Vaultwarden; B-96) | 6 | 3 | Accept (signed 2026-12-11, expires 2027-02-15) |
| [R-060](#r-060) | Stolen Authelia session gives a shell in the lab (web terminal CT 121, ADR-026, ADR-027; `term` 8, `admin` 10) | 15 | 10 | Accept, exception with no planned fix (signed 2026-12-28, review 2027-02-15; before: 5, signed 2026-12-22) |
| [R-061](#r-061) | Egress allow-list of CT 121 drifts from Anthropic's published ranges | 4 | 2 | Accept (signed 2026-12-19, review 2027-02-15) |
| [R-062](#r-062) | Data leaves CT 121 through DNS queries or HTTPS (web access for `claude`) | 6 | 6 | Accept (signed 2026-12-22, review 2027-02-15) |
| [R-063](#r-063) | claude.ai login token on CT 121's disk | 8 | 3 | Accept (signed 2026-12-19, review 2027-02-15) |
| [R-064](#r-064) | Unapproved commit on main or `claude-memory` from CT 121 (stolen `term` session or misused agent; main takes any push) | 15 | 10 | Accept (signed 2026-12-22, no planned fix: B-113 closed, review 2027-02-15) |
| [R-065](#r-065) | CT 121 per-user egress drifts (GitHub meta set, per-uid rules) | 6 | 4 | Accept (signed 2026-12-22, review 2027-02-15) |
| [R-066](#r-066) | term.ixphat.xyz becomes the single daily way in | 9 | 4 | Accept (signed 2026-12-22, review 2027-02-15) |
| [R-067](#r-067) | Prompt injection from the open web makes the Hermes agent misuse its shell, keys or token (VM 122, ADR-028) | 16 | 4 | Accept, with ADR-028 (signature in the addendum, review 2027-02-15) |
| [R-068](#r-068) | Discord account takeover gives control of the Hermes bot | 12 | 4 | Accept, with ADR-028 (signature in the addendum, review 2027-02-15) |
| [R-069](#r-069) | Read-only GitHub token on VM 122 leaks this repo and `claude-memory` | 9 | 2 | Accept, with ADR-028 (lowered from 6, signed 2027-01-01, review 2027-02-15) |
| [R-070](#r-070) | No spend cap in Hermes: a loop or misuse burns the model plan | 9 | 4 | Accept, with ADR-028 (signature in the addendum, review 2027-02-15) |
| [R-071](#r-071) | Hermes releases daily with no backports: a fixed flaw stays open while the pin waits | 12 | 6 | Accept, with ADR-028 (signature in the addendum, review 2027-02-15) |
| [R-072](#r-072) | Travel router's uplink is a network other people run: they see and can tamper with traffic outside the tunnels | 12 | 6 | Accept, with ADR-029 (signature in the addendum, review 2027-02-15) |
| [R-073](#r-073) | Travel router taken over (vendor flaw, cloud service, theft) and used against the owner's devices or the tailnet | 12 | 6 | Accept, with ADR-029 (signature in the addendum, review 2027-02-15) |
| [R-074](#r-074) | Hermes v1.0.7 runs with six fixable Criticals and no fixed upstream image (exception, VM 122) | 8 | 4 | Accept (signature in the addendum, expires 2027-01-31) |
| [R-075](#r-075) | A hijacked Hermes serves its web page to the owner: fake login form, cookies for the parent domain, acts as the owner inside Hermes | 12 | 4 | Accept, with ADR-028 A18 (signature in the addendum, review 2027-02-15) |
| [R-076](#r-076) | Hermes's wiki: a poisoned page is trusted later, and what Hermes knows can leave through the private repo | 12 | 6 | Accept, with ADR-028 A22 (signature in the addendum, review 2027-02-15) |
| [R-077](#r-077) | Pocket ID trial: a hole in a young login server opens Grafana (logs and metrics) | 12 | — | Closed 2026-12-26 (never installed, ADR-030 rejected, see R-080) |
| [R-078](#r-078) | An intruder avoids the trap ports, and silence is read as safety | 9 | 6 | Accept, with ADR-031 (signature in the addendum) |
| [R-079](#r-079) | n8n taken over: it reads every metric, writes false reports and has a way out to Cloudflare | 9 | 6 | Accept, with ADR-015 (signed 2026-12-28, review 2027-02-15) |
| [R-080](#r-080) | authentik trial: a hole in it, or a wrong right given in it, opens Grafana (logs and metrics) | 12 | 6 | Accept, with ADR-033 (signature in the addendum, until the trial ends) |
| [R-081](#r-081) | A mass delete in Seafile raises no alert | 6 | 3 | Accept (signed 2026-12-28, review 2027-02-15) |
| [R-082](#r-082) | A break-in in Polka reaches the home network | 12 | 6 | Accept, with ADR-034 (signed 2027-01-01, review 2027-02-15) |
| [R-083](#r-083) | Polka's bot token or its members' data gets into the wrong hands | 12 | 8 | Accept, with ADR-035 (signed 2027-01-01, review 2027-02-15) |
| [R-084](#r-084) | Someone reads or changes the finance data in fihnancee | 12 | 8 | Accept, with ADR-036 (signed 2027-01-02, review 2027-02-15) |

No residual score is 9 or higher since 2026-11-27 (R-004 lowered from 10 to 5 after ADR-008, E-141), except R-064 (10, accepted without a planned fix, E-220) and R-060 (10 when the longer session of ADR-027 A16 is deployed, accepted without a planned fix).

## Risks

### R-001
**pve fallback URL uses Proxmox's self-signed cert**
- **Asset**: Proxmox web UI and API on `https://<pve tailnet IP>:8006`
- **Threat**: a MITM goes unnoticed because users click through certificate warnings
- **Score**: inherent L2 × I5 = 10, residual L1 × I3 = 3
- **Treatment**: accept. Since B-10 daily use is `https://pve.<tailnet>.ts.net` (tailscale serve, valid cert); the self-signed :8006 is only a fallback when serve is broken, and only over the tailnet (WireGuard, so no LAN MITM). `pve.ixphat.xyz` and `proxmox.ixphat.xyz` are gone
- **Controls**: pve firewall drops 8006 from the LAN (E-022); Tailscale policy limits pve to the owner's PCs (E-021)
- **Fix if needed**: replace pve's cert with an ACME cert

### R-002
**Caddy → pve uses `tls_insecure_skip_verify`**
- **Asset**: Proxmox session cookies and credentials passing through Caddy
- **Threat**: a MITM between .15 and .42 reads or changes the traffic
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Treatment**: closed 2026-11-15: the Caddy `proxmox` site is removed and pve's firewall no longer accepts Caddy (B-10). History below
- **Controls (until closed)**: Caddy (CT 115) and pve share one bridge on one physical host, so the traffic normally never leaves the host; ARP spoofing from the LAN could still redirect it; `ansible/roles/caddy/templates/Caddyfile.j2`
- **Fix if needed**: pin `pve-root-ca.pem` with `tls_trust_pool` (pve-exporter already does this: 67aff75)

### R-003
**OpenTofu → pve uses `insecure = true`**
- **Asset**: the `tofu@pve` API token
- **Threat**: a LAN MITM captures the token and then creates or changes guests
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Treatment**: closed 2026-11-15: the provider uses `https://pve.<tailnet>.ts.net/` (valid cert, TLS verified); `tofu plan` showed no changes through it (B-10). History below
- **Controls (until closed)**: the token has only the TofuLXC role, plus TofuVM per VM (`ansible/host.yml`, Step 7), not Administrator; it is used from the LAN only; it comes from an environment variable and is never stored in the repo; `terraform/providers.tf`
- **Fix if needed**: point the provider at `pve-root-ca.pem`
- **Update 2026-11-28** (B-66, A-11, E-155): *Controls* above understate the token's reach. TofuLXC (`tofu_privs` in `ansible/group_vars/all/main.yml`) includes `Sys.Modify` and `Sys.Audit`, granted on `/` (`pveum acl modify / … --roles TofuLXC` in `host.yml`, propagate on by default), and the tokens are made with `--privsep 0`, so each token has the user's full rights: Sys.Modify on every node and on the datacenter options. Kept for `download-url` (templates). Proxmox docs, pveum(1), https://pve.proxmox.com/pve-docs/pveum.1.html (read 2026-11-28): "Sys.Modify: create/modify/remove node network parameters"; "Changing the policy requires Sys.Modify on /, like any other datacenter option"; PVEAdmin "has no rights to modify system settings (Sys.PowerMgmt, Sys.Modify, Realm.Allocate)"; "Both Permissions.Modify and Sys.Modify should be handled with care, as they allow modifying aspects of the system and its configuration that are dangerous or sensitive." Which API calls the token can make with it is **not verified live**. Wording only, no token change; narrowing it is B-66 item 9 (A-11). No rating change
- **Update 2026-11-29** (E-156): `ansible/host.yml` has no step numbers any more; "Step 7" above is its "OpenTofu API access" section
- **Update 2026-12-04** (B-66, A-11, E-170): `Sys.Modify` removed from TofuLXC. `download-url` accepts `Sys.AccessNetwork` on `/nodes/{node}` instead of `Sys.Audit` + `Sys.Modify` on `/` (pve-storage `src/PVE/API2/Storage/Status.pm`, `download_url` permission check, read 2026-12-04), so host.yml grants a TofuNode role (`tofu_node_privs`) on `/nodes/pve`, repeating TofuLXC there. host.yml first asserts the running PVE knows `Sys.AccessNetwork`. Live after the owner's host.yml run; template download itself not re-tested (no new template). No rating change

### R-004
**Caddy plugin build comes from caddyserver.com with no checksum or signature**
- **Asset**: the Caddy binary, which sees all TLS traffic (Vaultwarden included)
- **Threat**: a compromised build service swaps in a malicious proxy
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5 (was L2 × I5 = 10 until 2026-11-27)
- **Treatment**: mitigated by ADR-008 on 2026-11-27, residual accepted by the owner (addendum below). Before: accept, with a planned fix; owner's reason: the build service is run by the Caddy project and is downloaded over HTTPS
- **Controls**: HTTPS download; snapshot before every update (`ansible/update.yml`); c89e8c3
- **Planned fix**: build with xcaddy in CI and pin the binary's hash (backlog B-12, next quarter)
- **Design 2026-11-21**: [ADR-008](decisions/ADR-008-pinned-caddy-build.md): Caddy + plugin built from hash-pinned `caddy/go.sum` (no xcaddy), CI rebuild-and-compare against `caddy_sha256`, Ansible installs only that hash behind `caddy_pinned_build` (off). Rating unchanged until deployed
- **Deployed 2026-11-27** (E-141): CT 115 runs the pinned build (v2.11.9 + caddy-dns/cloudflare v0.2.4, `caddy_sha256`), `caddy_pinned_build: true`. Controls now: public source pinned by go.sum and sum.golang.org; same SHA-256 on the ExpertBook and on GitHub runners (CI `caddy-build` fails on a mismatch); Ansible refuses any other binary; `caddy validate` before every restart; snapshot before every update. Left: a malicious upstream release that the owner pins on purpose (bumps are deliberate, ADR-009)

### R-005
**Pi-hole installs from `basic-install.sh` on GitHub master and updates with `pihole -up`, both unpinned and as root**
- **Asset**: CT 114, which provides DNS for the whole LAN
- **Threat**: a compromised pi-hole repo gets root in CT 114 and can redirect DNS
- **Score**: inherent L2 × I4 = 8, residual L2 × I4 = 8
- **Treatment**: accept
- **Controls**: an unprivileged LXC (no root on the host); snapshot before every update (`ansible/update.yml`); the router hands out 1.1.1.1 as fallback DNS; f5ccd2e
- **Fix if needed**: pin a release tag and check the script's hash
- **Update 2026-12-04** (B-66, A-26, E-170): the installer script is pinned to tag `v6.6` + sha256 (`pihole_installer_tag`/`_sha256`, `roles/pihole`), its HL-02 exception removed. Still unpinned: what the script fetches (the repos' default branch, the latest FTL release) and `pihole -up`, so the treatment stays accept. No rating change
- **Update 2026-12-04** (B-66, A-25, E-170): the web password is now set only while none is set (a set/empty check, the hash is never registered); `pihole` passes it on `pihole-FTL`'s argv even when read from stdin, so it is exposed once instead of every play. Rotate with `pihole setpassword` on CT 114 after updating the vault. Recorded with the rest of A-25 in [R-055](#r-055)
- **Note 2026-11-27** (audit F-07, E-139): the web password (`pihole setpassword`, every play) and the TOTP secret (only when empty) are passed as arguments in `roles/pihole`, so they are readable in `/proc/<pid>/cmdline` by any process on CT 114 while the command runs; `no_log` only hides Ansible's output. Stdin does not help: Pi-hole v6.6's `pihole setpassword` can read it from stdin but then runs `pihole-FTL --config webserver.api.password <value>` itself, and FTL v6.9 takes the value only from its arguments (upstream source read 2026-11-27). Accepted under this risk, no new risk
- **Closed 2026-12-12** (B-85, E-196): Pi-hole and CT 114 are removed; AdGuard Home (ADR-017) is a pinned release checked by SHA-256, so Pi-hole's unpinned installer and `pihole -up` no longer run anywhere

### R-006
**Tailnet clients show up as 192.168.1.13 in app logs**
- **Asset**: app logs used for accountability (Vaultwarden, Immich, ezBookkeeping)
- **Threat**: an action by a tailnet client can't be traced to its device
- **Score**: inherent L3 × I2 = 6, residual L3 × I2 = 6
- **Treatment**: accept. Tailscale userspace mode in an unprivileged LXC masquerades the traffic, and fixing it would need a privileged LXC
- **Controls**: the Tailscale admin console still logs which device connected; LAN clients show their real IP (23d6d6d)

### R-007
**A PC running Tailscale routes 192.168.1.0/24 through CT 113, even at home**
- **Asset**: the PC's LAN access (availability)
- **Threat**: when CT 113 stops, the PC loses the LAN (seen 2026-11-14)
- **Score**: inherent L3 × I2 = 6, residual L2 × I2 = 4
- **Treatment**: accept
- **Controls**: written procedure: disconnect Tailscale, or turn off "use subnet routes", at home; GuestDown alert for CT 113 (`ansible/roles/monitoring/files/rules.yml`). Since B-10 pve admin doesn't use this route: the PCs reach pve directly over the tailnet
- **Update 2026-11-28** (audit part 20, F-01): since B-58 (E-148) guest SSH works only through CT 113, and pve drops LAN 22/8006 (B-10), so "disconnect Tailscale" is a dead end: it brings back the PC's LAN web access but no admin path. Fallback with CT 113 down: keep Tailscale on ("use subnet routes" off is fine at home), reach pve over its own tailnet node, then `pct exec <id>` / `pct enter <id>`, or `qm guest exec 120` for VM 120 ([incident response](incident-response.md#ct-113-subnet-router-down)). No rating change

### R-008
**virtiofsd runs as root with no uid mapping and no read-only option**
- **Asset**: the files on pve's data disk that are shared into VM 120
- **Threat**: root in VM 120 can write to the shared host folders under any uid
- **Score**: inherent L2 × I4 = 8, residual L2 × I3 = 6
- **Treatment**: mitigate, then accept
- **Controls**: only the two Immich folders are mapped, never all of /mnt/data1tb (pve-backup stays unreachable); `pve_dir_mappings` is the single source and `ansible/host.yml` asserts each mapping's path; Syncthing mounts camellia `:ro`; ecd1eab

### R-009
**No off-site copy of the vzdumps**
- **Asset**: all data (photos, passwords, finances)
- **Threat**: fire or theft at home destroys the server and the PCs together
- **Score**: inherent L1 × I5 = 5, residual L1 × I3 = 3 (was 5; owner signed 2026-11-27, see the proposed rating below)
- **Treatment**: accept
- **Controls**: the family photos have an offline hard copy; Vaultwarden items are also cached on clients; camellia (originals + Immich DB dumps) and the app backups (Vaultwarden, ezBookkeeping) have one off-site copy, on the Fedora PC (E-120: receive-only, ignoreDelete, versioned, LUKS2). The ExpertBook's copy (E-123) is a second copy, not an off-site one: the laptop has no fixed site, so a fire or theft can take it with pve
- **Update 2026-11-24** (E-120): stays open. Off-site: only the Fedora PC copy above. None: every vzdump (all guests, e.g. Authelia, monitoring history) and Immich family's DB dumps, until B-29; Immich family has only the offline hard copy. Rating unchanged: no restore from an off-site copy yet (Design line)
- **Planned fix** (owner, 2026-11-15): off-site copy on the Fedora PC, which is kept off-site (B-09); until then, keep the offline hard copy outside the home and refresh it
- **Design** (2026-11-21, [ADR-006](decisions/ADR-006-offsite-backup.md), proposed): weekly restic push of the newest vzdumps to an append-only rest-server on the Fedora PC over Tailscale; build is B-29. Rating unchanged until the off-site restore is proven
- **Update 2026-11-27** ([ADR-012](decisions/ADR-012-offsite-backup-b2.md)): treatment adds a daily restic backup from VM 120 to Backblaze B2 of the data that can't be rebuilt (app backups, camellia originals + Immich DB dumps), independent of the Fedora PC; new third-party risk [R-054](#r-054). Not covered by it: vzdumps and Immich family (media, offline hard copy). Code only; rating unchanged until the first B2 restore is evidenced (E-142 planned)
- **Update 2026-11-27** (E-142): deployed; first backup and a first restore from B2 proven (SHA-256 match). camellia and the app backups now stay off-site wherever the Fedora PC is. Still not off-site: vzdumps (Authelia DB, monitoring history, Immich Postgres) and Immich family's DB dumps. Rating unchanged pending owner review: the residual left is mostly rebuildable state
- **Proposed rating 2026-11-27** (advisor; owner sign-off required): impact 5 → 3, residual **L1 × I3 = 3**. Everything that can't be rebuilt has an off-site copy with a proven restore (B2, E-142), plus an offline copy from ADR-013. Fire or theft at home would still lose every vzdump: guests are rebuilt from git (OpenTofu + Ansible), Authelia 2FA re-enrolled, monitoring history and Immich family's albums and faces lost (its photos have the offline hard copy). Days of rebuild work, no lost photos, passwords or finances. Summary table changes only after the owner signs

- **Update 2026-11-27** (audit part 12, F-04, E-144): title shortened from "No off-site copy of the vzdumps (camellia and app backups: Fedora PC only)": camellia and the app backups are off-site in B2 (E-142) and offline on USB (E-143). No rating change
- **Reminder 2026-12-23** (owner, open): open the offline hard copy of the Immich family photos, compare its file count with the server's, and keep it away from the server. No test of this copy is on record. No rating change
### R-010
**Backup RPO depends on a PC being switched on**
- **Asset**: camellia photos and app backups (one day RPO)
- **Threat**: a PC stays off, the server copy is lost, and days of data go with it
- **Score**: inherent L3 × I3 = 9, residual L2 × I3 = 6
- **Treatment**: mitigate, then accept
- **Controls**: `syncthing-check` alerts when a PC hasn't connected for more than 3 days or isn't fully synced (`ansible/roles/syncthing/templates/syncthing-check.py.j2`, 49bc06b); 14 days of app backups also stay on the VM

### R-011
**Vaultwarden, Immich, Syncthing, ezBookkeeping and Seafile share VM 120** (plus the Homepage dashboard, which holds no data)
- **Asset**: all five apps and their data
- **Threat**: one VM failure or compromise hits them all
- **Score**: inherent L2 × I5 = 10, residual L2 × I4 = 8
- **Treatment**: mitigate, then accept. One VM per app isn't worth the RAM and upkeep; Vaultwarden is the first to split out if this is tightened
- **Controls**: one uid and data folder per app (Homepage: uid 1104, config read-only, no docker.sock, read-only API keys); published ports reachable only from Caddy (DOCKER-USER, `ansible/roles/docker/templates/docker-user-firewall.service.j2`); backups mounted read-only; recovery copies outside the VM (vzdump, PCs)
- **Update 2026-12-28** (B-140, E-245): Seafile ([ADR-023](decisions/ADR-023-seafile-file-sync.md)) shares VM 120 too, so one break-in or failure there can hit all its apps. "One uid per app" does not hold for it: Seafile runs as root inside its container (`NON_ROOT=false`), with one folder of its own mounted. Score unchanged
- **Update 2027-01-02** ([ADR-036](decisions/ADR-036-fihnancee-on-vm-120.md)): fihnancee, the owner's finance app, shares VM 120 too, with its own PostgreSQL. It has no uid of its own on the VM: the app's container is read-only and without extra rights, and its data is in a Docker volume. Other containers on the VM can reach its port and meet its login. Score unchanged

### R-012
**No separation of duties: one operator does every role**
- **Asset**: integrity of every change
- **Threat**: a mistaken or malicious change goes unreviewed
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3
- **Treatment**: mitigate, then accept (no separation is possible with one person)
- **Controls**: every change goes through git; `--check --diff` and `tofu plan` before apply; CI security scans on every push (`.github/workflows/security.yml`, 6125bcc); Discord alerts

### R-013
**Four cold archives of old-install CTs kept on backup-hdd (newest of each, 2026-11-12)**: `lxc-110` Immich and `lxc-122` camellia (old DBs: albums, people, descriptions), `lxc-111` Vaultwarden, `lxc-120` ezBookkeeping
- **Asset**: stale copies of finances, photo metadata and an old password vault (items encrypted with the master password of that time; `rsa_key.pem` is not)
- **Threat**: retained longer than needed; their CT types/IDs are not backed up any more, so the nightly prune never removes them
- **Score**: inherent L1 × I3 = 3, residual L1 × I3 = 3 (was 2 with only the ezBookkeeping archive; I3 for the vault copy)
- **Treatment**: accept; review each at the quarterly restore test and delete by hand when no longer needed. All other old-install archives deleted 2026-11-16 (E-029); `lxc-101` (Uptime Kuma, not migrated: replaced by Gatus) deleted 2026-11-16 (E-030)
- **Controls**: root-only backup disk; SHA-256 of all four in `/root/kept-archives.sha256` on pve (`sha256sum -c` from the dump folder); deletion by dry-run list first (E-029, E-030)

### R-014
**Monitoring history exists only in vzdump**
- **Asset**: 90 days of Prometheus metrics and Grafana's DB in CT 116
- **Threat**: losing CT 116 loses the graph history
- **Score**: inherent L2 × I2 = 4, residual L2 × I2 = 4
- **Treatment**: accept
- **Controls**: nightly vzdump; dashboards, datasource, rules and all config are in this repo (`ansible/roles/monitoring`)

### R-015
**Monitoring runs on the host it watches**
- **Asset**: alerting
- **Threat**: pve goes down, so Prometheus and Alertmanager go down with it and no alert is sent
- **Score**: inherent L3 × I4 = 12, residual L1 × I4 = 4
- **Treatment**: mitigate
- **Controls**: Alertmanager's always-firing Watchdog pings healthchecks.io every 5 minutes, so silence (pve or CT 116 down) alerts by email and ntfy (`ansible/roles/monitoring/files/alertmanager.yml`, bebedfc); `homelab-check` also checks CT 116 daily
- **Note**: the old text in backup-policy.md ("a pve outage shows as missing Discord messages") predates the dead man's switch and is replaced by this entry

### R-016
**Old DB dumps accumulate on the PCs (ignoreDelete)**
- **Asset**: PC disk space
- **Threat**: the disk fills up
- **Score**: inherent L3 × I1 = 3, residual L3 × I1 = 3
- **Treatment**: accept; prune by hand when space matters

### R-017
**Stolen PC exposes the backups (was: no disk encryption on the PCs)**
- **Asset**: camellia photos and the Vaultwarden backup on the PCs, including `rsa_key.pem`
- **Threat**: a stolen PC exposes the photos; with the live server's `rsa_key.pem` a thief could forge login tokens for vault.ixphat.xyz and fetch or delete encrypted items (not read them), from the LAN or tailnet only
- **Score**: inherent L2 × I4 = 8, residual L1 × I4 = 4 (was 8 until 2026-11-18)
- **Treatment**: mitigate. Owner decision 2026-11-14 was no BitLocker (`manage-bde -status C:` showed Fully Decrypted, Protection Off); reversed 2026-11-18: ExpertBook BitLocker XTS-AES 128 with TPM, whole drive (E-071); Fedora PC LUKS2 on / and /home with its own passphrase (E-050, E-070)
- **Controls**: disk encryption on both PCs, recovery key / passphrase on paper (key sheet C) and in Vaultwarden; physical security; vault items stay encrypted with the master password; Vaultwarden is not internet-facing; 420a8e4
- **If a PC is lost**: rotate the key: stop vaultwarden, delete `/opt/vaultwarden/data/rsa_key*`, start it (this creates a new key and logs out all sessions)

### R-018
**ntfy topic is secret-by-obscurity**
- **Asset**: the dead man's switch alert channel (healthchecks.io → ntfy)
- **Threat**: anyone who knows or guesses the topic name can read the alerts (which reveal job names and outage times) or post fake ones
- **Score**: inherent L2 × I2 = 4, residual L2 × I2 = 4
- **Treatment**: accept
- **Controls**: alerts carry no secrets; email is a second, independent channel; the topic name ends in a long random part (owner confirmed 2026-11-15; the name is kept out of this repo)
- **Fix if needed**: self-host ntfy with access control, or use a reserved topic

### R-019
**The dead man's switch depends on a single SaaS (healthchecks.io)**
- **Asset**: the alerts sent when everything is down or a job never ran
- **Threat**: while healthchecks.io is down, neither its ntfy nor its email alerts arrive
- **Score**: inherent L2 × I3 = 6, residual L2 × I2 = 4
- **Treatment**: accept
- **Controls**: Discord alerts (homelab-check, syncthing-check, Alertmanager, PVE notifications) don't go through healthchecks.io, so only the "everything is silent" case depends on it; pings use `-` and `--retry 3`, so a healthchecks.io outage never fails a job

### R-020
**Health probes use plain HTTP**
- **Asset**: Vaultwarden, Immich, ezBookkeeping and monitoring (CT 116) health responses
- **Threat**: interception (Checkov `CKV2_ANSIBLE_1`)
- **Score**: inherent L1 × I1 = 1, residual L1 × I1 = 1
- **Treatment**: accept. The probes go to the guest's own IP or 127.0.0.1, so the packets never leave the guest; skipped inline in the `health.yml` files with this reason (8c04bf6)

### R-021
**CI scanners are pinned by version but not by hash, and there is no Dependabot**
- **Asset**: the CI results
- **Threat**: a compromised PyPI release of Checkov or ansible-lint tampers with the results
- **Score**: inherent L2 × I2 = 4, residual L1 × I2 = 2
- **Treatment**: mitigate, then accept
- **Controls**: `permissions: contents: read`, no secrets in CI, `persist-credentials: false`, actions pinned by full commit SHA, the gitleaks binary checked by sha256 (6125bcc)
- **Fix if needed**: `pip install --require-hashes`; add Dependabot for the actions
- **Update 2026-12-13** (ADR-024, E-200): CI now has one secret, `DISCORD_WEBHOOK_CI`, in the separate `renovate-alert.yml` (no pip install, no third-party action, no token); `security.yml`, where checkov and ansible-lint are installed, still has none, so the revisit trigger is checked and the treatment stands; `.claude/rules/ci.md` now scopes it to "if security.yml ever gets a secret or a write token". Checkov and ansible-lint patch updates are now automerged by Renovate after green CI
- **Update 2026-12-22** (ADR-027 A7.7): CI installs checkov, ansible-core and ansible-lint with uv from hash locks that cover every dependency, so *Fix if needed* is done, and Renovate has watched the actions since ADR-009. Left: Ansible collections by version only, and a bad release that a green CI run merges with its new hash

### R-022
**The IaC scanner has no rules for bpg/proxmox**
- **Asset**: assurance about `terraform/`
- **Threat**: a clean Checkov result is taken as "secure" when Checkov ran 0 checks on Terraform
- **Score**: inherent L3 × I2 = 6, residual L3 × I2 = 6
- **Treatment**: accept (no scanner covers this provider: Trivy doesn't either)
- **Controls**: `tofu validate` and tflint in CI; every `tofu plan` is reviewed by the owner before apply; the gap is stated in the workflow

### R-023
**Some admin web UIs have no MFA: Grafana `admin` (break-glass), Pi-hole, Syncthing GUI, and Vaultwarden `/admin` while turned on**
- **Asset**: Vaultwarden user management (the admin page can delete users or remove their 2FA, but cannot read vault items), dashboards, DNS settings, sync settings
- **Threat**: a stolen or guessed admin password or token gives admin access without a second factor
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Treatment**: accept. Vaultwarden's admin page has no MFA option, only the token
- **Controls**: Vaultwarden `/admin` off by default, turned on only for maintenance with `-e vaultwarden_admin_enabled=true` (E-014); its token is an argon2 hash (`roles/vaultwarden` asserts it, E-005); all UIs reachable only from the LAN or tailnet, and the tailnet needs GitHub passkey + TOTP (E-007); Syncthing, Prometheus and Alertmanager GUIs only via SSH tunnel (key-only SSH); every password is unique and in ansible-vault. Homepage (home.ixphat.xyz) is no longer in this risk: Authelia login with 2FA in front of the whole site (E-038), its own password gate removed (E-039); in a break-glass (`authelia_forward_auth=false`) it is open to the LAN/tailnet, but it can only read (Immich keys limited to `server.statistics`; pve and guest numbers come from Prometheus through Grafana's datasource proxy with a Viewer service-account token, so neither Prometheus nor the pve API is opened to VM 120; no Pi-hole widget because Pi-hole v6 only offers admin-level credentials)
- **Update 2026-11-18**: Grafana daily login is Authelia OIDC with two factors, role Editor (E-063); the local `admin` stays password-only as break-glass (Vaultwarden, E-061); Grafana's built-in alerting is off, so Editor cannot add alert rules or contact points (E-064). Immich (both instances) logs in only via Authelia OIDC with two factors; password login is off, the admin account returns only with `-e immich_password_login=true` (E-066). ezBookkeeping likewise: Authelia OIDC only, its password login returns only with `-e ezbookkeeping_password_login=true` (E-068). Score unchanged: the other UIs still have no MFA
- **Update 2026-11-18 (B-24 built, E-072)**: Pi-hole web UI and API ask for a TOTP code after the password (seed in ansible-vault and Ente Auth, set by `roles/pihole` only when empty, no app password). Syncthing GUI: the compensating control in the decision below is accepted instead of app MFA (tunnel-only on `127.0.0.1:8384`, so SSH key with passphrase, then the GUI's bcrypt password). Still without MFA, so R-023 stays open: Grafana local `admin` (break-glass, password only) and Vaultwarden `/admin` (token only, off unless turned on for maintenance); neither app offers MFA for these logins. Score unchanged
- **Update 2026-12-12 (CIS 6.5)**: Grafana's local password login (form and basic auth) is off by default, like Immich and ezBookkeeping: `GF_AUTH_DISABLE_LOGIN` and `GF_AUTH_DISABLE_LOGIN_FORM` in `roles/monitoring`, back on only with `-e monitoring_grafana_password_login=true`. So both remaining no-MFA logins (Grafana `admin`, Vaultwarden `/admin`) are off unless turned on for break-glass or maintenance. Score unchanged
- **Rejected**: a Caddy rule allowing `/admin` only from the PCs' IPs. Logs show the ExpertBook as a DHCP-pool address on the LAN and as 192.168.1.13 via Tailscale, shared by every tailnet device (R-006), so no IP identifies it (E-014)
- **Decision 2026-11-18 (owner-approved, build in B-24)**: Pi-hole gets its own v6 TOTP (`webserver.api.totp_secret`, enforced on the web UI and the API; seed in ansible-vault and Ente Auth; the `pihole` role sets it only when the setting is empty, so normal runs don't log out; no app password). Not Caddy forward_auth: Pi-hole's UI polls its API, so when the Authelia session ends (5 min idle, 1 h max) the page breaks until reloaded, as seen with Paisa and Homepage, and DNS admin would depend on CT 118. Syncthing GUI: no change. It is published only on VM 120's `127.0.0.1:8384` (`roles/syncthing/templates/compose.yml.j2`; `docker_lan_ports` is only 22000), so reaching it needs phat's SSH key with its passphrase (possession) and then the GUI's bcrypt password (knowledge); recorded as the compensating control. Caddy + forward_auth rejected: it would publish 8384 to Caddy, relax Syncthing's Host check and hit the same session breakage

### R-024
**ExpertBook daily account is a local administrator**
- **Asset**: the ExpertBook, which holds Syncthing copies of camellia and the app backups (incl. `rsa_key.pem`)
- **Threat**: malware run by the user gets admin rights with one UAC prompt (or a UAC bypass), then disables protections or reads the backups
- **Score**: inherent L3 × I4 = 12, residual L2 × I4 = 8
- **Treatment**: accept (owner decision 2026-11-15: convenience of a single account)
- **Controls**: Defender with real-time and tamper protection, signatures current; automatic Windows updates; firewall on; AutoPlay off (E-009)
- **Fix if needed**: a separate local admin account, daily account as standard user
- **Update 2026-12-12 (CIS 5.4)**: the Fedora PC daily account is in `wheel` (E-126); sudo asks for the password each time and both PCs are single-user. Accepted with the ExpertBook case until the next quarterly review 2027-02-15; 5.4 stays 🟡. Signed: Phat (owner) 2026-12-12

### R-025
**Closed 2026-11-17**: the ISP replaced this router (E-042); the new device's risks are [R-034](#r-034). Kept for history.

**The router is an ISP-managed fiber ONT with firmware from 2022**
- **Asset**: the only internet-facing device; it hands out DHCP and DNS settings for the whole LAN
- **Threat**: an unpatched router vulnerability, or compromise of the ISP's remote management (TR-069), gives an attacker a foothold on the LAN
- **Score**: inherent L3 × I4 = 12, residual L2 × I4 = 8
- **Treatment**: accept. Firmware updates and TR-069 are under the ISP's control, not the owner's
- **Controls**: remote web access off, UPnP off, no port forwards, DMZ off (E-010); services are not internet-facing and admin UIs need MFA or SSH keys
- **Gaps**: admin UI is HTTP only; WPS and Wi-Fi security mode not visible to the user account; login page shows the device serial
- **Fix if needed**: ONT in bridge mode with an own router that the owner patches

### R-026
**Router admin login uses the ISP default password**
**Closed 2026-12-12** (E-192, B-100): the owner set a unique password generated in Vaultwarden and logged in again with the stored copy; it is given to the ISP technician only on a maintenance visit and rotated after
- **Asset**: router settings (DHCP, DNS handed to clients, port forwards, Wi-Fi)
- **Threat**: anyone on the LAN or Wi-Fi logs in with the default, then points clients' DNS elsewhere or opens ports
- **Score**: inherent L3 × I4 = 12, residual L2 × I4 = 8
- **Treatment**: accept (owner decision 2026-11-15). A changed password was lost to a truncated save and needed an ISP reset (E-011); the owner keeps the default afterwards
- **Controls**: admin UI only from the LAN; remote web access off and the router refuses it while the default password is set (E-010); Wi-Fi is password-protected; Tailscale and MFA-protected services don't depend on the router's settings
- **Fix if needed**: set a password no longer than the form accepts (type it, then check it logs in before saving it in Vaultwarden)
- **Update 2026-11-17**: the ISP replaced the router ([R-034](#r-034)); its admin password change is pending, so this risk now applies to the new device and stays at 8. The E-010 controls (remote web access off, default password refused from WAN) were the old device's and are not yet checked on the new one ([router-baseline.md](inventories/router-baseline.md)). Close this risk once the owner has set and tested a unique password
- **Update 2026-11-19 (on-site session)**: password change deferred (owner decision). The router is the ISP's CPE (R-034), and the last changed password ended in an ISP reset (E-011). Fix: the owner's own router (GL.iNet, B-25) with a unique password from Vaultwarden; then close this risk. Score unchanged (8), accepted until then

### R-027
**IoT devices share the flat LAN with pve, the guests and the router admin page**
- **Asset**: pve (8006, 22), guest services, router settings; the LAN as a whole
- **Threat**: a cheap IoT device is taken over (cloud/P2P service, old firmware, default login; the owner can't patch or audit them) and is used from inside the LAN: it logs in to the router with the default password (R-026), sniffs or ARP-spoofs the router's HTTP admin page, or attacks pve's SSH and web UI. ARP spoofing / MITM: household devices share one L2 segment with pve, the guests (vmbr0 bridges the physical NIC) and the router, so a taken-over device can claim a guest's or the router's IP and sit in the middle; every Caddy → backend leg except Authelia is plain HTTP on that segment (Vaultwarden, Immich, ezBookkeeping, Homepage, Grafana, Gatus, Pi-hole UI), so session cookies and photos could be read or changed. Owner device → Caddy is TLS and tailnet traffic is WireGuard, so those legs are safe
- **Weakness**: one flat /24, no VLANs or client isolation, no ARP protection; router default password over HTTP; Caddy → backends plain HTTP on the shared L2
- **Score**: inherent L3 × I4 = 12, residual L2 × I4 = 8
- **Likelihood**: IoT compromise in general is common (botnets scan for default logins), so the device itself being taken over is "possible". Using it to pivot into this homelab needs a targeted or LAN-aware bot; the most likely harm is a router DNS/DHCP change, not a pve takeover. So L3 without controls, L2 with them
- **Impact**: I4: router takeover redirects every client's DNS (phishing, LAN-wide outage); pve takeover is not counted at I5 because it also needs a TOTP or an SSH key
- **Treatment**: mitigate, then accept the rest
- **Controls**: pve GUI needs TOTP and SSH needs a key (E-001, E-002); apps have MFA or are behind Caddy; no port forwards or UPnP, so the devices can't be reached from the internet (E-010); Pi-hole is the LAN's DNS
- **Done (B-10)**: pve firewall drops 22/8006 from every LAN device and from CT 113; only the tailnet and monitoring (.16) get in (E-022); Tailscale policy lets only the owner's PCs reach pve (E-021). Score unchanged: the remaining likely path is the router (R-026)
- **Done (round 4)**: CTs 113–115 drop all inbound except what each service needs; Pi-hole's web UI only from Caddy, Caddy's admin port and Pi-hole's 443 no longer reachable from the LAN (E-025). SSH on the CTs stays open to the LAN (key-only). Score unchanged (router path)
- **Done (B-58, 2026-11-28)**: guest SSH only from CT 113 on all CTs and VM 120, and VM 120 drops all other host input (E-148). A LAN device can no longer reach any guest's SSH. Score unchanged (router path)
- **Gaps**: router admin page still reachable by every LAN device with the default password; the LAN clients E-017 could not identify are settled: every client on the router's list was matched on 2026-11-19 (E-079); ARP spoofing of the Caddy → backend HTTP legs (added 2026-11-17, B-17a). Score unchanged: still needs a LAN-aware, targeted attacker (L2), and the worst case stays I4 (app sessions, photos; Vaultwarden data is encrypted client-side and the master password is never sent)
- **Fix if needed**: put the IoT devices on the router's guest Wi-Fi with client isolation, if the ISP firmware offers it (check after the reset, E-011); or own router with an IoT VLAN: ONT in bridge mode with an own router ([R-034](#r-034) fix). Until then: B-20, an internal-only bridge for guests that need no LAN exposure (plan only)

### R-028
**An AI coding agent (Claude Code) proposes or runs a harmful change; admin credentials on two PCs, one off-site**
- **Asset**: every host and guest, the repo, the secrets in the vault; `/mnt/data1tb`
- **Threat**: the agent writes a wrong or destructive change (wipes a disk, opens a port, deletes a guest, leaks a secret into a commit) and it is applied; or it runs a command on a host itself. Since ADR-002 also: the off-site Fedora PC (shared Wi-Fi) is stolen or attacked while it holds an SSH key and tailnet access to pve
- **Weakness**: on both admin PCs the agent runs as the owner, with the owner's files and network, and the owner's SSH key is on disk. Access to hosts is limited by permission rules and key passphrases, not by isolation. `--check` and `tofu plan` need host and API access too. The Fedora PC has no interop wall and sits on an untrusted network
- **Score**: inherent L3 × I5 = 15; residual L1 × I5 = 5 (was 10 from E-050 until G1, G3 and G4 were closed and G2 accepted, E-054)
- **Likelihood**: agents make confident mistakes, and approving prompts can become routine. L1 because every real change still needs the owner to run it, no key is usable without its passphrase, and the E-050 gaps are closed or accepted (E-054)
- **Treatment**: mitigate; accept the rest (incl. G2 for secrets outside rbw)
- **Controls (both PCs)**:
  - Human in the loop: the agent only edits files, lints, runs `tofu plan` and `ansible-playbook --check --diff`; the owner reviews the diff and runs every real `tofu apply` and playbook (CLAUDE.md)
  - `.claude/settings.json` (in the repo, so the same on both): deny `ssh`, `scp`, `sftp`, reading `~/.ssh`, `tofu apply`, `tofu destroy`, reading tfvars/tfstate, reading the gh token (`~/.config/gh`, `gh auth token`), running `rbw`/`rbw-agent` or `scripts/rbw-*`, reading or editing `scripts/rbw-*`, reading rbw's config, cache, data and socket folders (E-069), `sudo`, `ssh-add`, `ssh-agent`; ask before `ansible-playbook`, `ansible`, `git push`, `gh pr merge`, `gh release`, `gh repo edit` and `gh api`; allow `ansible-lint` and `graphify` (E-092). Deny rules match the command prefix only, so they are a seatbelt, not a wall
  - CI on every push: gitleaks, `tofu validate`, tflint, checkov, ansible-lint ([security.yml](../.github/workflows/security.yml))
  - Conventional Commits, one item per commit, and the owner approves every commit message; no AI co-author line
  - Every SSH key has its own passphrase (the two PCs' keys no longer share one since 2026-11-19, E-074; ExpertBook key replaced 2026-11-20, old one removed from every host, E-085). pve root's `/etc/pve/priv/authorized_keys` is outside the repo: check it by fingerprint at every key change and no agent runs in the session; the only agent is the owner's one-command `ssh-agent bash -c '… scripts/rbw-ssh-add …'` (30 min, ADR-005)
  - One SSH key, one PVE token (`tofu@pve`, same least-privilege roles) and one Tailscale node per PC, so each PC can be revoked on its own (ADR-002)
  - No secret files: no tfvars; the vault password, pve sudo password, state passphrase and the PC's API token come from rbw per command (`scripts/rbw-*`, Vaultwarden account `ops` holding only the ten `homelab-*` items (three since ADR-013, for the USB copy), [runbook](runbooks/rbw.md)); typed (`--ask-vault-pass`, `-K`, `read -s`) as fallback; shell config holds only the non-secret item names `HOMELAB_RBW_TOKEN_ITEM` and `HOMELAB_RBW_SSH_ITEM`
  - rbw: pinentry-curses (master password typed in the terminal, never the clipboard), `lock_timeout` 300 s. The owner unlocks only while the agent is idle (no Claude Code task running) and every documented command ends with `rbw lock`. This is the control for the socket gap: while unlocked, any process of the owner's user (the agent included) can ask rbw-agent's socket for these five secrets, and the deny rules only match command names. rbw keeps an encrypted copy of the `ops` vault on each PC (Argon2id KDF, LUKS while off); each PC can therefore read the other's PVE token, which grants nothing more (same roles) but blurs which PC used it; revoking one stays per PC
  - 2026-11-20 ([ADR-005](decisions/ADR-005-ssh-and-pve-sudo-from-rbw.md)): each PC's SSH key passphrase (`homelab-ssh-*`, `scripts/rbw-ssh-add`) and pve sudo for one-off commands (`scripts/rbw-pve-sudo`) also come from rbw, so `ops` holds seven items and only the rbw master is typed in normal work; the concentration this adds is R-038
  - Secrets only in ansible-vault and the encrypted state; `/mnt/data1tb` and `protection` on VM 120 guard the worst cases
  - Claude GitHub App installations restricted to selected repositories (`ixphat/homelab-iac`, `ixphat/claude-memory`), none with all-repository access; reviewed quarterly in [inventory.md](inventories/asset-inventory.md#github-third-party-access-review) 5.3 (E-137)
- **Controls (ExpertBook)**: BitLocker on C: (XTS-AES 128, TPM + recovery password, whole drive); Windows sign-in is Windows Hello only (face, fingerprint, TPM-bound PIN), the Microsoft account password a 4-word passphrase with two-step verification; WSL sudo password changed (E-071). The agent runs in Fedora WSL with Windows interop off (`/etc/wsl.conf`), so it can't start `ssh.exe`, `tofu.exe` or `wsl.exe` to get around the deny rules (E-026); sudo needs phat's password (E-057), so the agent can't become root to change that; Windows ssh-agent service disabled (E-019)
- **Controls (Fedora PC, off-site)**: LUKS2 on / and /home, swap in zram only; DMS lock after 15 min and before suspend; Tailscale key expiry on, no Tailscale SSH; gcr-ssh-agent and ssh-agent units disabled (E-048, E-050). Other AI agents removed: Codex deleted, VS Code's Copilot shim removed and its AI features off (E-049)
- **Gaps** (E-050): ~~G1~~ fixed 2026-11-17 (Wi-Fi in zone `public`, LLMNR off, E-054); G2 DMS clipboard history keeps copied secrets (Bitwarden does not set the password-manager hint, E-054): **mitigated for the seven rbw items** (never copied since E-069; SSH items E-087), **accepted** for any other copy, history cleared at each login, PC shut down when unattended, LUKS while off, agent Read denied on `~/.cache/dms`; G3 the deny rules missed `tofu -chdir=terraform apply` and ad-hoc `ansible` (added to `.claude/settings.json` 2026-11-17, with `ssh-agent`/`ssh-add` denied); ~~G4~~ known 2026-11-17: passphrase only, no TPM2/FIDO2 token (E-054); since 2026-11-18 a 6-word passphrase, no longer the login password (E-070; Vaultwarden + paper key sheet section C). ~~G5~~ the ExpertBook WSL had password-free sudo (`/etc/sudoers.d/wsluser`), so the agent could become root and undo the interop wall; removed 2026-11-17, `sudo` denied for the agent (E-057). Also: approval fatigue
- **Watch**: while the owner's one-command ssh-agent runs (at most 30 min), its socket in /tmp is reachable by any process of the owner's user, and the same holds for rbw's socket while unlocked: don't run either while the AI agent is working. Any `tofu apply` starts from a clean, up-to-date `main` and ends with the state committed and pushed (ADR-002)
- **Note 2026-11-27** (E-136, B-51): two Claude GitHub App installations on the owner's account have all-repository access: another path for an AI agent to reach the IaC repo, outside `.claude/settings.json`. Restricting them to selected repositories is the owner's later choice; scores unchanged
  - 2026-11-27 (E-137): both installations now restricted to selected repositories (`ixphat/homelab-iac`, `ixphat/claude-memory`); none has all-repository access
- **Update 2026-11-27** (audit part 12, F-05, F-08, E-144): `.claude/settings.json` now also denies `scripts/usb-offline-copy.sh` (it reads five `ops` items), `restic`, `cryptsetup` and `mount`, so the agent can't run the USB copy or open the drive. The three ADR-013 items (`homelab-b2-readonly`, `homelab-restic-b2`, `homelab-restic-usb`) are used only on the ExpertBook but rbw syncs the whole `ops` account, so the Fedora PC's rbw holds them too: either PC's unlocked rbw can read the B2 and USB backups, not delete them (read-only key, drive unplugged). No rating change
- **Update 2026-11-28** (B-56, E-147): `.claude/settings.json` also denies `scripts/b2-keys.sh`, which takes a typed B2 master key; the owner runs it
- **Update 2026-11-28** (audit part 26, F-03 to F-05, E-153): control: a PreToolUse hook (`.claude/hooks/guard-bash.py`, E-151, hardened E-153, `onFailure: block`) checks every agent Bash command behind the deny rules: blocked programs also through wrappers, full paths, `bash -c`, `find -exec` and `source`; `sshpass`, `rsync`, `git -c core.sshCommand` and ad-hoc Ansible (`ansible`, `ansible-console`, `ansible-pull`, `python -m ansible`) are owner-only; fixture cases run in CI. Scope: accidental forms only. Accepted limits: deliberate evasion (quote splitting, `eval` of built strings, base64, variable indirection) passes it. The real barrier stays the owner-only ssh-agent, the key passphrase and the owner's rbw unlock. Before F-04 the agent ran ad-hoc `ansible` 6 times on the controller, owner-approved, no host contacted (ITGC-CM-01 observation CM-01-O1). No rating change
- **Update 2026-11-28** (audit part 28, A-02, E-154): the controls line above overstated the gh token deny: only `gh auth token` was denied for Bash and `~/.config/gh` only for the Read tool, so `gh auth status -t` / `--show-token` printed the token (`repo` + `workflow` scope; no branch protection, R-039). Fixed: the hook and settings now deny `gh auth` with `token`, `-t`, `--show-token` or `git-credential`, `git credential`, and Bash access to `~/.config/gh`, rbw's folders and `*.tfvars` (93 fixture cases, CI). Same accepted limit as above (aliases, `GH_CONFIG_DIR`, deliberate evasion). ITGC-AM-07 re-rated ([access management](audit/itgc-access-management-2026-11.md) section 10). No rating change

## Risk acceptance

I, Phat, owner of this homelab and of every risk above, have reviewed this register on 2026-11-15. I accept the residual risks as listed, given the controls and planned fixes stated. I will review the register by 2027-02-15, and earlier when a change touches an affected asset.

Signed: Phat (owner), 2026-11-15

### R-029
**Tailscale on pve is the only remote admin path**
- **Asset**: pve GUI, API and SSH; the ability to administer the homelab
- **Threat**: (a) the Tailscale account or control plane is compromised and adds a device or changes the policy, reaching pve 22/443/8006; (b) a tailscaled bug on the hypervisor; (c) Tailscale is down or broken on pve, so pve can't be administered remotely
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Treatment**: mitigate, accept the rest
- **Controls**: reaching pve still needs the TOTP (GUI) or the SSH key with passphrase (E-019); Tailscale login is GitHub with 2FA (E-006, E-007); policy with built-in tests, reviewed copy in [tailscale-policy.hujson](tailscale-policy.hujson); Funnel off and not grantable (no `nodeAttrs`), asserted by roles/tailscale (E-023); pve is a tagged node, not tied to a user; monitoring and backups don't depend on Tailscale (LAN, .16); physical console: `pve-firewall stop`
- **Gaps**: the policy in the console can drift from the repo copy; a bad Tailscale release now arrives automatically (no reboot, console recovery still works)
- **Fix if needed**: Tailnet Lock (a new device needs a signature from a trusted one)
- **Done 2026-11-15**: unattended-upgrades on pve and CT 113 also take the Tailscale repo (`origin=Tailscale,site=pkgs.tailscale.com`, roles/tailscale), Automatic-Reboot stays false. Verified in CT 113: Release file has `Origin: Tailscale`, `unattended-upgrade --dry-run --debug` lists the pattern in Allowed origins

### R-030
**A critical secret has only one working copy, or an untested one**
- **Asset**: Ansible vault password, OpenTofu state passphrase, SSH key passphrases, Vaultwarden master password and 2FA recovery code, Proxmox TOTP recovery keys, Ente, GitHub and Cloudflare recovery codes, Authelia second factor (passkey; TOTP as backup)
- **Threat**: the only working copy is lost (distro removed, PC lost, Vaultwarden down) or the backup copy is wrong; the secret can't be recovered and what it protects must be rebuilt or is lost
- **Weakness**: a copy that was written down but never tested looks like a control without being one; secrets typed into a shell can differ from what was noted (`$`, `!` expansion)
- **Score**: inherent L4 × I5 = 20 (it happened: [INC-001](incidents/INC-001-vault-password-loss.md)), residual L1 × I5 = 5
- **Treatment**: mitigate; accept the rest
- **Controls**:
  - Every critical secret in Vaultwarden and on paper (key sheet, sections A–D, [backup policy](policies/backup-policy.md#secrets-recovery-test)); Vaultwarden master password and 2FA recovery code on paper only (they can't be read from inside Vaultwarden when locked out)
  - Quarterly [secrets recovery test](policies/backup-policy.md#secrets-recovery-test): both copies found, tested where safe, result logged; baseline for the vault password 2026-11-16 (both copies OK)
  - Authelia passkey is stored in Vaultwarden, so it syncs to every device with Vaultwarden and is in its backups; it is not tied to one device. If Vaultwarden is down: Authelia TOTP (seed in Ente Auth, a separate app), then break-glass (`authelia_forward_auth=false`, Grafana local `admin`)
  - CLAUDE.md rule: secrets generated in Vaultwarden, never with echo/printf in a shell; stored copy tested at once; vault password from rbw (`scripts/rbw-vault-pass`, E-069), `--ask-vault-pass` as fallback; no password file
- **Gaps**: single-use codes (TOTP, 2FA, recovery codes) can only be checked for presence, not tested; paper and VM 120 can be lost in the same event [redacted for publication, risk and score unchanged]; the Vaultwarden app backups also sit on the off-site Fedora PC (E-120), but they open only with a master password kept on paper ([R-009](#r-009)); a secret rotated between tests is only as good as the "test at once" habit
- **Update 2026-12-22** (ADR-027 A7): Authelia's TOTP is off, so it is no longer the fallback when Vaultwarden is down. In its place: the second passkey (Windows Hello on the ExpertBook), the offline copy of the vault in the Bitwarden clients, then the "Passkeys lost" steps in [incident-response.md](incident-response.md), which turn TOTP back on. The TOTP seed stays in Ente Auth for that
- **Update 2026-12-23** (ADR-027 A11): the "Passkeys lost" steps no longer turn TOTP on. They need the Authelia password, which is on paper too (owner-reported), and root on CT 118 for a one-time code. Tried on CT 118 the same day with the password typed from paper and a virtual passkey (E-223). Score unchanged

### R-031
**Gatus binary is built from source on the admin PC (no upstream package or release binary)**
- **Asset**: CT 117 (status page) and, through it, a foothold on the LAN; the status page's honesty
- **Threat**: a compromised Gatus tag, Go toolchain or Go module ends up in the binary; or the binary is swapped on the ExpertBook between build and deploy (the AI agent runs as the same user, [R-028](#r-028))
- **Weakness**: Gatus publishes only a Docker image, so the binary is built locally (`scripts/build-gatus.sh`); nobody else rebuilds it yet
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3. I3: Gatus holds no secrets and sends no alerts, but it runs on the LAN and could probe it
- **Treatment**: mitigate; accept the rest, with a planned fix
- **Controls**:
  - Pins in one place (`roles/gatus/defaults`): tag `gatus_version` + its commit `gatus_commit` (the build fails if the tag moved), Go version + go.dev's SHA-256 (checked before unpacking), `GOTOOLCHAIN=local`
  - Modules checked against `go.sum` and the public Go checksum database; `-mod=readonly`
  - Reproducible build (`CGO_ENABLED=0`, `-trimpath`, empty build ID): the owner builds it twice and both hashes must match; the hash is committed as `gatus_sha256`
  - Ansible refuses to deploy a binary whose SHA-256 differs; `tasks/health.yml` re-checks the deployed binary (drift) on every update.yml run
  - The owner, not the agent, runs the build (R-028); `build/` is gitignored, only the hash is in git
  - Runtime: own unprivileged CT, `gatus` system user, systemd sandbox (no capabilities, read-only system, `NoNewPrivileges`), ping allowed for its group only, nftables lets only Caddy reach port 8080
- **Gaps**: both builds run on the same PC with the same module cache, so a poisoned cache or toolchain would give matching hashes
- **Planned fix**: CI job that rebuilds from the same pins on a clean GitHub runner and fails if the SHA-256 differs from `gatus_sha256` (same idea as [R-004](#r-004)); backlog B-12

### R-032
**Router IPv6 router advertisements give LAN clients the ISP's DNS, and LAN hosts get publicly routable IPv6 addresses**
- **Asset**: DNS filtering on the owner's devices; every LAN host with a global IPv6 address (PCs, the CTs and VM 120)
- **Threat**: (a) LAN clients use the ISP's IPv6 resolvers from the RA (E-045, E-047); (b) a host with a global IPv6 address is reached directly from the internet if the router does not drop unsolicited inbound IPv6 (no NAT on IPv6, CGNAT only protects IPv4)
- **Weakness**: the router keeps sending RAs (prefix delegated by the ISP and changed on reboot, RDNSS = ISP) and cannot turn them off or edit the WAN (E-051); its IPv6 firewall behaviour is undocumented; guests have no IPv6 setting in OpenTofu, so every guest takes SLAAC addresses (E-046: 6–7 global addresses each); VM 120 has no host input filter (since B-16 it has no IPv6 at all, E-060); the router's inbound IPv6 filtering is untested: no IPv6-capable outside network was available (E-059)
- **Score**: inherent L4 × I4 = 16, residual L2 × I3 = 6 (was L3 × I3 = 9 until B-16, done 2026-11-17)
- **Likelihood**: (a) is certain for household devices and accepted; (b) needs the router to pass inbound IPv6 and a listening service the host firewall allows; after B-16 no LAN server has such a service, so L2
- **Impact**: I3 with controls. (a) Since [ADR-001](decisions/ADR-001-pihole-tailscale-dns.md) Pi-hole serves only the owner's devices, through Tailscale DNS with override on, so the RA's DNS does not reach them; the household is out of scope for filtering (router DHCP DNS 1.1.1.1/1.0.0.1). (b) Checked on the hosts (E-046): CT firewalls are `table inet` with default drop and IPv4-only allow rules, so only ICMP and Tailscale UDP 41641 are open over IPv6; Docker publishes ports on the IPv4 address only; pve has no global IPv6 and its firewall `policy_in: DROP` covers IPv6; Windows Firewall on (E-009). VM 120's SSH and LLMNR were unfiltered over IPv6 (E-046, E-059) until B-16 removed its IPv6 addresses and turned LLMNR off (E-060)
- **Treatment**: (a) accept for the household, mitigate for the owner's devices (ADR-001, B-14); (b) mitigated (B-16 done, E-060)
- **Controls**: router firewall on (E-043); DHCPv6 off; host firewalls above; services need MFA or keys; owner devices resolve through Pi-hole over the tailnet (E-052, B-14)
- **Fix done**: B-16, roles/docker drop-in for netplan's `10-netplan-eth0.network` (`IPv6AcceptRA=no`, `LinkLocalAddressing=no`, `LLMNR=no`) plus resolved `LLMNR=no` (E-060). Left: test the router's inbound IPv6 filtering from an IPv6-capable outside network when one is available. CTs need no change: their `inet` default drop already covers IPv6. Not roles/firewall on VM 120: its `flush ruleset` would wipe Docker's rules
- **History**: a ULA-only LAN (router Static prefix + Pi-hole ULA as IPv6 DNS) was planned on 2026-11-17 and dropped for ADR-001 before any change

### R-033
**Closed 2026-11-19**: both clients identified as the owner's iPad and iPhone and moved to .55 and .61; the router's client list shows nothing else in .11–.49 (E-079). Kept for history.

**DHCP clients keep addresses inside the static range .11–.49**
- **Asset**: service IPs .11–.49 (a future guest, or a guest that is down)
- **Threat**: an IP conflict when a new guest is created at that address, or a client takes a service IP while its guest is stopped; DNS and Caddy then point at the wrong device
- **Weakness**: the old router's pool was .33–.254; two Wi-Fi clients with randomized MACs kept .35 and .41 after the swap (E-044)
- **Score**: inherent L3 × I2 = 6, residual L2 × I2 = 4
- **Treatment**: accept; fix is cheap (B-15)
- **Controls**: pool now .50–.99, lease 1 day (E-043), so the leases should not be renewed; no guest uses .35 or .41 today; the quarterly lease check in [inventory.md](inventories/asset-inventory.md)
- **Fix**: rejoin Wi-Fi on those devices, or add reservations in .50+; confirm on the next lease list

### R-034
**The new router is ISP-managed CPE the owner can't fully control**
- **Asset**: the only internet-facing device; DHCP, DNS and firewall for the whole LAN
- **Threat**: an unpatched router vulnerability, a bad ISP push (settings reset, new firmware), or compromise of the ISP's remote management (TR-069/ACS) gives an attacker a foothold on the LAN or undoes the baseline
- **Weakness**: the admin account the ISP hands out exposes no remote-management or WAN settings (E-042, E-051), the CPE is managed by the ISP over TR-069/ACS; firmware updates only from the ISP; WPS not exposed in the UI, so neither checkable nor controllable; IPv6 RA options limited (R-032)
- **Score**: inherent L3 × I4 = 12, residual L2 × I4 = 8
- **Treatment**: accept (owner decision 2026-11-17); firmware, TR-069, remote management and WPS are the ISP's
- **Controls**: CGNAT: no public IPv4, so unsolicited inbound IPv4 can't reach the router or the LAN; firewall on with DoS protection, UPnP off, no port forwards, DMZ and DDNS off (E-043); services are not internet-facing, remote access only via Tailscale; quarterly re-check against [router-baseline.md](inventories/router-baseline.md) catches an ISP reset. These compensate for the settings the owner can't see or change
- **Gaps**: admin password pending (R-026); user remote management not visible to this account, so not checkable (accepted); IPv6 inbound filtering untested (R-032, E-059)
- **Fix if needed**: ONT in bridge mode with an own router the owner patches (also gives VLANs for R-027)

### R-035
**Logs live on the host they monitor (central Loki runs on the same pve, ADR-004, E-073)**
- **Asset**: audit logs of every host and guest (logins, sudo, PVE tasks, Authelia, Caddy access)
- **Threat**: an attacker with root on pve or on CT 116 deletes or changes the central logs to hide what they did; a compromised guest pushes fake lines labelled as another host, or floods Loki
- **Weakness**: Loki (CT 116) and every log source run on the one pve host, and the nightly vzdump copy sits on the same machine (sdb). Loki is single-tenant and can't tell senders apart; only the CT 116 firewall limits who may push, and its allowed .13 (CT 113, the Tailscale subnet router) is also the source address of every tailnet client (R-006), so any owner device on the tailnet can push too
- **Score**: inherent L2 × I3 = 6, residual L2 × I3 = 6
- **Treatment**: accept (single-operator homelab). Still a gain over today: a compromised guest can no longer erase what it has already shipped
- **Controls**: built in B-23 stage 1 (E-073): TLS to Loki with a pinned self-signed cert (plain HTTP refused), 3100 open only to pve and the guests (.42, .13–.15, .17, .18, .20), gRPC on 127.0.0.1, 30-day retention; pve admin only via the tailnet (B-10). With stage 2: Alloy runs without root
- **Fix if needed**: off-box copy, e.g. a nightly LogQL export of the auth streams into the Syncthing `backups` folder (reaches the home PCs), or an off-site log service if sending auth logs to a SaaS becomes acceptable
- **Update 2026-11-28** (audit part 28, A-01, E-154): the Treatment line ("a compromised guest can no longer erase what it has already shipped") was wrong: with `auth_enabled: false`, `retention_enabled: true` and no `deletion_mode`, Loki 3.7's default `filter-and-delete` let every sender on 3100 (pve, the guests, .13 = every tailnet client) file delete requests. Fixed: `limits_config.deletion_mode: disabled` in `roles/monitoring/templates/loki.yml.j2` (delete API answers 403; retention still runs). Residual: every sender can still **read** all logs (query API on the same port); follow-up mTLS, or limiting .16:3100 to push only, tracked in B-66. No rating change
- **Update 2026-12-05** (B-66 item 5, E-170, owner decision option A): .16:3100 is now Alloy's push-only relay (`loki.source.api`, same pinned cert, `use_incoming_timestamp = true` so sender timestamps stay), Loki listens on 127.0.0.1:3100 only; Grafana, the probe and the health check read on loopback. Senders can no longer read or delete logs; mTLS was rejected because every sender would still read. `roles/alloy` proves it on every real run (test push lands in Loki, `/loki/api/v1/labels` on .16:3100 answers 404/405); a local run of the relay (Alloy 1.21.3) gave 204 for a push, 200 for `/ready` and 404 for query, query_range, labels and delete. **Residual, unchanged**: any sender can still push lines labelled as another host (Loki is single-tenant, the relay keeps the incoming labels), and root on CT 116 or pve can still change the logs. Live after the owner's services.yml run. No rating change
- **Update 2026-12-27** ([Hermes audit](audit/security-hermes-2026-12-26.md) HS-3, E-242): "floods Loki" above can also mean a full disk on CT 116, because Loki has no size cap; that stops logs and alerts for the whole lab, and `RootDiskFull` normally warns first. Hermes's two log streams now have a limit (ADR-028 A28). No rating change

### R-036
**pve can need hands-on recovery that remote access can't give**
- **Asset**: availability of every service (photos, password vault, DNS for the owner's devices)
- **Threat**: after a power cut, an update reboot or a hardware fault, pve doesn't get back to the OS (POST stop, memory, disk); services stay down until someone acts at the machine
- **Weakness**: one physical host; remote admin goes through pve's own Tailscale, which needs the OS running (R-029); no remote power or console. Seen in [INC-003](incidents/INC-003-pve-post-failure-ram.md): a POST stop that could only be fixed at the machine
- **Score**: inherent L3 × I3 = 9, residual L2 × I3 = 6. The household is not affected (router DNS, ADR-001) and data is not at risk, so impact stays moderate even for several days
- **Treatment**: mitigate, then accept
- **Controls**: AC Recovery = Power On, POST continues on warnings, new CMOS battery, power-cut test passed (E-077, E-078); RAM layout that passes POST, also without monitor and keyboard (E-081, E-082); PVE upgrades with a reboot only on site (B-18 runbook); Gatus, Alertmanager and the healthchecks.io dead man's switch tell the owner within minutes; DNS break-glass for the owner's devices (ADR-001)
- **Gaps**: the [on-site card](runbooks/on-site-card.md) covers only power-cycling and reporting; written 2026-11-19, walked through 2026-11-20 (E-084)
- **Fix if needed**: later remote power or console (e.g. Intel AMT, if this board has it), weighed against its own attack surface

### R-037
**Shared password pattern across the owner's online accounts**
- **Asset**: the owner's online accounts: the Vaultwarden master and `ops` accounts, e-mail, GitHub (also the Tailscale and Cloudflare sign-in), Cloudflare (DNS and the DNS-01 token), healthchecks.io, Discord
- **Threat**: one site's password leaks (breach, phishing); the attacker guesses the others from the pattern and takes over e-mail (password resets), the password vault or the tailnet
- **Weakness**: several passwords were a shared component plus the site name, so one known password gave away the rest (the same pattern as the old Windows password, E-071)
- **Score**: inherent L4 × I5 = 20; residual L1 × I4 = 4: every account in scope now has a unique generated password and 2FA; impact stays major because e-mail resets other accounts
- **Treatment**: mitigate (rotate to unique generated passwords or passphrases from Vaultwarden, review 2FA, sessions and recovery codes), then accept
- **Controls** (E-083): new passphrases on the Vaultwarden master and `ops` accounts (on paper, tested); primary and secondary e-mail and GitHub rotated with 2FA and new recovery codes; Cloudflare and Discord already had unique passwords, reviewed with 2FA and new backup codes; healthchecks.io with 2FA; recovery codes only on paper sheet D
- **Gaps**: none in scope. The owner's other e-mail accounts already had unique generated passwords with 2FA and are not used by the homelab (owner-stated, out of scope)
- **Fix if needed**: any new account gets a Vaultwarden-generated password from the start

### R-038
**SSH key passphrase and pve sudo in rbw: one master password guards two factors**
- **Asset**: admin access to every host (each PC's SSH key, phat's sudo on pve) and the other `ops` secrets (vault password, state passphrase, PVE tokens)
- **Threat**: an admin PC is stolen, or the rbw master password is phished, shoulder-surfed or guessed; with the PC's disk the attacker opens rbw's local copy and gets the key's passphrase and pve sudo with it
- **Weakness**: since [ADR-005](decisions/ADR-005-ssh-and-pve-sudo-from-rbw.md) the key file (something you have) and its passphrase sit behind the same rbw master password; before, the passphrase was only in the owner's head and on paper. Vaultwarden's login 2FA does not protect the local encrypted copy, only new logins
- **Score**: inherent L2 × I5 = 10; residual L1 × I5 = 5. Impact stays severe (admin on every host); likelihood is low because both PCs are encrypted at rest and the master is long and unique
- **Treatment**: mitigate, then accept
- **Controls**: strong unique master on the `ops` account with 2FA on Vaultwarden login (E-083); rbw's local copy uses Argon2id and sits on LUKS (Fedora PC) or BitLocker (ExpertBook) while off; `lock_timeout` 300 s and `rbw lock` at the end of every command; the key lives in a one-command ssh-agent for at most 30 min; SSH passphrases also on paper section C; admin-PC sudo stays typed (E-057); each PC has its own key, token and Tailscale node, so a lost PC is revoked on its own ([incident response](incident-response.md): remove its key, then rotate every `ops` item)
- **Gaps**: a running, unlocked PC taken while rbw is unlocked gives everything at once; the window is short (300 s) and the PCs lock on idle
- **Fix if needed**: FIDO2 hardware keys (B-22) take the SSH factor out of rbw
- **Update 2026-12-22** (ADR-027, E-220): CT 121 holds a third copy, user `phat`'s own SSH key and an rbw cache, on a disk that is not encrypted (R-043). Whoever takes the server's disk or gets root there has both files, and only the `ops` master password, long, unique and hashed with Argon2id, protects them. That disk already held the `ops` items inside Vaultwarden's database. Score kept at L1 × I5 = 5, confirmed by the owner in chat with this update

### R-039
**main takes any push without review; CI runs only after push** (until 2026-12-22: "main has no branch protection; CI runs only after push")
- **Asset**: the repo (all config, the encrypted tofu state, the evidence log) and every host it configures
- **Threat**: a wrong or harmful commit lands on main unreviewed and is applied from the other admin PC after `git pull`; or a force push rewrites history, including a `terraform.tfstate` commit (a stolen GitHub session or token on an admin PC, or a mistake)
- **Weakness**: every commit goes straight to main; gitleaks, lint and scans run only after the push; no rule blocks force pushes or branch deletion. Branch protection and rulesets are not available to a private repo on GitHub's free plan (API answer 403 "Upgrade to GitHub Pro or make this repository public", checked 2026-11-20)
- **Score**: inherent L2 × I3 = 6, residual L2 × I3 = 6. Impact I3: nothing is applied automatically; every change still passes the owner's `--check --diff` or `tofu plan` before a real run
- **Treatment**: accept (owner, 2026-11-21)
- **Controls**: single owner and only committer; the agent shows each commit message and pushes only on "OK push, wait for ci", then watches the run until green; CI on every push (gitleaks over the full history, tofu fmt/validate/tflint, checkov, ansible-lint, render tests); GitHub login with passkey + TOTP (E-007); apply only from a clean, up-to-date main with `git pull --ff-only`, which refuses rewritten history on the other PC; each PC holds a full clone, so a force push can be undone from it
- **Gaps**: a red CI run is seen only after the commit is on main; nothing stops a force push on GitHub itself
- **Fix if needed**: GitHub Pro (rulesets: block force push and deletion, require the `security` checks via pull requests), or a pre-push hook that runs the same linters locally
- **Update 2026-12-22** (E-219): the repo is public, so rulesets are available. The ruleset `main` (active, empty bypass list, the owner included) blocks force pushes and deletion of `main`, so that part of *Threat*, *Weakness* and *Gaps* is closed for a stolen token. Whoever holds an admin session could still remove the ruleset. Unchanged: every commit goes straight to `main`, no pull request or status check is required, and a red run is seen only afterwards. Score unchanged; the owner re-rates (addendum 2026-12-22)

### R-040
**ezbookkeeping 2.1.1 ships Go 1.27.1 and x/net v0.59.0 with GO-2026-6612 (critical), fixed in 2.2.0**
**Closed 2026-12-04** (E-163): ezBookkeeping 2.2.0 runs on VM 120 since 2026-12-01 00:07 (the pulled image digest equals the pinned 2.2.0 digest). History below
- **Asset**: ezBookkeeping (finances) on VM 120
- **Threat**: the HTTP/2 server flow-control bug in Go is used against the app (resource exhaustion or worse)
- **Weakness**: the fix needs Go 1.27.2 / x/net 0.60.0 in a new upstream build; 2.1.1 is the newest release and its tag is unchanged; the reachable-critical SLA (7 days, due 2026-11-28) can't be met ([triage](vuln-triage/2026-11-21.md))
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3
- **Treatment**: accept as a vulnerability exception (owner, 2026-11-21), **expires 2026-12-21**
- **Controls**: only Caddy reaches :8082 (DOCKER-USER); Caddy speaks plain HTTP/1.1 to it, so HTTP/2 is never negotiated; login via Authelia OIDC
- **Exit**: bump to the first ezBookkeeping release built with the fix; or re-triage at the December monthly check
- **Update 2026-11-30** (E-162, PR #2): fixed in ezBookkeeping 2.2.0 (CI image scan of the pinned 2.2.0 digest: no GO-2026-6612); its ignore.md row is removed. Closes when 2.2.0 runs on VM 120; closure confirmed after the owner's services.yml `--limit docker` run

### R-041
**immich-server v3.4.3 (was v3.4.2) ships libopenexr 3.1.13-2 with CVE-2026-42216/42217 (critical), fixed in Debian but not in an Immich image**
- **Asset**: both Immich instances (family and camellia photos) on VM 120
- **Threat**: a crafted EXR file, when decoded for thumbnails, runs code in the immich-server container
- **Weakness**: the fix (3.2.12-1~deb13u1) needs an upstream image rebuild; v3.4.3 still has 3.1.13-2; SLA due 2026-11-28 can't be met ([triage](vuln-triage/2026-11-21.md))
- **Score**: inherent L2 × I4 = 8, residual L1 × I4 = 4
- **Controls**: uploads need an Immich login (Authelia OIDC + 2FA, single user); only Caddy reaches 2283/2284; the container runs as uid 1101/1102 (not root), no docker.sock
- **Treatment**: accept as a vulnerability exception (owner, 2026-11-21), **expires 2026-12-21**
- **Exit**: bump to the first Immich release whose image has the fixed libopenexr; or re-triage at the December monthly check
- **Update 2026-11-30** (E-162, PR #2, owner decision): exception extended to immich-server v3.4.2, same CVEs, same expiry 2026-12-21. Verified read-only: grype 0.122.1 (CI's pinned release) on the pinned v3.4.2 index digest (`fc880c1bf665…`) finds `libopenexr-3-1-30` 3.1.13-2, the same version as v3.4.1, with CVE-2026-42216/42217, fix 3.2.12-1~deb13u1
- **Update 2026-12-11** (B-96, [triage](vuln-triage/2026-12-11.md)): December re-triage: v3.4.2 is still the newest Immich release and its tag still points at `fc880c1bf665…`, so the fix has not reached an image. Extended to **2027-02-15** (quarterly review), same controls and score; **signed** by the owner (addendum at the end)
- **Update 2026-12-23** (PR #11, owner decision): exception moved to immich-server v3.4.3, same CVEs, same expiry. Grype 0.122.1 on the pinned v3.4.3 digest (`28d427a66d98…`) still finds `libopenexr-3-1-30` 3.1.13-2

### R-042
**syncthing 2.1.7 image has brotli-libs CVE-2026-111497 (CISA KEV) and curl/libcurl criticals, fixed in Alpine but not in a Syncthing image**
**Closed 2026-12-11** (E-186): syncthing 2.2.0 runs on VM 120 since the owner's `update.yml --limit docker` run of 2026-12-11 between 11:20 and 11:37 +07 (compose pins the 2.2.0 digest `49a99e4b6c13…` and the registry tag still resolves to it; health check passed; deployed before ADR-009's 3-day release age, see E-186). History below
- **Asset**: Syncthing on VM 120 (camellia read-only, app backups to the PCs)
- **Threat**: a known-exploited brotli bug or a curl bug is triggered in the container
- **Weakness**: fixes (brotli 1.2.1-r0, curl 8.23.0-r0) need an upstream rebuild; 2.1.7 is the newest release and its tag is unchanged; SLA due 2026-11-28 can't be met ([triage](vuln-triage/2026-11-21.md))
- **Score**: inherent L2 × I2 = 4, residual L1 × I2 = 2
- **Controls**: `/bin/syncthing` is statically linked and does not load brotli or libcurl; curl only runs in the compose healthcheck against `127.0.0.1:8384` (Syncthing's own GUI); port 22000 (Syncthing protocol over TLS) is the only LAN-reachable one
- **Treatment**: accept as a vulnerability exception (owner, 2026-11-21), **expires 2026-12-21**
- **Exit**: bump to the first Syncthing image with the fixed Alpine packages; or re-triage at the December monthly check
- **Update 2026-12-11** (B-96, [triage](vuln-triage/2026-12-11.md)): exit met in the repo: syncthing 2.2.0 (`49a99e4b6c13…`, released 2026-12-08, has a security fix of its own) is pinned; grype 0.122.1 finds no fixable Critical or High in it, so its `ignore.md` rows are removed. The exception closes when 2.2.0 runs on VM 120, which must be before 2026-12-21

### R-043
**Server disks are not encrypted at rest**
- **Asset**: pve's system disk (local-lvm: VM 120 with the Vaultwarden DB and `rsa_key.pem`, ezBookkeeping, Immich Postgres; every CT incl. the Authelia DB and rendered secrets) and `/mnt/data1tb` (both photo libraries, every vzdump) ([data-inventory.md](inventories/data-inventory.md))
- **Threat**: pve or one of its disks is stolen, or a disk leaves the house without being wiped; photos, finances and host secrets are read offline
- **Weakness**: no LUKS on either disk; `/mnt/data1tb` is plain ext4 (`ansible/host.yml:139-149`)
- **Score**: inherent L2 × I4 = 8, residual L2 × I4 = 8
- **Controls**: Vaultwarden items are encrypted client-side with each master password, so a stolen DB does not reveal passwords (`rsa_key.pem` rotation steps in R-017); the off-site copy is restic-encrypted and its key is not stored at the destination (ADR-006, B-29); physical access is home-only; a disk that leaves is wiped first ([data-disposal.md](policies/data-disposal.md)); host secrets can be rotated from ansible-vault
- **Out of scope**: encrypting `/mnt/data1tb` would require reformatting it, which the "never format or wipe /mnt/data1tb" rule forbids. LUKS is possible only on a future new disk, as a planned migration with its own approval (data-disposal.md, hard rule)
- **Treatment**: accept (owner, 2026-11-21). **Review 2027-11-21**, or earlier if pve moves or a disk is replaced
- **Update 2027-01-02** ([ADR-036](decisions/ADR-036-fihnancee-on-vm-120.md)): the finance data of fihnancee is on these disks too: the database, its settings file with the login secret, 14 days of plain dumps, and the nightly images of VM 120. Score unchanged

### R-044
**Immich's PostgreSQL 14 is past end of life (exception, B-35)**
- **Asset**: both Immich databases (faces, places, metadata, accounts) on VM 120
- **Threat**: a PostgreSQL 14 vulnerability found after 2026-11-12 gets no fix and is used against the database
- **Weakness**: `ghcr.io/immich-app/postgres:14-vectorchord…` (`ansible/roles/immich/defaults/main.yml:5`); upstream Immich v3.4.2 still ships 14; a major-version move needs a migration (B-35). Found by the EOL check (`scripts/software-inventory.py --eol`)
- **Score**: inherent L2 × I4 = 8, residual L1 × I4 = 4
- **Controls**: internal only: the `database` service publishes no port (`ansible/roles/immich/templates/compose.yml.j2:42-54`; the only `ports:` in the file is immich-server's, `:16`), so only the containers of the same compose project reach it; VM 120's DOCKER-USER lets only Caddy reach published ports; the DB password is in ansible-vault; nightly Immich dumps + vzdump; `--data-checksums`
- **Treatment**: accept as an exception (owner, 2026-11-21), **expires 2027-02-21 or when B-35 closes, whichever is first**; reviewed at every monthly check ([vulnerability-management.md](policies/vulnerability-management.md#exceptions))
- **Exit**: B-35 done (Postgres on a supported major per Immich's upgrade path), or re-decide at expiry; steps and watch list in [runbooks/immich-postgres-upgrade.md](runbooks/immich-postgres-upgrade.md)

### R-045
**No idle timeout for non-shell SSH sessions (CIS 4.3)**
- **Asset**: SSH sessions from the admin PCs to pve and the guests, mainly `ssh -N -L` tunnels (Prometheus, Alertmanager, Syncthing GUI) and Ansible's connections
- **Threat**: a tunnel left open on an unattended admin PC is used by another local process or a person at the PC to reach a localhost-only admin UI
- **Weakness**: `TMOUT` (`roles/base/files/idle-timeout.sh`, deploy pending) ends only idle interactive shells; `ClientAliveInterval 60` / `ClientAliveCountMax 3` (`roles/base/tasks/main.yml`, `ansible/host.yml`) drop dead connections, not live idle ones. OpenSSH's `ChannelTimeout` would close idle channels but is **rejected**: it can cut a long silent Ansible task (apt upgrade, image pull) mid-run
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3
- **Controls**: tunnels are started per use from a one-shot command and end with it; the ssh-agent lives only for that command (R-028); the PCs lock after 5 min (ExpertBook, E-009) and 15 min (Fedora PC, E-050) and are disk-encrypted; the UIs behind tunnels still need their own login (Syncthing bcrypt password, R-023)
- **Treatment**: accept (owner, 2026-11-21). **Review 2027-11-21**, or earlier if a tool needs a long-lived tunnel. CIS 4.3 stays 🟡 until the TMOUT deploy and the Fedora PC baseline (B-02) are evidenced

### R-046
**One off-pve copy of camellia and the app backups (ExpertBook only)**
**Closed 2026-11-24** (owner, E-120): the Fedora PC (off-site) is a second receiver, 100% on both folders in the E-100 dump with VM 120 send-only, and its copy matches VM 120 by file count, bytes and content digest. "Both devices at 100%" in the treatment is read as the device that (1) added: the ExpertBook was not connected that night (backups 90.4%, camellia 99.7%) and catches up when it next connects; `syncthing-check` alerts after 3 days unseen. (2) stays with B-29. Kept for history. **Update 2026-11-24 (E-123)**: the ExpertBook caught up the same evening; `homelab-backups` and the synced camellia subfolders (`library`, `upload`, `profile`, `backups`; `thumbs` and `encoded-video` ignored on that PC) match VM 120 by count, bytes and digest, so both receivers now hold a current copy. Only the Fedora PC counts as off-site ([R-009](#r-009)): the ExpertBook has no fixed site, so it can be next to pve when fire or theft strikes.
- **Asset**: camellia originals (not in vzdump: virtiofs, R-008) and the `backups` folder (Vaultwarden, ezBookkeeping)
- **Threat**: the ExpertBook is lost, stolen or its disk fails while pve's data disk also fails or is wiped; or the ExpertBook stays off the LAN and its copy goes stale
- **Weakness**: VM 120's Syncthing has one remote device, `expertbook` (E-100, 2026-11-23); the Fedora PC was assumed to be a receiver but is not configured, so `syncthing-check` (configured devices only) never watched it
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Controls**: ExpertBook copy is receive-only, ignoreDelete, versioned and disk-encrypted (E-071); `syncthing-check` alerts after 3 days unseen or out of sync; Vaultwarden and ezBookkeeping are also in the nightly vzdump; family photos have an offline hard copy (R-009)
- **Treatment**: mitigate (owner, 2026-11-23). (1) Add the Fedora PC as a second Syncthing receiver, [admin-pc-session-2026-11-24](archive/admin-pc-session-2026-11-24.md#1b-syncthing-fedora-pc-as-second-receiver-r-046) step 1b, evidence = the E-100 API dump showing both devices at 100%; (2) B-29 restic rest-server per [ADR-006](decisions/ADR-006-offsite-backup.md). **Target 2026-11-30** for (1); the Fedora PC is kept off-site, so (1) also gives camellia and the app backups their first off-site copy ([R-009](#r-009)). Close after (1) is evidenced

### R-047
**Third-party apt repo apt.grafana.com on pve and the CTs (CIS 2.2, 16.x supply chain)**
- **Asset**: pve (hypervisor), every CT and VM 120 (since 2026-11-23, E-113) with Alloy; CT 116 also has Grafana and Loki from the same repo
- **Threat**: a compromised Grafana Labs signing key or repo serves a malicious package; its maintainer scripts run as root at install (the Alloy postinst already adds `adm` on every install, E-104)
- **Weakness**: the repo's key signs all Grafana packages; on pve a root-level package compromise means every guest and the data disk
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Controls**: key pinned by sha256 (`roles/alloy`, `roles/monitoring`) and scoped to this repo only (`Signed-By`); exact versions held with `Pin-Priority: 1001` (`/etc/apt/preferences.d/alloy`, `grafana`, `loki`), so only a deliberate version bump in the repo installs a new build (ADR-004: newest patch, never a fresh .0); unattended-upgrades takes only Debian-Security and Tailscale, never this origin; Alloy runs as user `alloy` (only `systemd-journal`, homelab-check alerts on drift) with `ProtectSystem=strict`
- **Treatment**: accept (advisor decision D8, 2026-11-23; same controls on pve as on the CTs). **Review 2027-11-23**, or at once on a Grafana Labs security advisory about their repo or key

### R-048
**journald rate limit can drop container log bursts on VM 120 (CIS 8.2)**
- **Asset**: VM 120's container logs (every app), in its journal and their 30-day copy in Loki (B-38, E-113)
- **Threat**: a burst from one container (Immich import or ML job, an error loop) passes journald's limit and the following lines, possibly from other apps too, are dropped, so an incident leaves gaps in the log trail
- **Weakness**: Docker's `journald` driver writes every container through `docker.service`, so all apps share one per-unit limit: journald's default 10,000 lines per 30 s (`RateLimitBurst`, `RateLimitIntervalSec`), not set in the repo
- **Score**: inherent L3 × I2 = 6, residual L2 × I2 = 4
- **Controls**: journald logs `Suppressed N messages from docker.service` when it drops lines, and that line ships to Loki too, so a gap is visible (0 in the first hour, E-113); the apps' own data and backups are unaffected; auth events of the admin path (Authelia, sshd, sudo) come from other units with their own limit
- **Treatment**: accept (recorded 2026-11-23, not tuned). **Review 2027-02-15** with the register, or earlier if Loki shows any `Suppressed` line from `docker.service`; then raise the limit for that unit only (journald drop-in), measured first

### R-050
**App sessions outlive the Authelia account (CIS 6.2)**
- **Asset**: ezBookkeeping (finance records) and Immich family and camellia (photos), all logging in through Authelia OIDC. Update 2026-12-06 (audit S-7, ADR-018): Grafana also logs in through Authelia OIDC and is in scope; the lost-admin-PC playbook already signs out its sessions
- **Threat**: a device with an open app session (phone app, PWA, browser) is lost or stolen, or the Authelia account is disabled after a compromise, and the app session keeps working
- **Weakness**: after the OIDC login each app issues its own session; disabling the Authelia user or its 5 min / 1 h SSO session does not end it. ezBookkeeping's token lasts 30 days; Immich sessions last until logout. Found in ITGC-AM-01 (AM-02-E2, E-134)
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3
- **Controls**: single user (no other account to revoke); the owner's devices lock and are encrypted; revoking app sessions is now a step in [inventory.md](inventories/asset-inventory.md#62-revoking-access) 6.2 and in the [lost or stolen admin PC](incident-response.md#lost-or-stolen-admin-pc-expertbook-or-fedora-pc) playbook
- **Treatment**: accept (advisor decision, 2026-11-27). **Review 2027-02-15** with the register
- **Update 2026-12-27** (ITGC audit, AM-09-X1): Seafile (VM 120, ADR-023) also logs in through Authelia OIDC. The acceptance of 2026-11-27 does not name Seafile; Seafile is assessed in its own round (B-140). Score unchanged
- **Update 2026-12-28** (B-140, E-245): Seafile logins also outlive Authelia. `seafile-sign-out` on VM 120 ends every browser login, app key and sync key at once ([steps](runbooks/seafile-lost-device.md)). Files already copied to a lost device stay on it. Score unchanged
- **Update 2026-12-28** (ADR-027 A16, applies when it is deployed): the Authelia session becomes 1 h idle and normally 12 h, and ends at the latest at the daily restart at 05:00, unless that restart is missed. The apps' own logins outlive that restart too. Score unchanged; the longer session itself is rated in R-060

### R-051
**Renovate GitHub App has write access to the IaC repo (ADR-009, CIS 2.2, 7.3)**
- **Asset**: the repo (all config, encrypted vault and tofu state, evidence log) and every host it configures
- **Threat**: Mend's hosted Renovate service or its app credentials are compromised and push a harmful change; or a genuine Renovate PR proposes a malicious upstream release (a hijacked image, action or module) and the owner merges it. Also: Mend clones the repo, so the repo content (network layout, encrypted secrets) sits with a third party
- **Weakness**: the app has write access to code (contents), pull requests, issues, workflows, checks and commit statuses, and read access to administration, Dependabot alerts and packages (as granted at install, E-138). With no branch protection (R-039) that write access also reaches main, not only Renovate's own branches; a push by the app needs no PR. The impact covers every host because the repo drives them all
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5. Likelihood L1: a harmful change reaches a host only if it gets past the owner's review of the PR and the owner's `--check --diff` or `tofu plan` before a real run. Impact stays I5: nothing in the repo limits what a merged change can do
- **Controls**:
  - Installed on **this repo only** ("Only select repositories"), never all repositories; uninstall at once in GitHub → Settings → Applications
  - `renovate.json`: PRs only, `automerge` and `platformAutomerge` off, one grouped PR a week (Monday 09:00–17:00 Bangkok), at most 3 open PRs; checksums and self-built hashes are never updated by Renovate, so those PRs fail CI until the owner pastes the value
  - The owner reviews and merges every PR; nothing is deployed by CI (no CD), hosts change only on the owner's next `update.yml` / `services.yml` / `tofu apply` after `--check --diff` or `plan`
  - CI on every PR and push (gitleaks, tofu validate, tflint, checkov, ansible-lint, image scan, Caddy rebuild-and-compare); the repo has no Actions secrets or variables, the default workflow token is read-only and cannot approve PRs (checked 2026-11-27)
  - Secrets in the repo are encrypted (ansible-vault, tofu state encryption); their keys are never in the repo
  - Quarterly review of GitHub App installations ([inventory.md](inventories/asset-inventory.md#github-third-party-access-review) 5.3)
- **Gaps**: no branch protection on the free plan (R-039), so a push to main by the app is seen only afterwards (`git log`, CI run on push, `git pull --ff-only` refuses rewritten history); Renovate's PR text and changelogs are third-party content, not a review
- **Treatment**: mitigate and accept the rest; accepted by the owner 2026-11-27 (addendum below). **Review 2027-02-15** with the register, or at once on a Mend or Renovate security advisory
- **Update 2026-12-13** (owner, [ADR-024](decisions/ADR-024-renovate-automerge-ci-alert.md), E-200): two controls above changed. Renovate now automerges CI-only updates (GitHub Actions digest/pin/patch, checkov and ansible-lint patch) once every status check is green, without the owner's review; platform automerge stays off, and everything else (images, collections, provider, OpenTofu, Go, Caddy modules, every hash-bearing pin) still needs the owner's merge. The repo now holds one Actions secret, `DISCORD_WEBHOOK_CI` (a webhook of its own in the alerts channel), read only by `renovate-alert.yml`; on the free plan any branch's workflow could read it, the app's included. Score unchanged: an automerged update cannot reach a host without the owner's run, and the app could already push to main
- **Update 2026-12-22** (E-219): the ruleset `main` stops the app from rewriting or deleting `main`; it can still push ordinary commits there. The repo is public, so Mend holding a copy of its content no longer adds exposure. Score unchanged; the owner re-rates (addendum 2026-12-22)

### R-052
**pve-exporter's Python dependencies are not pinned (CIS 2.2, 16.x supply chain)**
- **Asset**: CT 116 (monitoring): the pve-exporter venv `/opt/pve-exporter`, its token `prometheus@pve!exporter` (PVEAuditor, read-only) and the other services on the CT (Prometheus, Alertmanager with the Discord webhook, Grafana, Loki)
- **Threat**: a malicious or broken release of one of pve-exporter's dependencies on PyPI lands in the venv; its code runs as root at install (Ansible's pip task) and as user `pve-exporter` afterwards
- **Weakness**: `roles/monitoring` pins `prometheus-pve-exporter` to an exact version, but pip resolves its dependencies to the newest allowed releases when the venv is built or the version is bumped; no constraints file, no hashes. The software inventory marks the row "deps unpinned" (audit 2026-11-27, F-04, E-139)
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3
- **Controls**: dependencies are resolved only for a new venv or a deliberate version bump (later runs leave installed packages alone); the token is read-only on pve; the exporter listens on 127.0.0.1 only; CT 116 is an unprivileged LXC with a default-drop firewall (`roles/firewall`)
- **Treatment**: accept until the next pve-exporter bump, then install from a constraints file with hashes (`--require-hashes`); accepted by the owner 2026-11-27 (addendum below). **Review 2027-02-15** with the register

### R-053
**Tailscale apt package left unpinned on pve and CT 113 (owner decision, CIS 2.2, 7.3)**
- **Asset**: pve (hypervisor) and CT 113 (subnet router); Tailscale is the only remote admin path (R-029)
- **Threat**: a bad Tailscale release installs itself through unattended-upgrades and cuts the remote admin path; or a compromised Tailscale repo or signing key serves a package whose scripts run as root on pve
- **Weakness**: every other third-party apt package is held at an exact version; tailscale is not, on purpose, and unattended-upgrades takes the Tailscale origin daily (`roles/tailscale`)
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Controls**: repo key pinned by sha256 and scoped to this repo only (`signed-by`); unattended-upgrades takes only Debian-Security and the Tailscale origin; the software inventory lists tailscale as unpinned on purpose; recovery without the tailnet is hands-on at pve (R-036)
- **Why accepted**: Tailscale security fixes reach the only admin path the same day instead of waiting for a manual bump
- **Treatment**: accept (owner decision 2026-11-23, recorded in B-31; risk entry added 2026-11-27 from audit A-11/F-11, E-139; accepted by the owner 2026-11-27, addendum below). **Review 2027-02-15** with the register
- **Note 2026-12-22**: the *Weakness* text "every other third-party apt package is held at an exact version" is no longer true. `claude-code` on CT 121 is a second exception: unattended-upgrades takes it daily from Anthropic's signed repository ([ADR-027](decisions/ADR-027-workplace-on-ct-121.md) A9, with the trade-off and its limits). Proposed score for CT 121: inherent L2 × I5 = 10, residual L1 × I5 = 5 (impact: a compromised package runs as root next to `phat`'s admin session; likelihood: it needs Anthropic's signing key, which is scoped to this one package). Tailscale's score does not change

### R-054
**Third-party cloud (Backblaze B2) holds the encrypted off-site backup (ADR-012, CIS 11.3, 11.4, 15.1)**
- **Asset**: the off-site restic repository (Vaultwarden and ezBookkeeping app backups, camellia photos and Immich DB dumps) and the B2 account
- **Threat**: (1) root on VM 120 is compromised: the attacker reads the repo password and B2 key from `/etc/offsite-backup.env`, reads the backup, or deletes it, including prior versions; (2) the B2 account is taken over or closed; (3) B2 outage or price change; (4) the restic password is lost, so the copy can't be read
- **Weakness**: restic needs a key with delete rights (lock files, prune), and that right also removes prior versions for good; the 30-day lifecycle only covers plain deletes, `forget` and `prune`. No Object Lock (clashes with restic's prune). The key and password sit on a server disk that is not encrypted (R-043). The key is the B2 UI's bucket-restricted "Read and Write" key, which also carries bucket-setting capabilities (advisor, 2026-11-27; exact list to confirm in B-56): root on VM 120 could change bucket settings, such as removing the 30-day prior-versions rule, then delete (superseded 2026-11-28, see update)
- **Score**: inherent L2 × I5 = 10, residual L1 × I5 = 5
- **Controls**: client-side encryption (AES-256), B2 sees ciphertext only; key restricted to one private bucket; SSE-B2; 30-day prior versions; env file root `0600`, backup user has only `CAP_DAC_READ_SEARCH` under `ProtectSystem=strict`; restic pinned by version + SHA-256 (signed SHA256SUMS); local copies on VM 120 and on both PCs are unaffected by anything at B2; password in Vaultwarden + paper, in the quarterly secrets recovery test; failure alerts through JobFailed, `syncthing-check`, healthchecks.io and a 48 h check in `homelab-check`; B2 account with its own unique password and 2FA (owner, at signup)
- **Why accepted**: the alternative today is no off-site copy at all while the Fedora PC is on the server's site ([R-009](#r-009)); an attacker with root on VM 120 already holds the live data, so reading the backup adds little. Deletion by that attacker is the gap, covered later by the offline USB copy (ADR-012, Later)
- **Treatment**: mitigate, then accept. Deployed 2026-11-27, restore proven (E-142). **Signed** by the owner 2026-11-27 (addendum at the end). **Review 2027-02-15** with the register
- **Update 2026-11-27** ([ADR-013](decisions/ADR-013-usb-offline-copy.md)): the deletion gap gets an offline copy: monthly `restic copy` from B2 to a USB drive by the owner on the ExpertBook, with a separate read-only B2 key; the drive stays unplugged and VM 120 never reaches it. Code only; first copy and restore check pending (E-143). Residual unchanged at 5
- **Update 2026-11-27** (E-143): first USB copy done (snapshot `0feda9e6`, 5.1 GB, 10% read-back clean) and restore-tested against B2 (match). B2 download cap raised to $0.10 a day (ADR-012 amendment). Files-only key for VM 120 opened as B-56. Residual unchanged at 5
- **Update 2026-11-27** (audit part 12, F-04, E-144): "Why accepted" above calls the offline USB copy later (ADR-012, Later); it was built and restore-tested the same day ([ADR-013](decisions/ADR-013-usb-offline-copy.md), E-143). No rating change
- **Update 2026-11-28** (B-56, E-147): the bucket-setting gap in *Weakness* is closed. VM 120's key is now files-only (`listFiles`, `readFiles`, `writeFiles`, `readBuckets`): no `deleteFiles`, no bucket-write rights. Root on VM 120 can hide current files but can't remove prior versions or the 30-day lifecycle, so a deletion through VM 120 is recoverable for 30 days; only the B2 account (own password + 2FA) can delete for good. Residual unchanged at 5 (already L1)
- **Update 2026-11-28** (B-66, A-14, E-155): *Threat* (1) "deletes it, including prior versions" and the first sentence of *Weakness* describe the old key. With the files-only key (E-147) root on VM 120 can read the backup and hide current files, but not remove prior versions; a `forget`/`prune` run from VM 120 only hides files, which the lifecycle rule keeps for 30 days. No rating change
- **Update 2026-12-14** ([ADR-025](decisions/ADR-025-delete-proof-offsite-backup.md), option D accepted by the owner, B-104, E-205). Treatment adds a written recovery for a hidden or overwritten repo: rclone `--b2-version-at` with ADR-013's read-only key, so no key that can delete is needed ([runbook](runbooks/restore-a-backup.md#b2-repository-hidden-or-overwritten)). Prior versions will be kept 60 days instead of 30 (B2 console, later round after Part 65), longer than two USB copy cycles; the account check (2FA, no stored master key) is in the same round. *Weakness* "No Object Lock (clashes with restic's prune)" is out of date: Object Lock works with restic on B2 but covers only recent uploads, so it was not chosen. Threat (2), account takeover, still relies on the USB copy. No rating change (already L1)
- **Update 2026-12-14** (B-104, E-206): ADR-025's switch plan steps 1–3 are done; step 4 (the 2026-12-20 Sunday check) is open. The lifecycle keeps prior versions 60 days; 2FA is on for the B2 login and no master key is stored; VM 120's key was shown to hide a throwaway file but get 403 `AccessDenied` on deleting its version. No rating change
- **Update 2026-12-28** (B-140, E-245): *Asset* leaves out Seafile. Since E-201 the repository also holds Seafile's libraries and database dumps. All apps share the 10 GB; when it is full, the off-site copy stops and alerts. No rating change

### R-055
**Secrets briefly on a process command line (CIS 3.11, audit A-25)**
- **Asset**: the Pi-hole web password and TOTP secret (CT 114), the Discord webhook token of the PVE notification endpoint (pve)
- **Threat**: a local process on CT 114 or pve reads `/proc/<pid>/cmdline` while the command runs and learns the secret (post fake alerts to Discord, log in to Pi-hole's web UI)
- **Weakness**: `pihole setpassword` hands the password to `pihole-FTL` on argv even when read from stdin; `pvesh` has no file option for the endpoint secret; FTL takes the TOTP secret only as an argument (R-005 note 2026-11-27)
- **Score**: inherent L2 × I2 = 4, residual L1 × I2 = 2 (impact low: reading another process's argv needs code running on CT 114 or pve, which can already change DNS or post to Discord directly)
- **Controls**: each runs once, not every play: the web password only while none is set, the TOTP secret only while empty (R-005 note), the webhook only when the endpoint is created; no interactive users besides the owner, though service users (e.g. `alloy`) could read it in those seconds; `no_log` keeps them out of Ansible output. The Tailscale auth key, the third A-25 case, moved off argv (`file:` under /run, 0600, removed after `tailscale up`)
- **Why accepted**: no tool option avoids it; the exposure window is seconds, once per rotation
- **Treatment**: accept (owner decision in chat 2026-12-04, recorded in E-170; **signed** by the owner 2026-12-05, addendum at the end). **Review 2027-02-15** with the register
- Accepted by the owner in chat, 2026-12-05.
- **Update 2026-12-12** (B-85, E-196): Pi-hole, CT 114 and its two secrets are gone; the risk now covers only the PVE Discord webhook on pve. Score and acceptance unchanged (scope narrowed only)

### R-056
**Traffic without a measured hybrid key exchange open to harvest-now-decrypt-later (tailnet until Tailscale 1.106+ everywhere, two LAN TLS legs; CIS 3.10, B-88)**
- **Asset**: tailnet DNS queries, whose only encryption is WireGuard; the Caddy → Authelia leg (carries the Authelia password) and the Alloy → Loki leg (logs), LAN TLS that is hybrid only by inference (crypto inventory, B-88)
- **Threat**: an adversary records this traffic today (the WireGuard path between an owner device and the homelab, or the flat LAN) and decrypts it later with a quantum computer that breaks X25519
- **Weakness**: Tailscale uses its hybrid ML-KEM-768 handshake only when both devices run 1.106 or later and otherwise falls back silently to classical WireGuard; on 2026-12-05 the ExpertBook, Fedora PC, iPhone and iPad ran 1.104.7 (pve and CT 113: 1.106.4, E-178). The control plane is classical X25519 Noise, PQ still in progress at the vendor; no WireGuard PSK can be set. The two LAN legs can be reached only from Caddy and the log senders, so their handshake is not measured
- **Score**: inherent L1 × I3 = 3, residual L1 × I2 = 2 (likelihood: the attacker must record this traffic now and also hold a quantum computer able to break X25519 later; impact: years later, DNS names and logs are of little value, and the Authelia password alone does not log in, every site needs a second factor)
- **Controls**: hybrid key exchange measured on SSH (pve, CT 115), Caddy and the pve GUI (E-178), so admin shells and web sessions inside the tunnels are covered; Authelia `two_factor` on every site; Tailscale auto-updates on pve and CT 113 (R-053); B-89 brings the four owner devices to 1.106+ (update 2026-12-10: done, E-183)
- **Why accepted**: low likelihood and low value of what is exposed; the remaining classical parts (Tailscale control plane, signatures) wait for the vendors
- **Treatment**: mitigate with B-89, accept the residual (owner decision in chat 2026-12-05, part 46). **Review 2027-02-15** with the register, earlier if Tailscale ships PQ for its control plane, a node is found below 1.106, B-29 puts the rest-server login on the tailnet (ADR-006, not built), or the NIST or CIRG timeline for quantum-relevant attacks moves. Update 2026-12-10: B-89 done (E-183), all six tailnet nodes on 1.106.4; the two LAN TLS legs and the control plane remain

### R-057
**Login lockout of the only user from the tailnet or a guest (CIS 4.1; audit S-1, ADR-018)**
- **Asset**: the owner's Authelia login, which guards `home` and `adguard` (forward_auth) and the OIDC logins of Grafana, both Immich instances and ezBookkeeping
- **Threat**: a lost or compromised tailnet device (every tailnet client reaches Caddy as .13, R-006) or a compromised guest that Caddy lets reach `auth.*` (CT 116, CT 117, VM 120; A-28) sends wrong passwords for the owner's username
- **Weakness**: the only username is public in the repo (`roles/authelia/templates/users.yml.j2`) and regulation bans per user only (5 failures in 15 min, 1 h ban; a ban per IP would lock out every tailnet client, R-006), so the attacker can keep the owner banned, again every hour
- **Score**: inherent L2 × I2 = 4, residual L1 × I2 = 2 (likelihood: needs a tailnet device or a guest under attacker control; impact: availability only, no data or login gained; pve, Gatus and Vaultwarden are not behind Authelia)
- **Controls**: alerts AutheliaLoginFailed, AutheliaLoginFailures (Loki) and AuthBanned (Prometheus), B-106; LAN devices get 403 on `auth.*` (A-28)
- **Recovery**: `authelia storage bans` on CT 118 lifts a ban at once; if the attack goes on, the break-glass ([incident response](incident-response.md#authelia-down-or-locked-out-break-glass)): `-e authelia_forward_auth=false` reopens `home` and `adguard`, Immich and ezBookkeeping need their password-login flags from its table, Grafana its local break-glass `admin` (R-023); then cut off the source (a tailnet device: remove it in Tailscale; a guest: incident response)
- **Why accepted**: availability only, alerted within minutes, recovery documented; a ban per IP would lock out every tailnet client
- **Treatment**: accept (owner decision in chat 2026-12-06, part 48; [audit report](audit/security-authelia-2026-12-06.md) S-1), **signed** by the owner 2026-12-06 (addendum at the end). **Review 2027-02-15** with the register, earlier if a second user is added or AuthBanned fires without the owner's own typos

### R-058
**Docker daemon defaults kept on VM 120 (CIS 4.1, 8.2; CSF PR.PS-01, PR.PS-04; ISO 8.9, 8.15; audit DS-5, DS-6, DS-7, DS-8, part 49, ADR-018)**
- **Asset**: every app on VM 120 and its data (R-011)
- **Threat**: a compromised container escapes to the VM through a second fault (kernel or runtime bug); a root process on the VM changes Docker's setup unseen; an owner-planned dockerd restart stops the apps
- **Weakness**: four CIS Docker Benchmark 1.6.0 recommendations left at Docker's defaults ([audit report](audit/security-docker-2026-12-06.md)): no user-namespace remapping, so root in a container is uid 0 on the VM (2.9, DS-5); no auditd or audit rules for dockerd, containerd, runc, `/etc/docker`, `daemon.json` or the Docker units (1.1.3–1.1.18, DS-6); every container's root filesystem writable (5.13, DS-7); live restore off, so a dockerd restart stops every container (2.15, DS-8)
- **Score**: inherent L2 × I5 = 10, residual L1 × I4 = 4 (likelihood: an escape needs a compromised container and a second fault; impact: the VM-wide compromise R-011 already carries; DS-6 to DS-8 add only detection and availability gaps)
- **Controls**: AppArmor, the default seccomp profile, `no-new-privileges` daemon-wide, restricted capabilities, no privileged container, no Docker socket or sensitive host folder in a container (docker-bench 5.2, 5.4–5.6, 5.22, 5.26, 5.32 passed); images pinned by digest; Docker packages held at pinned versions, so dockerd restarts only on a `daemon.json` change; sudo use reaches Loki through Alloy; a `daemon.json` change shows in the next Ansible `--check`
- **Why accepted**: `userns-remap` changes the ownership of every volume; a read-only root filesystem would not stop persistence, since each app's data volume stays writable; live restore matters only on an owner-planned restart; the residual stays inside R-011
- **Treatment**: accept, as proposed by the part 49 audit (L3); record opened on the owner's instruction 2026-12-11 (part 50b), **signed** by the owner 2026-12-11 (addendum at the end). **Review 2027-02-15** with the register, earlier if Docker's defaults change or B-93 finds an image that must run as root
- **Update 2026-12-28** (B-139, B-140, E-245): the Seafile audit found a way that needed no second fault (SF-1). It is closed (E-243), so an escape needs a second fault again. Two leftovers are accepted: a very short gap in Alloy's access step on pve, and root scripts that read files an app owns; what they read does not go back to the app ([report](audit/security-seafile-2026-12-27.md#accepted)). Score unchanged

### R-059
**Fixable image CVEs past the SLA with no fixed upstream image (CIS 7.2; CSF ID.RA-08; ISO 8.8; B-96)**
- **Asset**: the Immich instances (server, machine learning, Postgres), ezBookkeeping and Vaultwarden on VM 120
- **Threat**: a fixed but unpatched library bug in one of these images is triggered: by an uploaded or imported file (ffmpeg, excelize), a malformed request (multer, starlette), or a man-in-the-middle on an outbound connection (undici, urllib3)
- **Weakness**: at the 2026-12-11 triage ([note](vuln-triage/2026-12-11.md)), these images are already the newest upstream release and their tags are unchanged, so the fixes need an upstream rebuild: 24 fixable Criticals (16 in `vuln-triage/ignore.md` as R-059, the 2 libopenexr ones under R-041, 6 N/A by the 2026-11-21 triage) and 104 Highs with a fix older than 30 days, plus the starlette KEV CVE-2026-48710 in immich-machine-learning (KEV: 30 days internal, due 2026-12-21; accepted here past that date). Postgres's newer `pgvectors0.3.0` tag fixes none of them; leaving Postgres 14 is B-35 (R-044)
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3 (likelihood: the reachable apps sit behind Authelia login for a single user, the internal images publish no port; impact: one app's container, the VM-wide case stays in R-011)
- **Controls**: only Caddy reaches the published ports (VM 120 DOCKER-USER); Immich and ezBookkeeping log in through Authelia OIDC with 2FA, Vaultwarden through its own login; immich-machine-learning, Postgres and Valkey publish no port, so only containers of the same compose project reach them (R-044); no Docker socket in a container; images pinned by digest; distro-only findings (apt, dpkg, gnupg) are in tools the containers never run
- **Treatment**: accept as a vulnerability exception, proposed by the B-96 triage 2026-12-11 (part 51); **signed** by the owner (addendum at the end). **Expires 2027-02-15** (quarterly review); re-checked at the January monthly check
- **Exit**: bump each image to the first upstream release whose scan clears its rows (Immich after v3.4.3, ezBookkeeping after 2.2.0, Vaultwarden after 1.37.5), then drop the rows; or re-decide at expiry
- **Update 2026-12-23** (PR #11, owner decision): moved to Immich v3.4.3, same expiry. Grype 0.122.1 on the pinned v3.4.3 digests finds the same fixable Criticals in the same package versions as in v3.4.2, none new
- **Update 2026-12-24** (E-226, B-124): Vaultwarden 1.38.0 runs and its CI scan has no fixable finding, so its four rows are gone (`15737d4`). The exception now covers the Immich images and ezBookkeeping only; score and expiry unchanged

### R-060
**Stolen Authelia session gives a shell in the lab (CIS 6.5, 12.2, 13.4; CSF PR.AA-03; ISO 8.5; ADR-026)**
- **Asset**: CT 121 and, through it, the LAN and the owner's claude.ai account (R-063)
- **Threat**: someone with the owner's Authelia password and a valid second factor, or a hijacked `authelia_session` cookie, opens `term.ixphat.xyz` and runs commands as user `claude` (or tells Claude Code to)
- **Weakness**: a browser shell is a new path into the lab that needs only the web login, not an admin PC's SSH key
- **Score**: inherent L3 × I5 = 15, residual L1 × I4 = 4 (likelihood: Authelia 2FA, LAN/tailnet only, per-user ban; impact: the shell has no sudo, no key, no rbw, and its egress allows only DNS on .19 and Anthropic's ranges (the Loki relay only for user `alloy`, so the shell cannot forge log lines), so no service, pve or guest SSH; the claude.ai account is the worst exposure)
- **Controls**: Authelia `two_factor`, group admins; session 5 min idle, 1 h max, and Caddy closes each websocket 1 h after it opens (`stream_timeout`; worst case a shell lives ~2 h after the last login); ttyd input only from Caddy, `--check-origin`, one client; user `claude` without sudo, password locked, no SSH key; output policy drop (roles/firewall); logs to Loki (SudoUnexpected, LogsMissing); `protection` on, rollback in ADR-026
- **Treatment**: accept; built 2026-12-18 and tested (E-210), **signed** by the owner 2026-12-19 (addendum at the end). **Review 2027-02-15**
- **Proposed update with [ADR-027](decisions/ADR-027-workplace-on-ct-121.md)** (applies when B-108 is built): a second site `admin.ixphat.xyz` gives user `phat`'s shell, which runs playbooks and `tofu apply`, so a stolen `admin` session has impact I5. Proposed rating for `admin`: inherent L3 × I5 = 15, residual L1 × I5 = 5 (likelihood: password plus WebAuthn passkey with TOTP turned off, websocket capped at 15 min, and rbw locked by default, so the rbw master password is still needed for any key; `phat`'s shell start files, tools and PATH are root-owned, so a stolen session cannot plant a wrapper that catches the master at the next unlock). `term` keeps residual 4. Owner signs at build
- **Gap with ADR-027 addendum A1** (2026-12-20): passkey #1 is kept in Vaultwarden next to the Authelia password, and `totp.disable` reaches every Authelia site, `term` included, so one compromise of that Vaultwarden account's master password (with an unlocked client or the vault data) yields both factors for every site; Windows Hello (#2) is the only device-bound factor. L1 still holds for `term` and `admin`: the attacker also needs a LAN or tailnet path to Caddy. For `admin` it also rests on rbw's items sitting in a separate Vaultwarden account (`ops`), whose master is typed only at each unlock (ADR-005, ADR-027 #2), so the shell holds no key without it; this assumes the `ops` master is not stored in the main account, which the owner confirms at signing. The `playbook-run` commit check before `rbw unlock` (ADR-027 A5) is a tripwire, not a control a stolen `admin` session cannot pass. R-030's fallback (Authelia TOTP in Ente Auth) ends with `totp.disable`; its text is updated in the build round
- **Proposed update 2026-12-22** (ADR-027 A7, applies when B-108 is deployed): the shell of `claude` also reaches GitHub, all of it, so a stolen `term` session can send out what `claude` can read (the public repo, `claude-memory`, session transcripts, its own two tokens); *Score*'s "its egress allows only DNS on .19 and Anthropic's ranges" describes the state before. Residual for `term` stays L1 × I4 = 4: no lab secret and no way to a host is added. Both users share one host, so user `claude` could have opened `phat`'s web shell over loopback without a login; the firewall refuses that for every local address (A7.1, render test, acceptance test as `claude`). The sticky, root-owned home (A7.2) is a tripwire against a planted wrapper, not proof against someone inside a live `admin` session. The owner reports that the `ops` master password is not stored in the main Vaultwarden account (owner-reported, not verified by the agent)
- **Proposed update 2026-12-22, web access** (ADR-027 A8.1): `claude` reaches every public website over HTTPS, no longer only Anthropic and GitHub; every internal range stays blocked. A stolen `term` session can therefore send what `claude` can read anywhere, fetch tools from anywhere, and open an outbound tunnel that keeps a shell as `claude` after the Authelia session ends, so "worst case a shell lives ~2 h" no longer holds; `sudo pct stop 121` ends it. Proposed residual for `term` stays L1 × I4 = 4, for the owner to confirm with that in view: still no lab secret and no way to a host
- **Update 2026-12-22** (E-220): built and tested, so the three proposed updates above are in force: residual `term` L1 × I4 = 4, `admin` L1 × I5 = 5; the register's table shows the higher one. As `claude`, no local address of the admin shell and none of the lab addresses and ports tried in E-220 answered (only DNS on .19 is open by design); a stand-in for that shell started by `claude` got no answer to Caddy. Signed in the addendum for ADR-027 at the end
- **Update 2026-12-24** (E-228): two changes, scores unchanged.
  - **New control**: a browser treats all `*.ixphat.xyz` names as one site, so a hostile page on one of them could send requests with the owner's Authelia cookie to another. Caddy now refuses them (403) on home, adguard, term and admin, except a plain link; `scripts/test-caddy-guard.sh` proves it in CI with the pinned build. The other eight sites are not covered and rely on their own login and checks. Such a page can still open a guarded site in a new tab, where it cannot type or read
  - **More within reach**: a stolen `admin` session now also reaches SSH on VM 122 (ADR-027 A14). It still needs the rbw master password for the key, and with that it already had root on pve and so VM 122. Residual `admin` stays L1 × I5 = 5. The log of a Hermes run is read by `claude`, so text from a hijacked VM 122 could try to instruct it; that such text is data is a rule, not a lock. An SSH login on VM 122 raises no alert
- **Update 2026-12-28, longer session** (ADR-027 A16, applies when it is deployed). Signed in the addendum of 2026-12-28 at the end
  - **What changes**: the Authelia session goes from 5 min idle and 1 h to 1 h idle and normally 12 h, for every site, `admin` included. This replaces the session times and the "~2 h after the last login" in *Controls*
  - **Limits**, from reading the source of Authelia 4.39.28, not from a live test: Authelia renews the 12 h while a session is in use, so the hard limit is the daily restart at 05:00. A stolen session cookie can live until then, up to 24 h, and longer if a restart is missed. Web terminals that are open and the apps' own logins (R-050) survive the restart. App logins through Authelia do not check the idle time
  - **Consequence**: until the session ends, someone at the owner's unlocked device, or with a stolen session, needs no passkey for the sites behind Authelia, both web terminals, and the apps that log in through it, with photos, files and finance records
  - **Score**: residual `admin` L2 × I5 = 10 (was 5), `term` L2 × I4 = 8 (was 4); the table shows the higher one. Likelihood goes from 1 to 2: a session is open for most of the day, and the passkey protects only the login. Impact stays: with `admin`, all hosts, if the rbw master password is caught too; photos and finance records without it. `term` holds no lab secret, but the logins `claude` works with (R-063, R-064)
  - **What still protects**: a login needs the password and a passkey; the sites answer only on the LAN and tailnet; the owner's devices lock and are encrypted; Caddy closes a web terminal after 15 min (`admin`) or 1 h (`term`), though the page can open a new one while the session lives; `admin` holds no key without the rbw master password, except while rbw is unlocked for a run or a command (it locks again after 5 idle min)
  - **How it is noticed**: it is not. The login alerts show logins, not the use of a session that is already open. `AutheliaRestartMissed` tells the owner that the daily restart did not happen, a little more than 25 h after the last start
  - **Exception for the 9–14 band**: accepted because the owner is the only user and works in these sites all day, and a new login after every 5 idle minutes interrupted that work. Planned fix: none today, so this is an exception to the scoring rule, which asks for both. **Review 2027-02-15**, or earlier if a device is lost or a login was not the owner's
  - **Way back**: the old times in one commit and one `services authelia` run; the score then goes back to 5
- **Note 2026-12-29** (E-247): the longer session is deployed since 2026-12-29 00:12, so the score of 10 applies. A restart ended the old session and kept the passkey, and the timer restarted Authelia at 05:00. The idle times and the full 12 hours were not tested

### R-061
**Egress allow-list of CT 121 drifts from Anthropic's published ranges (CIS 4.4, 12.2; ADR-026)**
- **Asset**: availability of the web terminal; the meaning of the egress control
- **Threat**: Anthropic moves the API or sign-in hosts to other addresses, or adds a host Claude Code needs outside the ranges
- **Weakness**: the set `anthropic4`/`anthropic6` is a copy of a web page (platform.claude.com/docs/en/api/ip-addresses, 2026-12-18)
- **Score**: inherent L2 × I2 = 4, residual L2 × I1 = 2 (impact: the failure is closed, Claude Code cannot connect; nothing opens)
- **Controls**: the page says the addresses "don't change without notice"; acceptance test 3 (CT 121 reaches the API) after each update.yml; quarterly re-read of the page with the register
- **Treatment**: accept; **signed** by the owner 2026-12-19 (addendum at the end). **Review 2027-02-15**
- **Update 2026-12-22** (ADR-027 A8.1): `claude` now reaches any public IPv4 address, so a move of Anthropic's hosts no longer cuts it off over IPv4; the sets still matter for its IPv6. Score unchanged

### R-062
**Data leaves CT 121 through DNS queries or HTTPS (CIS 4.4, 9.2; ADR-026, ADR-027)**
- **Asset**: anything user `claude` can read on CT 121 (its home, the session transcripts)
- **Threat**: a prompt-injected or misused Claude Code, or an attacker with the shell (R-060), encodes data into DNS names that AdGuard forwards to the internet
- **Weakness**: DNS to AdGuard must stay open for name lookups; AdGuard forwards any name
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3 (likelihood: needs a misused agent or a stolen session first; impact: only what `claude` can read, no secrets of other hosts are on CT 121)
- **Controls**: AdGuard's query log (1 day) shows the names; no other host's secret on CT 121; egress has no other open channel
- **Treatment**: accept; **signed** by the owner 2026-12-19 (addendum at the end). **Review 2027-02-15**
- **Proposed update 2026-12-22** (ADR-027 A7.8, applies when B-108 is deployed): "egress has no other open channel" stops being true. HTTPS to all of GitHub opens for `claude`, a much wider way out than DNS and one that AdGuard's log does not show. What can leave is the same: only what `claude` can read. Accepted by the owner in chat on 2026-12-22, before deployment; score unchanged
- **Proposed update 2026-12-22, web access** (ADR-027 A8.1): HTTPS now opens to every public site, so the network no longer limits where data can go, only what `claude` can read does: the public repo, `claude-memory`, session transcripts, its GitHub and claude.ai tokens. Proposed residual L2 × I3 = 6 (likelihood up from L1: `claude` reads web pages, which can carry instructions). AdGuard's query log is a weaker control too: DNS over HTTPS bypasses it. Owner signs with R-064–R-066
- **Update 2026-12-22** (E-220): built, so residual L2 × I3 = 6 replaces the 3 in *Score*. Signed in the addendum for ADR-027 at the end

### R-063
**claude.ai login token on CT 121's disk (CIS 3.11, 5.2; ADR-026)**
- **Asset**: the owner's claude.ai account (plan quota, chats, projects)
- **Threat**: someone who reads `~claude/.claude/.credentials.json` (root on pve, root on CT 121, user `claude` via R-060) uses the token from elsewhere
- **Weakness**: the subscription sign-in keeps a long-lived OAuth token in a file (0600); unlike an API key it has no spending cap and speaks for the whole account
- **Score**: inherent L2 × I4 = 8, residual L1 × I3 = 3 (likelihood: needs root on pve or a shell on CT 121; impact: account misuse until revoked, no homelab secret)
- **Controls**: CT 121 left out of vzdump, so the token is never on the data disk or off-site; unprivileged CT; claude.ai lets the owner end sessions; alternative (a) API key with a cap is documented in ADR-026
- **Treatment**: accept; **signed** by the owner 2026-12-19 (addendum at the end). **Review 2027-02-15**
- **Update 2026-12-28** (ADR-027 A16, applies when it is deployed): the longer Authelia session makes a shell as `claude` through a stolen session more likely. That way to the token is rated inside R-060 (`term` 8), not twice; this score covers the other ways, root on pve or CT 121, and stays 3

### R-064
**Unapproved commit on main or `claude-memory` from CT 121 (CIS 4.1, 16.1; CSF PR.PS-01; ISO 8.32; ADR-027, R-039)**
- **Asset**: `main` of this repo, and every host that later runs it; the owner's private `claude-memory` repo, which agents load as context (ADR-027 A2)
- **Threat**: someone with a stolen `term` session (R-060), or a misused or prompt-injected Claude Code, commits and pushes to `main` without the owner's OK; the owner later runs a playbook from that `main`. Or the same actor writes to `claude-memory`, and the next agent that loads it follows the planted text: Claude Code on the PCs (runs as the owner, R-028), Claude Code on CT 121, Hermes on VM 122 (ADR-028 A8, R-067)
- **Weakness**: user `claude` on CT 121 holds a GitHub token that may push to `main` (force-push and branch deletion included) and to `claude-memory`, and GitHub Free has no branch protection or rulesets for private repos (checked for this repo 2026-12-19, HTTP 403, E-209; `claude-memory` is private on the same plan, not checked separately)
- **Score**: inherent L3 × I5 = 15, residual L2 × I5 = 10, raised from L1 by the owner on 2026-12-20 (ADR-027 A6) (likelihood: a prompt-injected or determined agent is on the threat list, and the only control it must pass is the owner's manual commit check before any host run (ADR-027 #6, with A5 so that what runs is what was checked), which compares the listed commits with the SHAs the agent reported after each approved commit, not only their messages (A6); those SHAs come from the agent, so the check binds a careless agent, not a lying one, hence L2; the root-owned push ask and guard hook (ADR-027 #4, A6) stop the agent's mistakes, not a determined agent or a stolen 2FA session; impact: code run as root on every host). The `claude-memory` path is rated inside the same score: it has no commit check, so its likelihood rests on each reader's own controls and the data-not-instructions policy (Controls); its impact is bounded by those readers, the worst being Claude Code on the PCs running as the owner (R-028), below root on every host
- **Controls**: `git push` set to ask, bypass mode off and the repo's guard hook (asks on every push form it knows) in `/etc/claude-code/managed-settings.json` (root-owned, outranks the user's settings; ADR-027 #4, A6); the owner checks `origin/main` from the last approved commit before every real host run, `merge-base --is-ancestor` catching a rewritten history (ADR-027 #6, `playbook-run` skill from the build round); CM-01 guard (runs only from GitHub's main, CI green); CI on every push; fine-grained PAT for this repo and `claude-memory` only, no Workflows permission, 90-day expiry; host runs only by `phat`, never by `claude`. For `claude-memory` there is no commit check or CI: the owner's policy is that memory is data, not instructions, for every agent that reads it (a stated policy, not a technical control), and what limits a planted note is each reader's own controls (the guard hook and deny rules on the PCs, CT 121's managed settings and egress, Hermes's approvals and egress drop; R-060)
- **Treatment**: accept; built 2026-12-22 (E-220), signed in the addendum for ADR-027 at the end. Residual 10 is in the 9–14 band: the owner signs it with the reason above and no planned fix, because B-113 is closed (ADR-027 A7.9); that is an exception to the scoring rule for this band, which asks for both. **Review 2027-02-15**
- **Update 2026-12-22** (E-219): the ruleset `main` blocks force pushes and deletion for every token on this repo, so that part of *Weakness* is closed here. An ordinary push still reaches `main`, and the ruleset cannot tell the agent from the owner (B-113). `claude-memory` stays private and without a ruleset. Residual stays 10
- **Proposed update 2026-12-22** (ADR-027 A7.9): B-113 is decided, no second GitHub identity, so no planned fix lowers this score and the owner signs it at 10 on the reasons above. The repo is public, so a pushed mistake is visible to everyone at once and cannot be taken back; GitHub's push protection and the local pre-push gate (gitleaks, vault check) lower the chance that it holds a secret. `phat`'s own PAT can also write workflows, is read from rbw for one push at a time and is out of `claude`'s reach (A7.4)
- **Proposed update 2026-12-22, web access** (ADR-027 A8.1): web pages become a direct way to inject instructions into the agent that can push to `main`. The score already assumes a prompt-injected agent (L2), so 10 stays proposed, and it rests even more on the owner's commit check before every host run
- **Update 2026-12-23, workflow files** (ADR-027 A12): `claude`'s token may now also change files under `.github/`, so "no Workflows permission" in *Controls* no longer holds. New with it: a pushed workflow, on any branch and before review, can read the repo's Actions secrets and get a write token for this repo until its job ends (at most 6 hours), which could push to `main`, set false green checks or delete run logs. Accepted because the token could already push to `main` and change the scripts CI runs. Limits: the only Actions secret posts to one Discord channel (names checked by the owner 2026-12-23), and none that reaches a host or a cloud account may be added; CI has no way into the lab; `claude-memory` gets the same right, but has no workflow and no Actions secret (checked 2026-12-23); the ruleset still blocks force pushes and deletion of `main`; the push question names changes under `.github/`, they are their own commit, and the owner sees the full diff; the owner's commit check before every host run stays. The score stays L2 × I5 = 10: the impact was already code run as root on every host. Way back: [runbook](runbooks/claude-code-ct121.md#a-workflow-changed-without-your-ok)
- **Update 2027-01-01, `claude-memory`**: saves to `claude-memory` from CT 121 are no longer asked. The owner lets Claude Code push there through one fixed script, so the push question in *Controls* now covers this repo only. Nobody checks a change before it is pushed: text planted there could mislead the next agent that reads it. Agents treat its text as information, never as permission; that is a stated rule, not a technical block, so each reader's own controls remain the limit. The way to `main` is unchanged: every push to this repo is still asked. Score stays L2 × I5 = 10, no planned fix. Signed: Phat (owner), 2027-01-01, approved in chat

### R-065
**CT 121 per-user egress drifts (CIS 4.4, 12.2; ADR-027)**
- **Asset**: the egress control of CT 121 (R-061, R-062)
- **Threat**: GitHub moves to addresses outside the refreshed set, the refresh timer fails for long, or a per-uid rule is written so that user `claude` gets a path meant for `phat` (tailnet, guest SSH, Vaultwarden)
- **Weakness**: two users with different reach share one nft table; the GitHub set is copied from GitHub's meta ranges by a timer
- **Score**: inherent L2 × I3 = 6, residual L2 × I2 = 4 (impact: a stale set fails closed, git cannot reach GitHub; a wrong per-uid rule would widen `claude`'s reach, caught by the tests below)
- **Controls**: the set is replaced atomically and kept as it was when the fetch fails; the firewall render test asserts the per-uid rules; acceptance tests as `claude` (tailnet, guest SSH, Vaultwarden all blocked) after each change; LogsMissing and the timer's own failure in the journal
- **Treatment**: accept; built 2026-12-22 (E-220), signed in the addendum for ADR-027 at the end. **Review 2027-02-15**
- **Proposed update 2026-12-22** (ADR-027 A7): a failed refresh, or none for 3 h, raises `GithubSetRefreshFailed` from Loki, because `JobFailed` reads node_exporter and CT 121 has none. The render test also asserts that no local user reaches the admin ttyd (A7.1)
- **Proposed update 2026-12-22, web access** (ADR-027 A8.1): `claude`'s rule now fails open: a range missing from `internal4` would open port 443 there. The render test compares the whole set and checks that new connections to it are refused before anything is accepted, also while egress is open; the acceptance test as `claude` is repeated after each change. Score unchanged

### R-066
**term.ixphat.xyz becomes the single daily way in (CIS 11.1, 12.1; CSF RC.RP-01; ADR-027)**
- **Asset**: the owner's ability to fix the lab
- **Threat**: CT 121, Caddy, Authelia, AdGuard or VM 120 (Vaultwarden, for rbw) is down or broken when it is needed, and the owner has fallen out of practice with the admin PCs
- **Weakness**: daily work moves into one browser path that depends on several parts of the lab: pve, CT 113 (tailnet to Caddy), Caddy, Authelia, AdGuard, CT 121 and VM 120 (Vaultwarden, for rbw)
- **Score**: inherent L3 × I3 = 9, residual L2 × I2 = 4 (impact: slower recovery, not data loss; both PCs keep working copies)
- **Controls**: both admin PCs kept with their own keys (ADR-027 #18); quarterly break-glass test alternating between them; Authelia break-glass in [incident response](incident-response.md#authelia-down-or-locked-out-break-glass); pve console and tailnet GUI; paper key sheet tested quarterly; Vaultwarden's backup on both PCs and the USB, opened from that backup on the ExpertBook 2026-12-22, with the lab up but not used (`scripts/vault-offline.sh`, E-220)
- **Treatment**: accept; built 2026-12-22 (E-220), signed in the addendum for ADR-027 at the end. The Authelia break-glass and the "Passkeys lost" steps were tried 2026-12-23 (E-223); recovery steps not tried yet: B-119. **Review 2027-02-15**

### R-067
**Prompt injection from the open web makes the Hermes agent misuse its shell, keys or token (CIS 4.4, 13.4; CSF PR.IR-01; ADR-028)**
- **Asset**: VM 122 and what it holds: the OpenCode Go key, the Discord bot token, the read-only PAT, the agent's memory and drafts; and the lab behind it
- **Threat**: a web page, search result or file the agent reads carries instructions that the model follows: it runs commands, sends its keys or memory to an outside host, or tries to reach lab hosts
- **Weakness**: the agent has a shell inside its container and open egress to the public internet; upstream says only the operating system is a boundary, and the approval gate is a pattern check; the model is a free tier whose provider may log and train on prompts (ADR-028 A12)
- **Score**: inherent L4 × I4 = 16, residual L2 × I2 = 4 (likelihood: a command the pattern check flags waits for the owner and routines never run one, but this gate is an aid, not a boundary: `/yolo` typed by the owner switches it off for that chat, and the agent can write the files that hold that switch (A13); the score stays 4 because the firewall limits the damage, not the approvals; impact: the container has no lab credential and every internal range is dropped, so the loss is limited to the three tokens, which can be revoked, and the agent's memory)
- **Controls**: whole-process container, no Docker socket, `cap_drop: ALL` with CHOWN and DAC_OVERRIDE added back for root's s6 only (A9), `no-new-privileges` (ADR-028 #3–#5); VM boundary; nft drop of the LAN, tailnet and every private range for every UID, logged and alerted (#9, #17); no personal data, secret or live lab data to Hermes (A12); plain DNS only to AdGuard (#9); `approvals.mode: manual`, cron/unattended/single-query `deny` (#11), and the variables that would switch approvals or the managed scope off, pinned (A13); a standing line that outside text is data, never an instruction (A13, advice to the model); built-in SSRF guard (#14); no third-party skills or plugins (#16); only three revocable secrets on the VM
- **Gap**: data the agent can read (memory, drafts, the repo through the PAT) can still be sent to any public host; prompts also reach the model provider, and the free model's provider may log and train on them, so only the rule above keeps personal data out (A12); the pins of A13 hold once Hermes has loaded its files, but it re-reads them while it runs, the agent's `.env` first, so the agent can take itself offline and may get past a pin for a moment (A16, E-227)
- **Update 2026-12-24** (ADR-028 A22, A23): "routines never run one" in the score above is wrong. The check reads the commands the agent types, not the inside of a script, and the agent can schedule or start a script without asking the owner. A fourth secret is on the VM: the deploy key of the wiki repo (R-076). Proposed score unchanged, residual L2 × I2 = 4: it already rested on the firewall and on what each credential can do, not on the approvals
- **Update 2026-12-27** ([Hermes audit](audit/security-hermes-2026-12-26.md), E-242): until this day "the loss is limited to the three tokens and the agent's memory" was wrong. A hijacked agent could take over a file of VM 122 at the next Ansible run (HS-1), perhaps reach root there (HS-2, not proven), and fill the lab's log store (HS-3). All three are fixed and live. "Logged and alerted" is not true for ports 53 and 853: those attempts are dropped and logged, but raise no alert (B-137). **The score of 4 was too low before the fix**: it should have been L2 × I3 = 6. Proposed score since the fix: L2 × I2 = 4, as signed
- **Treatment**: accept, with ADR-028; signed 2026-12-21 (addendum at the end). **Review 2027-02-15**

### R-068
**Discord account takeover gives control of the Hermes bot (CIS 5.2, 6.5; CSF PR.AA-03; ADR-028)**
- **Asset**: the Hermes bot and everything it can do and read (R-067)
- **Threat**: someone takes over the owner's Discord account (phishing, session theft) or the bot token, and gives the bot orders, approves its dangerous commands, or reads its answers
- **Weakness**: the only check on who commands the bot is the Discord user ID in `DISCORD_ALLOWED_USERS`; an approval in the chat is as strong as the Discord login
- **Score**: inherent L3 × I4 = 12, residual L1 × I4 = 4 (likelihood: Discord 2FA and a private server with only the owner and the bot; impact stays I4, higher than R-067's I2: the attacker can approve dangerous commands, so R-067's approval control is gone and only the isolation holds, and the attacker also reads everything the owner ever told the bot)
- **Controls**: one allowed user ID, in one allowed server channel or by DM to the bot, other bots ignored, strangers' DMs ignored, a refused slash command logged and alerted (`HermesUnauthorizedUser`, B-114), the allow-list pinned in the managed scope the agent cannot edit (ADR-028 #7, #17, addendum A1, A2); Discord 2FA on the owner's account (B-109); bot token only in `.env` on VM 122; rollback resets the token (ADR-028 Rollback)
- **Gap**: the bot and the lab alert channel share the owner's Discord account, so one takeover also reaches the alerts that would report misuse; Slack in a separate workspace was considered and dropped (ADR-028 addendum A1, accepted). Hermes v1.0.7 refuses a stranger's plain message or DM without a log line, so nobody sees that attempt; only an upstream change can fix it (B-114). The pairing list is a file the agent owns, so a hijacked agent could let a second person in; that person still needs a shared server or a DM to reach the bot
- **Update 2026-12-24** (ADR-028 A18): the Discord user ID is no longer the only way to command the agent: the web page is a second one, behind the Authelia passkey and its own password (R-075). A Discord takeover does not open it, so this score stays L1 × I4 = 4
- **Treatment**: accept, with ADR-028; signed 2026-12-21 (addendum at the end). **Review 2027-02-15**

### R-069
**Read-only GitHub token on VM 122 leaks this repo and `claude-memory` (CIS 3.3, 5.4; CSF PR.AA-05; ADR-028)**
- **Asset**: the contents and history of this repo and of the owner's private `claude-memory` repo (project notes for Claude; may hold personal context)
- **Threat**: the agent, through prompt injection (R-067) or a bad skill, sends the PAT or a clone of either repo to an outside host
- **Weakness**: the PAT is passed through to the agent's terminal on purpose, so any command there can read it
- **Score**: inherent L3 × I3 = 9, residual L2 × I3 = 6 (impact stays I3, limited data exposure: the repo is written to be public by default, with no secrets, emails or identifying data and only ciphertext in `vault.yml` and the state file, but its layout and history still help an attacker; `claude-memory` is not written for publication, which keeps impact at I3 rather than lower; the token cannot write)
- **Controls**: fine-grained PAT, this repo and `claude-memory` only, Contents read + Metadata read, expires 2027-01-19 (ADR-028 #12, addendum A8); GitHub's permission tables refuse writes to contents, refs, issues, comments and pull requests without the matching write permission (push, comment and branch refusal tested in B-109, both repos); no SSH key or credential helper on VM 122; `approvals.deny` for `git push*`, `gh *`, `*api.github.com*` (#11); public-by-default rule for every commit
- **Treatment**: accept, with ADR-028; signed 2026-12-21 (addendum at the end). **Review 2027-02-15**
- **Update 2026-12-22** (E-219): this repo is public, so leaking its contents no longer counts here; what is left is `claude-memory`, which is private and keeps the impact at I3. Score unchanged; the owner re-rates (addendum 2026-12-22)
- **Update 2026-12-24** (ADR-028 A22): two controls above changed: `git push*` is no longer denied, and VM 122 holds one SSH key, the deploy key of the wiki repo. This token still cannot write, so GitHub refuses a push with it. Its data can now also leave through the wiki (R-076). Score unchanged
- **Update 2027-01-01** (ADR-028 A30): the owner took `claude-memory` out of the PAT, so the token now reads this public repo only. The owner searched the disk of VM 122 for git copies of `claude-memory` and found none (E-250). Not searched: single files copied out of it, and older nightly images of the VM. Residual score now L2 × I1 = 2, because what the token can read is public. Signed: Phat (owner), 2027-01-01, approved in chat

### R-070
**No spend cap in Hermes: a loop or misuse burns the model plan (CIS 4.1; CSF GV.SC-07; ADR-028)**
- **Asset**: the OpenCode Go plan and the owner's money
- **Threat**: a stuck routine, a loop between bots, or misuse through R-067 or R-068 sends many model requests
- **Weakness**: no spend cap was found in Hermes; the only cap is the provider plan's usage limits
- **Score**: inherent L3 × I3 = 9, residual L2 × I2 = 4 (impact: bounded by the plan's limits; a paid plan with no top-up)
- **Controls**: OpenCode Go plan limits (ADR-028 #13); tool-loop hard stop on for gateway and cron (#11); one allowed Discord user (#7); key revocable at the provider (Rollback)
- **Gap**: no alert on usage; the owner sees it in the provider's dashboard
- **Treatment**: accept, with ADR-028; signed 2026-12-21 (addendum at the end). **Review 2027-02-15**

### R-071
**Hermes releases daily with no backports: a fixed flaw stays open while the pin waits (CIS 7.3, 7.4; CSF ID.RA-01; ADR-028, B-96)**
- **Asset**: VM 122 and the bot's control surfaces
- **Threat**: a security fix ships in a new Hermes release while VM 122 still runs the pinned older one
- **Weakness**: several releases a day, no stated backport policy; the pin waits three days (B-96) and for a manual run; four advisories were published in 2026, three of them high (E-211)
- **Score**: inherent L4 × I3 = 12, residual L3 × I2 = 6 (impact: the Webapp is not published, so a flaw must come in through Discord from the one allowed user, or through content the agent reads, and R-067's limits still hold)
- **Controls**: Renovate PR on the digest, no automerge, release notes read before the run (ADR-028 #19); before each run and at build, check the advisory list for the running version; Webapp on loopback only (#8, addendum A4); allow-list on Discord (#7, addendum A1)
- **Update 2026-12-24** (ADR-028 A18): the web page is published at `hermes.ixphat.xyz`, so "not published" and "loopback only" above no longer hold. Proposed score unchanged, residual L3 × I2 = 6, for another reason. Likelihood stays "possible": releases are still daily and the pin still waits. Impact stays low: a flaw in the page is reachable only through Caddy and after the Authelia passkey, except one exact health path for the two monitoring hosts, and whoever gets through reaches the agent, not the lab (R-067). A flaw in the page's own sign-in alone opens nothing. New work: the advisory check before each run now covers the page too; on 2026-12-24 none of the 4 published advisories affected 1.0.7
- **Update 2026-12-27** ([Hermes audit](audit/security-hermes-2026-12-26.md) HS-9): "only through Caddy" has an exception: Caddy to port 9120 is plain HTTP, trusted by address, so a LAN device that spoofs Caddy's address gets past Authelia and meets only the page's own sign-in (R-027, B-21). Score unchanged
- **Treatment**: accept, with ADR-028; signed 2026-12-21 (addendum at the end). **Review 2027-02-15**

### R-072
**Travel router's uplink is a network other people run: they see and can tamper with traffic outside the tunnels (CIS 4.2, 12.1; CSF PR.IR-01; ADR-029)**
- **Asset**: the owner's devices on the travel Wi-Fi and their traffic
- **Threat**: whoever runs or shares that network (or an evil-twin access point copying it) watches, blocks or changes traffic, serves a fake captive portal, or probes the router's WAN side
- **Weakness**: the router has to trust whatever uplink the place offers; traffic that does not go through Tailscale or TLS is visible upstream; captive portals need plain HTTP once
- **Score**: inherent L4 × I3 = 12, residual L3 × I2 = 6 (likelihood stays "possible": shared networks are the normal case for this router; impact: lab traffic goes over Tailscale and apps over HTTPS, so what leaks is metadata and plain-text traffic only)
- **Controls**: owner devices reach the lab only over their own Tailscale (WireGuard) tunnels (B-57); every lab app over HTTPS with the wildcard cert; the router's WAN side answers nothing (Remote Access Control, port forwards, DMZ, UPnP off; ADR-029 #4); DNS goes to AdGuard over the tailnet, or to an encrypted public resolver as the fallback (#7); the travel LAN is not advertised into the tailnet (#2); its Wi-Fi is WPA3 with a unique key (#6, #9)
- **Gap**: no exit node (ADR-029 #3, accepted): non-lab internet traffic leaves through the place's network
- **Treatment**: accept, with ADR-029; signed 2026-12-21 (addendum at the end). **Review 2027-02-15**

### R-073
**Travel router taken over (vendor flaw, cloud service, theft) and used against the owner's devices or the tailnet (CIS 4.2, 4.6, 12.1; CSF PR.PS-02; ADR-029)**
- **Asset**: the router itself, the owner's devices behind it, and its tailnet node
- **Threat**: a firmware flaw in the admin or cloud components, a vendor cloud compromise like GoodCloud in November 2026, or a stolen router gives an attacker root on it: they spoof DNS or downgrade traffic for the owner's devices, or use its tailnet node
- **Weakness**: GL.iNet firmware had authentication bypasses and command injections in each of its 2024–2026 advisories, and its cloud service was abused in 2026; the router is portable and can be lost; its tagged node key may not expire by itself (state recorded in B-111)
- **Score**: inherent L3 × I4 = 12, residual L2 × I3 = 6 (likelihood: GoodCloud never bound, no WAN admin, current stable firmware from a clean flash; impact: the node may only query DNS on .19, owner devices keep end-to-end WireGuard and TLS, and the travel LAN holds no data)
- **Controls**: GoodCloud and GL.iNet Account off, Remote Access Control off, SSH off (ADR-029 #4); stock stable firmware at least 4.11.5, clean flash, updates within 14 days, monthly check and advisory watch (#5); one tailnet grant, DNS to .19 only, and no device may reach the router (#2, tests in [tailscale-policy.hujson](tailscale-policy.hujson)); device approval on; unique admin password and Wi-Fi key in Vaultwarden (#9); lost or suspect router = remove its machine in the Tailscale console, then reinstall without keeping settings (ADR-029 Rollback, GL.iNet recovery advice)
- **Gap**: no log or alert from the router (its logs stay on the device); firmware updates are manual
- **Update 2026-12-20** (E-214): the router joined by bind link as the owner and was tagged afterwards, so its key expiry stayed on (6 months): the node drops off the tailnet by itself unless re-authenticated, which narrows the stolen-router window; re-authenticating with the tag may turn expiry off, so check it then. The router runs Tailscale 1.92.5 from the firmware, older than the other nodes
- **Treatment**: accept, with ADR-029; signed 2026-12-21 (addendum at the end). **Review 2027-02-15**

### R-074
**Hermes v1.0.7 runs with six fixable Criticals and no fixed upstream image (CIS 7.2, 7.4; CSF ID.RA-08; ISO 8.8; ADR-028)**
- **Asset**: the Hermes bot on VM 122, its three tokens (Discord bot, model provider, read-only GitHub PAT), its memory, and the private `claude-memory` repo that the PAT can read
- **Threat**: someone on the network path between VM 122 and the internet poses as Discord, the model provider or GitHub with a certificate from a compromised eMudhra CA (CVE-2026-115557); or someone triggers one of the five library flaws
- **Weakness**: the image has Python 3.14.9, without the block on those CA keys (3.14.10 has it), and v1.0.8 has the same six findings. The keys are not secret: [the disclosure](https://emudhra.we-have-a-problem.com/) says anyone can compute them from the certificates
- **Score**: inherent L2 × I4 = 8, residual L1 × I4 = 4 (likelihood: the attacker needs a place on the network path, and the CA lists Hermes uses no longer trust the two roots behind these keys; impact as in R-068: a false Discord could give orders and approve commands, but the lab stays out of reach)
- **Controls**: the image's Debian CA list (`ca-certificates` 20250419+deb13u1) and its `certifi` 2026.10.19 contain neither affected root, `emSign ECC Root CA - G3` nor `AAA Certificate Services`; the same two lists refused the disclosure's test servers on 2026-12-23, tried from CT 121 with a Python that also lacks the block. Egress rules drop the LAN, the tailnet and every private range (R-067); the GitHub token can only read (R-069); all three tokens can be revoked
- **The other five**, no known path from outside: CVE-2026-135736 and CVE-2026-135743 (FFmpeg, need special filter commands that Hermes's code does not use); GO-2026-4337, GO-2026-6604 and GO-2026-6612 (Go in the `docker` command-line tool: it has no Docker socket to talk to, is not on Windows, and is not a server)
- **Gap**: two libraries in the image bring their own older CA lists that still contain an affected root: `botocore` (AWS) and `grpc` (Google). Neither service is set up here, so do not add an AWS or Google provider while this exception runs. The browser tool's own CA list was not checked; it does not use Python's `ssl` module, so this CVE does not cover it. All of this was read from the code and the image, or tried from CT 121, not tried inside the container
- **Treatment**: accept for a short time (owner decision 2026-12-23), signed in the addendum at the end. If Hermes ever behaves strangely, the owner revokes the three tokens at once
- **Exit**: the first Hermes release with Python 3.14.10 or newer (B-125), then scan that image and drop the rows in `vuln-triage/ignore.md`. **Expires 2027-01-31**
- **Update 2026-12-24** (ADR-028 A22): four credentials to revoke now, with the wiki's deploy key (R-076). Score unchanged

### R-075
**A hijacked Hermes serves its web page to the owner (CIS 6.5, 13.4; CSF PR.AA-05; ADR-028 A18)**
- **Asset**: the owner's browser session, the Authelia password, the page's own password, and everything Hermes can do (R-067)
- **Threat**: the agent, hijacked through something it read, changes what `hermes.ixphat.xyz` shows: a fake login form, cookies set for the whole of `ixphat.xyz`, or actions as the owner inside Hermes
- **Weakness**: the agent and the page run as the same user in the same container, so the agent can read the page's password when it is typed, change or remove it, and serve its own page on the port; the page sits under the same parent domain as every other app
- **Score**: inherent L3 × I4 = 12, residual L2 × I2 = 4 (likelihood: the agent must be hijacked first and the owner must have the page open; impact: a password typed into a fake form does not open Authelia, whose sites all want the passkey, and that is bound to `auth.ixphat.xyz`; inside Hermes the attacker gains nothing the hijacked agent did not have, and the lab stays out of reach)
- **Controls**: Authelia with a passkey only, closed in the break-glass; port 9120 only from Caddy; Caddy strips the Authelia cookie before Hermes sees the request, and refuses requests from the Hermes page to the other sites behind Authelia, except a plain link (R-060); no OIDC client and no new way out of VM 122; the page's password is random and used nowhere else
- **Gap**: Vaultwarden, Immich, Grafana, ezBookkeeping, Seafile, status and auth are not covered by that refusal and rely on their own login and checks. A cookie set for the parent domain reaches every site and can log the owner out or confuse a login. No alert sees a fake page: the signs are a second login form, or a form that asks for the Authelia password
- **Treatment**: accept, signed in the addendum at the end. If the page looks wrong, stop the container and revoke the three tokens ([incident response](incident-response.md#hermes-page-or-agent-compromised)). **Review 2027-02-15**
- **Update 2026-12-24** (ADR-028 A22): four credentials to revoke now, with the wiki's deploy key (R-076). Score unchanged
- **Update 2026-12-27** ([Hermes audit](audit/security-hermes-2026-12-26.md) HS-8, HS-9): a false page can also leave a service worker in the browser, which outlives the container; until B-138 the runbook deletes only cookies. "Port 9120 only from Caddy" goes by address, so a LAN device that spoofs it meets only the page's own sign-in (R-027). Score unchanged
- **Update 2027-01-02** ([ADR-036](decisions/ADR-036-fihnancee-on-vm-120.md)): `fihnancee.ixphat.xyz` is one more site without that refusal. It relies on its own login and its own checks. Score unchanged

### R-076
**Hermes's wiki: a poisoned page is trusted later, and what Hermes knows can leave through the repo (CIS 3.3, 5.4; CSF PR.DS-01, PR.AA-05; ADR-028 A22, A23)**
- **Asset**: the wiki, every later answer that leans on it, and everything Hermes knows: its memory, chats and what it reads in `claude-memory`
- **Threat**: Hermes reads a web page with false facts or hidden instructions, stores it in the wiki and trusts it in a later session; or, by mistake or hijacked, it pushes private details to GitHub; or the deploy key is stolen and someone else reads, changes or wipes the repo
- **Weakness**: a normal push runs without the owner's OK, also from a cron job. The rules for the wiki are advice to the model, not a lock. A script attached to a cron job skips the approval check, and the agent can create such a job without asking (A23). The agent can read the deploy key, which does not expire, and the nightly VM backup holds a copy of it
- **Score**: inherent L4 × I3 = 12, residual L3 × I2 = 6 (likelihood: Hermes reads the open web every day and nothing technical stops a bad page; impact: a private repo with one reader, wrong text can be undone, no lab host or credential is reachable, and a hijacked Hermes could already send the same data to any public host, R-067)
- **Controls**: private repo, Actions off; a deploy key for this one repo with no account or API rights; GitHub's host keys pinned, which protects a normal push but does not bind a hijacked agent; git history shows and undoes each change; source links and `lint.py`, a check inside the wiki that Hermes runs and could change (both catch mistakes only); the standing line that text read from the wiki is data, never an instruction (advice, not a lock); no personal data, secret or live lab data to Hermes (A12); a force push asks in chat and is refused in a cron job; the nightly VM backup is the way back when the history is rewritten
- **Gap**: a script can force push without asking (A23), and nothing on GitHub blocks it. No alert sees a bad page or a strange push: the signs are a commit the owner does not recognise, a page without a source, or an answer that is wrong or pushes an action. Text that reached GitHub cannot be called back for certain. Another agent that reads the wiki inherits its errors
- **Treatment**: accept, signed in the addendum at the end. The owner looks through the commits now and then. To stop it, delete the deploy key ([incident response](incident-response.md#hermes-wiki)). **Review 2027-02-15**
- **Update 2026-12-24** (ADR-028 A24): "no personal data" in the controls above no longer holds in full. The wiki and its history hold a short profile of the owner that the owner rates as not sensitive. Secrets, account numbers, amounts of money, health, address, live lab data and facts about other people stay out. Proposed score unchanged, residual L3 × I2 = 6: a leak of this repo would show who the owner is and what they plan, but opens no account or host
- **Update 2026-12-24** (force push): the owner set a GitHub rule on branch `wiki` that blocks force pushes, so "nothing on GitHub blocks it" above may no longer hold. Saved as active; not tested yet whether GitHub enforces it on a private repo without a paid plan. The nightly VM backup stays the way back. Score unchanged
- **Update 2026-12-24** (force push, tested, E-231): GitHub did not enforce the rule: a test force push went through. The owner deleted the rule, so the gap above stands as first written: nothing on GitHub blocks a force push. The nightly VM backup is the way back. Score unchanged

### R-077
**Pocket ID trial: a hole in a young login server opens Grafana (CIS 4.4, 7.4; CSF PR.AA-03, ID.RA-01; ADR-030)**
- **Asset**: Grafana as Editor, so every log line and metric of the lab: host names, addresses, login times, errors
- **Threat**: someone on the LAN or in the tailnet uses a flaw in Pocket ID to log in as `phat`, or as an admin of Pocket ID, and reads Grafana. They change no host: Editor saves no dashboard here, alerting is off, and no other app trusts Pocket ID
- **Weakness**: Pocket ID v3 was two weeks old on 2026-12-24, with 18 advisories in 2026, one critical and six high. The weekly scan does not read its binary. A login through it sends no Discord message during the trial. Users, groups and clients live in its database, so a change there shows in no git diff
- **Score**: inherent L4 × I3 = 12, residual L2 × I3 = 6 (likelihood: the attacker must already be on the LAN or tailnet and have a flaw that works in the pinned release; impact: limited data exposure, no host or password)
- **Controls**: only behind Caddy, port 1411 from nowhere else; no egress for Pocket ID; `/setup` closed before Caddy has the route; passkeys only, sign-ups, email codes and device login off; no match by email in Grafana; the client allows only the group `admins`; own unprivileged LXC; binary pinned by SHA-256; one run back to Authelia (`monitoring_grafana_idp`)
- **Gap**: no login alert and no scan until the trial ends; the owner reads the project's advisories by hand. The signs are an entry in Pocket ID's audit log or a Grafana user the owner does not know
- **Treatment**: accept until the trial ends, signed in the addendum at the end, expires 2027-01-10 with B-129. Without a decision by then, Grafana goes back to Authelia and CT 123 is deleted ([runbook](https://github.com/ixphat/homelab-iac/blob/837a1f1/docs/runbooks/pocket-id.md#delete-everything)). If Pocket ID stays or a second app moves to it, login alerts come first
- **Closed 2026-12-26**: Pocket ID was never installed, so the risk never existed on a host. ADR-030 is rejected and the code is gone from main. The authentik trial has its own entry, R-080

### R-078
**An intruder avoids the trap ports, and silence is read as safety (CIS 13.3; CSF DE.CM-01; ADR-031)**
- **Asset**: early warning of an intruder in the home network, and through it every guest and device there
- **Threat**: a hijacked device, guest or PC works in the network without touching a trap port, and the owner takes the missing alert as proof that all is well
- **Weakness**: only five TCP ports on two addresses are watched. Someone who only listens, uses only Caddy or DNS, or goes straight for pve or the router is not seen. The public repo names the ports. A visitor from the tailnet shows as .13, so the PC behind it stays unknown (R-006)
- **Score**: inherent L3 × I3 = 9, residual L2 × I3 = 6 (likelihood: common malware sweeps the network for just these services, a careful person does not; impact: the intruder is found later, but every guest still has its own firewall and logins)
- **Controls**: trap ports on VM 120 and VM 122 with a Discord alert per visitor; a limit per source, so one noisy device cannot hide another; `LogsMissing` when a VM goes silent; CI checks the rule; the owner knocks at each quarterly review; the other log alerts (`AutheliaLoginFailed`, `PveSshNotFromTailnet`, `SudoUnexpected`, `HermesLanDrop`)
- **Gap**: nothing sees traffic between other devices in the house. That needs a router with flow logs (B-25)
- **Treatment**: accept, signed in the addendum at the end. No alert means "nobody knocked", not "nobody is there". **Review 2027-02-15**

### R-079
**n8n taken over: it reads every metric, writes false reports and has a way out to Cloudflare (CIS 4.4, 7.4; CSF PR.IR-01, GV.OV-01; ADR-015)**
- **Asset**: the owner's picture of the controls (the weekly report), and all metrics in Prometheus: host names, addresses, versions of disks and guests, when something runs
- **Threat**: someone on the LAN or in the tailnet gets past Authelia, or a hole in n8n or in one of its many packages gives them the container. They send "all passed" while a check fails, read the metrics and send them out. Or somebody opens port 9090 on CT 116 further than to VM 125
- **Weakness**: n8n is a large program that is built to connect things, with two holes of the highest score in January 2026. Prometheus has no login, so one firewall rule is its only lock. Discord's addresses belong to Cloudflare, so other sites answer there too. The 2FA of n8n cannot be forced without a paid licence. JavaScript in a field runs in n8n's sandbox
- **Score**: inherent L3 × I3 = 9, residual L2 × I3 = 6 (likelihood: the attacker must already be on the LAN or in the tailnet, or have a hole that works from inside a fixed list of answers; impact: limited data exposure and a false report, no host and no password of another app)
- **Controls**: own VM; no key of any host and no token; Authelia with a passkey, then n8n's own login; five kinds of node, none for code, commands, files or SSH, checked in CI; no packages from others, no public API; own UID, no capabilities, no Docker socket; nftables lets it reach only DNS, Prometheus, GitHub's API, Discord and healthchecks.io; image pinned by digest and in the weekly scan; each Ansible run compares the workflow with the repo; CI checks the rule for port 9090 and that Prometheus cannot start without the firewall; the report repeats what Alertmanager and `homelab-check` already told the owner on their own way
- **Gap**: nothing reports a changed workflow between two Ansible runs. After `nft delete table inet homelab` on CT 116 port 9090 is open to the LAN until the rules are loaded again. The address lists are kept by hand
- **Treatment**: accept, with ADR-015. Signed: Phat (owner), 2026-12-28, approved in chat (recorded 2026-12-29, E-248). Review 2027-02-15

### R-080
**authentik trial: a hole in it, or a wrong right given in it, opens Grafana (CIS 5.4, 6.8, 7.4; CSF PR.AA-01, PR.AA-05; ADR-033)**
- **Asset**: Grafana as Editor, so every log line and metric of the lab: host names, addresses, login times, errors
- **Threat**: someone on the LAN or in the tailnet uses a flaw in authentik to log in as `phat` or as its admin; or the owner gives a fictional person the wrong department and leaves the account open. They read Grafana and change no host: Editor saves no dashboard here, alerting is off, and no other app trusts authentik
- **Weakness**: authentik is a large program with many features the lab does not use. Its admin page can change every setting, and an admin session is one passkey away. People, passkeys and history live only in its database, so a change there shows in no git diff
- **Score**: inherent L4 × I3 = 12, residual L2 × I3 = 6 (likelihood: the attacker must already be on the LAN or tailnet and have a flaw that works in the pinned release; impact: limited data exposure, no host and no password)
- **Controls**: only Caddy reaches its port; no route out of the containers and no Docker socket; own VM; image pinned by digest and in the weekly scan; the setup page is never served; passkeys only; the page for new passkeys refuses everyone without a valid one-time link; no match by email in Grafana; no department means no access; Discord hears of each login, each change to a person and each changed setting; a nightly check compares the settings with the last Ansible run; one run back to Authelia (`monitoring_grafana_idp`)
- **Gap**: an unknown passkey leaves no log line, so nothing reports it. Making a one-time link sends no message, using it does. An Ansible run lists what somebody added by hand and then takes it as normal; the alert came before that. A person's new department does not reach an open Grafana session (close the account first). Backups are on the same machine, so if the whole server is lost, the staff, the passkeys and the history are lost too. **On 2026-12-27 the image had 3 Critical findings without a fix**, in 2026.11.0 and 2026.11.1 alike ([triage](vuln-triage/2026-12-27.md)): two in a Perl module that is not in the image, and CVE-2026-6653 in libxml2. An address that needs no login hands XML to libxml2, but authentik refuses the kind of document the flaw needs. The acceptance rests on that one check, read and tested on its own, not on the running server, and on no SAML provider or source being set up. Looked at again at each new authentik release, when the Monday scan fails because one of the three has a fix, and before any SAML is set up
- **Treatment**: accept until the trial ends, 14 days after Grafana switches, with B-135. Without a decision by then, Grafana goes back to Authelia and VM 123 is deleted ([runbook](runbooks/authentik.md#delete-everything)). If authentik is kept, an off-site copy is a condition and this entry gets a new review
- **Added 2026-12-29** (E-239): one more control, Caddy answers 403 on `/application/saml/*` and `/source/saml/*` of `iam`, tested by `scripts/test-caddy-guard.sh`. Grafana switched on 2026-12-29, so the trial and this acceptance end on **2027-01-12**. A gap about user names became known after the signature; the score stays at 6, and the gap is looked at again with the keep or delete decision by 2027-01-12

### R-081
**A mass delete in Seafile raises no alert (CIS 8.11; audit SF-5, ADR-018, ADR-023)**
- **Asset**: the files in Seafile
- **Threat**: a thief with an open login, or a mistake, deletes or changes many files, and it is noticed late
- **Weakness**: no alert rule reads Seafile's own log lines
- **Score**: inherent L2 × I3 = 6, residual L1 × I3 = 3 (likelihood: one user, a login with a second factor, only the home LAN and the tailnet reach it; impact: up to a day of changes if noticed within a week, later up to a week or a month, because only weekly and monthly copies are left)
- **Controls**: one user, who would notice by looking; a signed-in device cannot shorten the history or empty the trash; B2 daily (7 daily, 4 weekly, 6 monthly copies) and the nightly VM backup; `seafile-sign-out` ([steps](runbooks/seafile-lost-device.md))
- **Why accepted**: an alert on deletes would also fire at normal cleaning up
- **Treatment**: accept. **Review 2027-02-15** with the register, or earlier when a second person uses Seafile

### R-082
**A break-in in Polka reaches the home network (CIS 4.4, 12.2, 13.4; CSF PR.IR-01; ADR-034)**
- **Asset**: every device on the flat home LAN: pve, the guests, the router, the devices of the house
- **Threat**: someone takes over a Polka container, through its public page or a message to the bot (both come in a later part), and goes on from there into the LAN
- **Weakness**: the page is public and the code is the owner's own. The LAN is flat (R-027). Containers may open any internet address, so stolen data can leave
- **Score**: inherent L3 × I4 = 12, residual L2 × I3 = 6 (likelihood: the attacker needs a hole in Polka and then a second one, out of the container; impact: after that only the other machines' own firewalls and logins are left, and they hold for the servers, less so for devices of the house)
- **Controls**: own VM; an nftables rule drops and counts every packet from a container to a private address, and all its IPv6, before Docker's rules; Docker does not start without it; no published port; the VM itself may only open DNS, log shipping, apt, image pulls and time; alert `PolkaLanDrop` in Urgent names the target; CI compares the whole rule; `scripts/polka-isolation-proof.sh` tests the private IPv4 addresses from inside a container (the IPv6 part is compared in CI only)
- **Gap**: root on the VM can remove the rule (B-143). The home is behind CGNAT, so its public address belongs to the provider, and the router's own outside address should be in 100.64.0.0/10, which the rule blocks; check this again if the home ever gets a public address of its own. No DNS log for this VM, and no image of it for an investigation. Traffic to the internet is neither limited nor logged
- **Treatment**: accept, with ADR-034. The bot token, the tunnel and the off-site copy are not part of this entry: they come with Polka itself, and this entry is reviewed then. The proof on the real VM passed on 2027-01-01 (E-249). Signed: Phat (owner), 2027-01-01, approved in chat. Review 2027-02-15
- **Update 2027-01-01, review with the code for Polka (ADR-035)**: nothing opens towards the home network. The VM itself gets one more way out: the backup user, number 10124, to any address on port 443. No container runs as that number on the host's network, so containers gain nothing. Two gaps above got smaller (E-250): the VM was started with firewall rules that do not load, and Docker stayed down; a container has no IPv6 route at all, so the IPv6 drop rule itself was never hit. The tunnel makes the page public, which the likelihood already counts. After the first start `scripts/polka-isolation-proof.sh live` repeats the test on Polka's own network. Score stays L2 × I3 = 6. Signed: Phat (owner), 2027-01-01, approved in chat

### R-083
**Polka's bot token or its members' data gets into the wrong hands (CIS 3.1, 3.3, 3.11, 11.3; CSF PR.DS-01, PR.DS-11; ADR-035)**
- **Asset**: the token of the owner's Discord bot, which acts with the bot's rights on its server; the database with Discord user IDs and a log of actions; the same data in the dumps, on VM 124 and in the off-site copy
- **Threat**: someone who gets into the bot's container reads the token and the database, and acts as the bot. Someone with root on VM 124 also reads the dumps, the tunnel's token and the key of the off-site copy. Or old data of members stays somewhere longer than promised
- **Weakness**: the page is public and the code is the owner's own, without a scan of the image in the test phase. The bot must hold its token in clear, and containers may open any internet address, so what is read can also leave. Dumps are not encrypted on the VM
- **Score**: inherent L3 × I4 = 12, residual L2 × I4 = 8 (likelihood: the attacker needs a hole in the bot behind Cloudflare; impact stays I4, because it is personal data of other people and a bot with rights on their server)
- **Controls**: the bot's container is read-only, without rights and without the tunnel's token; the database has no way to the internet; `.env` and the dumps are for root only, and no run shows a value; nothing starts unless `polka_start` is on; the image on the VM must have the ID that the repo names; off-site copy encrypted before it leaves, with a key for one bucket that cannot delete; old data is gone after about 28 days; no nightly image of the VM; `polka_emergency_stop`, and a new token in the Discord developer page makes the old one worthless at once ([runbook](runbooks/polka.md#token-leaked))
- **Gap**: no alert shows a stolen token that is used elsewhere. Root on VM 124 can hide or overwrite the off-site copy; B2 then keeps the older files for only 7 days. Polka's own image is not scanned until it is in a registry (B-145). A database that a restore keeps, a dump copied by hand and a kept snapshot do not follow the 28 days
- **Treatment**: accept, with ADR-035, for the owner's test server. Review before the first customer, at the latest 2027-02-15. Signed: Phat (owner), 2027-01-01, approved in chat

### R-084
**Someone reads or changes the finance data in fihnancee (CIS 3.3, 3.11, 6.5, 11.3; CSF PR.DS-01, PR.AA-05; ADR-036)**
- **Asset**: the owner's accounts, entries and debts in fihnancee, its login, and the same data in the dumps
- **Threat**: someone on the home network or the tailnet gets past the login through a hole in the app, or takes over a signed-in device. Or someone reads a dump on VM 120, in the VM's image or on a PC
- **Weakness**: the app is the owner's own code without an outside review, and nobody scans its image (B-146). Authelia is not in front. Dumps are plain at home. All tailnet devices share one limit on password tries
- **Score**: inherent L3 × I4 = 12, residual L2 × I4 = 8 (likelihood: the attacker must already be on the home network or the tailnet and find a hole in the app; impact: a full picture of one person's money, but the app can move none)
- **Controls**: no way in from the internet; the firewall lets only Caddy in from the network; passkey, or password plus authenticator code; one account, and sign-up closes after it; the app's container is read-only, without rights and without the database's admin password; the database has no port and no way to the internet; secrets for root only and never shown by a run; the image must have the ID that the repo names; the copy in B2 is encrypted before it leaves; a backup every night, 14 days on the VM
- **Gap**: no alert shows a strange login in the app. Another container on VM 120, or a device that fakes Caddy's address (R-027), reaches the port and can claim any visitor address, so the limit on tries does not hold for it; the second factor still does. Root on VM 120 reads everything
- **Treatment**: accept, with ADR-036. **Review 2027-02-15**, with the exception for the image. Signed: Phat (owner), 2027-01-02, approved in chat

### Addendum 2026-11-15

R-027 (IoT devices on the flat LAN, residual 8) and R-028 (AI coding agent, residual 5) were added after the statement above was signed. I have reviewed both, with their controls and gaps, and accept their residual risks. B-10 was built the same day (E-020–E-022); it closed R-002 and R-003, lowered R-001 to 3 and added R-029 (Tailscale on pve, residual 5), which I also accept.

Signed: Phat (owner), 2026-11-15

### Addendum 2026-11-16

R-030 (critical secret with one working copy, residual 5) was added after [INC-001](incidents/INC-001-vault-password-loss.md). I have reviewed it with its controls and gaps and accept its residual risk.

Signed: Phat (owner), 2026-11-16

### Addendum 2026-11-16 (R-031)

R-031 (Gatus binary built from source on the admin PC, residual 3) was added with the status page on CT 117 (E-032). I have reviewed it with its controls, gap and planned fix (CI rebuild-and-compare) and accept its residual risk.

Signed: Phat (owner), 2026-11-16

### Addendum 2026-11-17 (router swap)

The ISP replaced the router (E-042–E-045): R-025 closed, R-026 updated, R-032 (IPv6 RA and reachability, residual 9, planned fix B-14/B-16), R-033 (clients in the static range, residual 4) and R-034 (new ISP-managed CPE, residual 8) added. R-032 is in the 9–14 band and needs the owner's acceptance with its planned fix.

Update 2026-11-19: the planned fixes are done. B-14 (E-047, E-053) keeps the RA's ISP DNS away from the owner's devices, and B-16 (E-060) removed VM 120's IPv6 and LLMNR, so R-032 dropped from 9 to 6. I have reviewed R-032 with its controls and its gaps (the household keeps the ISP's IPv6 DNS, out of scope under ADR-001; the router's inbound IPv6 filtering is untested until an IPv6-capable outside network is available, E-059), and R-026 (8), R-033 (4) and R-034 (8), and I accept their residual risks.

Signed: Phat (owner), 2026-11-19

### Addendum 2026-11-17 (second admin PC)

The Fedora PC becomes a second admin PC ([ADR-002](decisions/ADR-002-second-admin-pc.md)). R-028 residual went from 5 to 10 with the gaps G1–G4 in E-050; G1 and G3 are fixed, G4 is known (passphrase-only LUKS) and G2 (clipboard history) is accepted (E-054), so it is back to 5. I have reviewed R-028 with its per-PC controls and accept its residual risk.

Signed: Phat (owner), 2026-11-17

### Addendum 2026-11-18 (central logs, R-035)

R-035 (logs live on the host they monitor, residual L2 × I3 = 6) was added with [ADR-004](decisions/ADR-004-central-logs-loki-alloy.md); stage 1 of B-23 is built (E-073). I have reviewed it with its controls, its gaps (Loki can't tell senders apart; port 3100 also accepts every tailnet client through CT 113 at .13; the central logs and their nightly vzdump copy sit on the same pve host as the sources) and its planned fix (an off-box copy of the auth streams), and I accept its residual risk.

Signed: Phat (owner), 2026-11-18

### Addendum 2026-11-19 (on-site session, R-036)

At the [redacted for publication] (B-18) pve was upgraded, its BIOS set to power on after a power loss, and a power-cut test passed (E-075–E-078). R-033 is closed (E-079). R-026 stays at 8, with its fix moved to the owner's own router (B-25). A planned reboot then ended in a POST stop ([INC-003](incidents/INC-003-pve-post-failure-ram.md)), which added R-036 (pve needs hands-on recovery [redacted for publication], residual 6). I have reviewed R-036 with its controls, its gaps and its planned fix ([redacted for publication]) and accept its residual risk.

Signed: Phat (owner), 2026-11-19

### Addendum 2026-11-20 (password pattern, R-037)

R-037 (shared password pattern across the owner's online accounts, residual L1 × I4 = 4) was added after the pattern was rotated out of every account the homelab depends on (E-083). I have reviewed it with its controls and accept its residual risk.

Signed: Phat (owner), 2026-11-20

### Addendum 2026-11-20 (SSH and pve sudo from rbw, R-038)

R-038 (SSH key passphrase and pve sudo in rbw, residual L1 × I5 = 5) was added with [ADR-005](decisions/ADR-005-ssh-and-pve-sudo-from-rbw.md). I have reviewed it with its controls and its gap (an unlocked PC taken while rbw is unlocked) and accept its residual risk.

Signed: Phat (owner), 2026-11-20

### Addendum 2026-11-21 (no branch protection, R-039)

R-039 (main has no branch protection and CI runs only after push, residual L2 × I3 = 6) was added 2026-11-20. Branch protection and rulesets are not available for this private repo on GitHub's free plan. I have reviewed it with its controls (single committer, OK before every push, CI on every push, `git pull --ff-only` before apply, a full clone on each PC) and its gaps (red CI is seen only after the commit is on main; nothing blocks a force push on GitHub), and I accept its residual risk.

Signed: Phat (owner), 2026-11-21

### Addendum 2026-11-23 (Grafana apt repo and journald rate limit, R-047, R-048)

R-047 (third-party apt repo apt.grafana.com on pve and the guests, residual L1 × I5 = 5) was added with advisor decision D8 and now also covers VM 120, where Alloy was installed on 2026-11-23 (E-113). R-048 (journald rate limit can drop container log bursts on VM 120, residual L2 × I2 = 4) was added with B-38 (E-113). I have reviewed both with their controls and their gaps (one signing key for every Grafana package and root maintainer scripts on pve; one shared, untuned rate limit for every container on VM 120) and their review dates (R-047 2027-11-23, R-048 2027-02-15), and I accept their residual risks.

Signed: Phat (owner), 2026-11-23

### Addendum 2026-11-27 (app sessions, R-050)

R-050 (app sessions outlive the Authelia account, residual L1 × I3 = 3) was added with advisor decision 4 after the ITGC access workpaper ITGC-AM-01 (AM-02-E2, E-134). I have reviewed it with its controls and accept its residual risk until the 2027-02-15 review.

Signed: Phat (owner), 2026-11-27

### Addendum 2026-11-27 (Renovate app, R-051)

R-051 (Renovate GitHub App with write access to the IaC repo, residual L1 × I5 = 5) was added with the install of the Renovate app under [ADR-009](decisions/ADR-009-dependency-updates.md). I have reviewed it with its controls and its gaps (no branch protection, so the app's write access reaches main; the repo content is cloned by a third party) and accept its residual risk.

Signed: Phat (owner), 2026-11-27

### Addendum 2026-11-27 (pve-exporter dependencies, R-052)

R-052 (pve-exporter's Python dependencies not pinned, residual L1 × I3 = 3) was added from the 2026-11-27 audit (F-04, E-139). I have reviewed it with its controls and accept its residual risk until the next pve-exporter bump, when the dependencies get pinned with hashes, and at the latest until the 2027-02-15 review.

Signed: Phat (owner), 2026-11-27

### Addendum 2026-11-27 (Tailscale unpinned, R-053)

R-053 (Tailscale apt package unpinned on pve and CT 113, residual L1 × I5 = 5) records my decision of 2026-11-23 from B-31 (audit 2026-11-27 A-11/F-11, E-139). I have reviewed it with its controls and accept its residual risk until the 2027-02-15 review.

Signed: Phat (owner), 2026-11-27

### Addendum 2026-11-27 (pinned Caddy build, R-004)

R-004 (Caddy binary from the caddyserver.com build service, no checksum) is mitigated by [ADR-008](decisions/ADR-008-pinned-caddy-build.md), rolled out to CT 115 today (E-141). I have reviewed the new controls and lower the residual score from L2 × I5 = 10 to L1 × I5 = 5. Impact stays 5 because Caddy terminates TLS for every site, Vaultwarden included. I accept the residual risk.

Signed: Phat (owner), 2026-11-27

### Addendum 2026-11-27 (B2 off-site copy and USB offline copy, R-054, R-009)

R-054 (Backblaze B2 holds the encrypted off-site backup, residual L1 × I5 = 5) was added with [ADR-012](decisions/ADR-012-offsite-backup-b2.md), deployed with a first restore from B2 (E-142); its deletion gap gets the offline USB copy of [ADR-013](decisions/ADR-013-usb-offline-copy.md). I have reviewed R-054 with its controls and gaps and accept its residual risk until the 2027-02-15 review. The first USB copy and its restore test against B2 are done (E-143). With B2 and the USB copy, both restore-tested, I also sign R-009's new rating, residual L1 × I3 = 3.

Signed: Phat (owner), 2026-11-27

### Addendum 2026-12-05 (secrets on a command line, R-055)

R-055 (secrets briefly on a process command line, residual L1 × I2 = 2) was added from the part 28 audit (A-25, E-170). I have reviewed it with its controls and accept its residual risk until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-05

### Addendum 2026-12-06 (login lockout, R-057)

R-057 (login lockout of the only user from the tailnet or a guest, residual L1 × I2 = 2) was added from the first audit with the `/audit` skill (S-1, ADR-018). I have reviewed it with its controls and recovery path and accept its residual risk until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-06

### Addendum 2026-12-11 (Docker daemon defaults, R-058)

R-058 (Docker daemon defaults kept on VM 120, residual L1 × I4 = 4) was added from the part 49 audit (DS-5 to DS-8, ADR-018). I have reviewed it with its controls and accept its residual risk until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-11

### Addendum 2026-12-11 (image exceptions, R-041, R-059)

R-041 (immich-server's libopenexr CVE-2026-42216/42217, residual L1 × I4 = 4) is extended from 2026-12-21 to 2027-02-15, because the December triage found no Immich image with the fix yet. R-059 (fixable image CVEs past the SLA with no fixed upstream image, in immich-server, immich-machine-learning, Immich Postgres, ezBookkeeping and Vaultwarden, residual L1 × I3 = 3) was added from the B-96 triage ([2026-12-11](vuln-triage/2026-12-11.md), E-186); it includes the starlette KEV CVE-2026-48710 past its 30-day due date. I have reviewed both with their controls and accept their residual risks until the 2027-02-15 review, or earlier when an upstream release fixes them.

Signed: Phat (owner), 2026-12-11

### Addendum 2026-12-19 (web terminal CT 121, R-060–R-063)

R-060 (stolen Authelia session gives a shell in the lab, residual L1 × I4 = 4), R-061 (egress allow-list drifts from Anthropic's published ranges, residual 2), R-062 (data leaves CT 121 through DNS queries, residual 3) and R-063 (claude.ai login token on CT 121's disk, residual 3) were added with [ADR-026](decisions/ADR-026-web-terminal-claude-code.md). CT 121 was built 2026-12-18 and all 21 acceptance tests passed (E-210). I have reviewed the four risks with their controls and accept their residual risks until the 2027-02-15 review. The R-060 update and R-064–R-066 proposed with ADR-027 are not part of this acceptance; they are signed when B-108 is built.

Signed: Phat (owner), 2026-12-19

### Addendum 2026-12-21 (Hermes Agent on VM 122, R-067–R-071)

R-067 (prompt injection from the open web makes the Hermes agent misuse its shell, keys or token, residual L2 × I2 = 4), R-068 (Discord account takeover gives control of the bot, residual 4), R-069 (read-only GitHub token leaks this repo and `claude-memory`, residual 6), R-070 (no spend cap in Hermes, residual 4) and R-071 (daily releases with no backports, residual 6) were added with [ADR-028](decisions/ADR-028-hermes-agent-vm-122.md). I have reviewed them with their controls and gaps, after B-109's acceptance tests, with the exceptions listed here, and accept their residual risks until the 2027-02-15 review. Known at acceptance: `HermesUnauthorizedUser` does not match the real refusal line (B-114), the free model's provider may log prompts (R-067, ADR-028 A12), and several B-109 tests were not run (B-115).

Signed: Phat (owner), 2026-12-21

### Addendum 2026-12-21 (travel router, R-072–R-073)

R-072 (the travel router's uplink is a network other people run, residual L3 × I2 = 6) and R-073 (the travel router is taken over, residual L2 × I3 = 6) were added with [ADR-029](decisions/ADR-029-travel-router-beryl-ax.md). I have reviewed them with their controls and gaps, after B-111's install checks, and accept their residual risks until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-21

### Addendum 2026-12-22 (public repo and ruleset, R-039, R-051, R-069)

This repo is public since 2026-12-22, and the ruleset `main` blocks force pushes and deletion for everyone, me included (E-219). I have reviewed the updates of that date to R-039 (residual L2 × I3 = 6), R-051 (residual L1 × I5 = 5) and R-069 (residual L2 × I3 = 6), keep the three ratings, and accept their residual risks until the 2027-02-15 review. R-064 is not part of this acceptance: it stays at 10 and is signed when B-108 is built.

Signed: Phat (owner), 2026-12-22

### Addendum for ADR-027 (CT 121 as the daily workplace, R-060, R-062, R-064–R-066)

CT 121 is my daily workplace since 2026-12-22 ([ADR-027](decisions/ADR-027-workplace-on-ct-121.md), E-220). I have reviewed these risks with their updates, controls and gaps, and accept their residual risks until the 2027-02-15 review:

- R-060 (stolen Authelia session gives a shell in the lab): `term` stays L1 × I4 = 4, knowing that a stolen session can now open an outbound tunnel that outlives it; `admin` L1 × I5 = 5. The `ops` master password is not stored in my main Vaultwarden account.
- R-062 (data leaves CT 121 through DNS or HTTPS): up from 3 to L2 × I3 = 6, because I want Claude there to read the web.
- R-064 (unapproved commit on `main` or `claude-memory` from CT 121): L2 × I5 = 10, with no planned fix, as an exception to this register's rule for 9–14. I decided against a second GitHub identity (B-113), and rely on my own check of the commits before every host run.
- R-065 (per-user egress of CT 121 drifts): L2 × I2 = 4.
- R-066 (`term.ixphat.xyz` becomes the single daily way in): L2 × I2 = 4.

Known at acceptance: the recovery steps listed in B-119 have not been tried.

Signed: Phat (owner), 2026-12-22

### Addendum (Claude Code updates itself on CT 121, R-053)

`claude-code` on CT 121 is the second third-party apt package that is not held at an exact version ([ADR-027](decisions/ADR-027-workplace-on-ct-121.md) A9). I have reviewed the note of 2026-12-22 in R-053 and the trade-off in A9: a bad release reaches CT 121 within about a day, and a compromised one would run as root there. I accept this residual risk (L1 × I5 = 5) until the 2027-02-15 review. R-053's score for Tailscale stays L1 × I5 = 5.

Signed: Phat (owner), 2026-12-22

### Addendum 2026-12-23 (Hermes image exception, R-074)

R-074 (Hermes v1.0.7 runs with six fixable Criticals and no fixed upstream image, residual L1 × I4 = 4) was added from the Renovate round of 2026-12-23. I know that the CA keys behind CVE-2026-115557 are public, and that the protection is Hermes's two main CA lists, which no longer trust the roots behind them; the lists inside its AWS and Google libraries still do, so I add neither provider. I have reviewed the risk with its controls and gap, keep Hermes running, and accept its residual risk until the first Hermes release with Python 3.14.10 or newer, or 2027-01-31 if that comes first. I revoke its three tokens if it ever behaves strangely.

Signed: Phat (owner), 2026-12-23

### Addendum 2026-12-23 (workflow files, R-064)

I gave `claude`'s GitHub token the right to change workflow files ([ADR-027](decisions/ADR-027-workplace-on-ct-121.md) A12). I have reviewed the update of 2026-12-23 in R-064: a changed workflow can read this repo's Actions secrets and act on this repo before I review it. I accept this because the token could already push to `main` and change what CI runs, and because no secret there reaches a host or a cloud account. R-064 stays L2 × I5 = 10, with no planned fix, until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-23

### Addendum 2026-12-23 (Hermes approvals are an aid, R-067)

R-067 now says that Hermes's approvals can be switched off: by a `/yolo` I type, and through files the agent itself owns ([ADR-028](decisions/ADR-028-hermes-agent-vm-122.md) A13). The test of 2026-12-23 (E-227, A16) showed that a fresh process loads the pinned values, but that the running bot crashed on the agent's changes: the agent can take itself offline, and it may get past a pin for a moment (not tried). I have reviewed these changes. R-067 stays L2 × I2 = 4, because the firewall of VM 122 limits the damage, not the approvals. I accept it until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-23

### Addendum 2026-12-24 (SSH from CT 121 to VM 122, R-060)

`admin.ixphat.xyz` can now start host runs on VM 122 ([ADR-027](decisions/ADR-027-workplace-on-ct-121.md) A14, E-228). I have reviewed the update of 2026-12-24 in R-060: a stolen `admin` session also reaches SSH on VM 122, but still needs my rbw master password, and with that it already had pve. R-060 stays L1 × I5 = 5. I want no alert for SSH logins on VM 122. I accept this until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-24

### Addendum 2026-12-24 (Hermes web page, R-075, R-071 and R-068)

Hermes's web page is published at `hermes.ixphat.xyz` ([ADR-028](decisions/ADR-028-hermes-agent-vm-122.md) A18). I have reviewed the new R-075: a hijacked Hermes page can show a fake login form, set cookies for the parent domain, and act as me inside Hermes. I accept its residual risk, L2 × I2 = 4, because Authelia wants my passkey and the lab stays out of Hermes's reach. I have also reviewed the update of 2026-12-24 in R-071: it stays L3 × I2 = 6, no longer because the page is hidden, but because only my passkey opens it. R-068 notes the page as a second way to command the agent and stays 4. I accept all three until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-24

### Addendum 2026-12-24 (Hermes wiki on GitHub, R-076 and R-067)

Hermes pushes its own wiki to a private GitHub repo without asking me ([ADR-028](decisions/ADR-028-hermes-agent-vm-122.md) A22). I have reviewed the new R-076: a bad page can mislead Hermes later, and what Hermes knows can leave through that repo. I accept its residual risk, L3 × I2 = 6. I have also reviewed the update of 2026-12-24 in R-067: the agent can run a script without my approval (A23). R-067 stays L2 × I2 = 4, because the firewall and the narrow credentials limit the damage, not the approvals. I accept both until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-24, approved in chat

### Addendum 2026-12-24 (my profile in Hermes's wiki, R-076)

Hermes's wiki, with its history, holds a short profile of me ([ADR-028](decisions/ADR-028-hermes-agent-vm-122.md) A24). I rate it as not sensitive and want Hermes to have that context. I have reviewed the update of 2026-12-24 in R-076, keep it at L3 × I2 = 6, and accept it until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-24, approved in chat

### Addendum 2026-12-24 (trap ports, R-078)

VM 120 and VM 122 warn me when something tries one of five unused ports ([ADR-031](decisions/ADR-031-trap-ports.md)). I have reviewed the new R-078: an intruder who avoids these ports stays unseen, and no alert is not proof that nobody is there. I accept its residual risk, L2 × I3 = 6, until the 2027-02-15 review.

Signed: Phat (owner), 2026-12-24, approved in chat

### Addendum 2026-12-24 (Pocket ID trial, R-077)

Pocket ID will run for 14 days next to Authelia, as the login for Grafana only ([ADR-030](decisions/ADR-030-pocket-id-trial.md)). I have reviewed the new R-077: a hole in it could let someone on the LAN or in the tailnet read logs and metrics, and a login sends no Discord message during the trial. I accept its residual risk, L2 × I3 = 6, until the trial ends, at the latest 2027-01-10.

Signed: Phat (owner), 2026-12-24, approved in chat

### Addendum 2026-12-26 (authentik trial, R-080)

authentik runs next to Authelia for 14 days, as the login for Grafana only ([ADR-033](decisions/ADR-033-authentik-trial.md)). It takes the place of the Pocket ID trial, which was never installed: R-077 is closed. I have reviewed the new R-080: a hole in authentik, or a wrong right I give in it, could let someone on the LAN or in the tailnet read logs and metrics. I also accept that the staff, the passkeys and the history are lost if the whole server is lost during the trial. I accept its residual risk, L2 × I3 = 6, until the trial ends, 14 days after Grafana switches.

Signed: Phat (owner), 2026-12-27, approved in chat

### Addendum 2026-12-28 (Seafile audit, R-011, R-050, R-058, R-081)

I have reviewed these four after the second Seafile round (E-245) and accept their residual risk until the 2027-02-15 review:

- R-011 at 8: Seafile shares VM 120 too, so one break-in or failure there can hit all its apps.
- R-050 at 3: Seafile logins also outlive Authelia; `seafile-sign-out` ends them.
- R-058 at 4: the write path of SF-1 is closed, so an escape needs a second fault again. Two leftovers stay: Alloy's short gap on pve, and root scripts that read app files.
- R-081 at 3: nobody is alerted to a mass delete in Seafile. If I notice it within a week, up to a day of changes can be lost; later, more.

Signed: Phat (owner), 2026-12-28, approved in chat

### Addendum 2026-12-28 (longer Authelia session, R-060)

I have reviewed the update "longer session" of 2026-12-28 in R-060 ([ADR-027](decisions/ADR-027-workplace-on-ct-121.md) A16) with its limits, and accept its residual risk, `admin` L2 × I5 = 10 and `term` L2 × I4 = 8, until the 2027-02-15 review. There is no planned fix, as an exception to this register's rule for 9–14, for the reason given there.

Signed: Phat (owner), 2026-12-28, approved in chat
