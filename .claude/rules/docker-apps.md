---
paths:
  - "ansible/roles/docker/**"
  - "ansible/roles/vaultwarden/**"
  - "ansible/roles/immich/**"
  - "ansible/roles/syncthing/**"
  - "ansible/roles/homepage/**"
  - "ansible/roles/ezbookkeeping/**"
  - "ansible/roles/offsite_backup/**"
  - "terraform/docker.tf"
  - "ansible/inventory.yml"
  - "ansible/group_vars/**"
---

# VM 120 docker and its apps

Human doc: [backup-policy](../../docs/backup-policy.md), [data-inventory](../../docs/data-inventory.md), [ADR-003](../../docs/decisions/ADR-003-keep-ezbookkeeping.md), [ADR-012](../../docs/decisions/ADR-012-offsite-backup-b2.md), [ADR-013](../../docs/decisions/ADR-013-usb-offline-copy.md), [restore-test](../../docs/runbooks/restore-test.md), [immich-postgres-upgrade](../../docs/runbooks/immich-postgres-upgrade.md)

- VM 120: Debian 13 cloud image, cloud-init user phat (passwordless sudo), `protection` on, CPU type host, 6 cores, 12 GB, 64 GB disk.
- Docker from Docker's apt repo, `journald` log driver (tag = container name, Alloy ships it, E-113). DOCKER-USER (unit `docker-user-firewall`) lets only Caddy reach published ports, except `docker_lan_ports` (whole LAN) and `docker_tailnet_ports` (CT 113 only). phat is not in the docker group: use sudo. Each compose app is its own role, listed in `docker_apps` (inventory); the docker role runs their update/health in update.yml.
- virtiofs: `pve_dir_mappings` (group_vars) is the single source; host.yml creates folders, mappings and tofu's PVEMappingUser ACL, OpenTofu attaches them. Disk-only `qm snapshot` and vzdump work with virtiofs; vzdump never includes the shared folders. Adding/removing needs a full VM stop/start.
- virtiofsd runs as root, no uid mapping or read-only option: host uids show as-is, `ro` is only a guest mount option. Never map all of /mnt/data1tb (pve-backup lives there, R-008).
- Vaultwarden: vault.ixphat.xyz → .20:8081, data /opt/vaultwarden/data, ADMIN_TOKEN argon2 hash in vault, signups off, IP_HEADER=X-Forwarded-For. Image tag pinned in roles/vaultwarden/defaults; bump deliberately, update.yml pulls it.
- Immich: two separate instances, keep their folders apart: family (immich.ixphat.xyz, /mnt/data1tb/immich-family) and camellia (camellia.ixphat.xyz, /mnt/data1tb/immich-camellia). Role loops over `immich_instances`: project immich-<name> in /opt/immich-<name> (Postgres there), server uid 1101/1102 owns its data folder, own ML container, ports 2283/2284. Version + all image digests pinned in roles/immich/defaults (server/ML digests must match the tag or update.yml fails; postgres/valkey copied from the release docker-compose.yml).
- Immich login: Authelia OIDC (clients immich-family/immich-camellia); settings only from templates/immich-config.json.j2 (`IMMICH_CONFIG_FILE`, admin UI read-only; map off, passkey off, storage template y/MM/dd). Daily account linked by hand; admin account is break-glass via `-e immich_password_login=true`.
- Syncthing (camellia backup, one-way to the PCs; receivers ExpertBook and Fedora PC, E-120/E-123; only the Fedora PC counts as off-site, R-009; B2 is the other off-site copy): image pinned in roles/syncthing/defaults, uid 1102, camellia mounted :ro. Hardening written into config.xml (no discovery/relays/NAT/reporting/auto-upgrade). GUI login bcrypt in vault: `docker run --rm -it httpd:2-alpine htpasswd -nBC 12 phat`, store only the part after `phat:`. Folder camellia send-only with marker `upload` (no .stfolder on a ro mount). GUI only via SSH tunnel to 127.0.0.1:8384; sync port 22000 tcp/udp open to the LAN (`docker_lan_ports`). PCs: receive-only, staggered versioning, ignoreDelete.
- App backups: `app-backup` (roles/docker) = SQLite `.backup` + integrity check into /opt/backups/<app>/<date> (root:1102 0750, keep `backup_keep`); apps add a timer via `tasks_from: timer` (also syncthing-check). Syncthing folder `backups` sends it to both PCs. `syncthing-check` (daily 08:00) alerts on a PC unseen >3 days, a connected PC not 100% synced or a paused folder, folder errors, VM / >85%, any failed unit.
- Off-site backup (ADR-012, roles/offsite_backup): pinned restic (release + sha256) to a private B2 bucket; `offsite-backup` daily 04:30 (/opt/backups + camellia without thumbs/encoded-video, forget 7/4/6), `offsite-check` Sun 10:00 (prune + check 5%); both refuse 02:00–03:30. User `offsite-backup` with only CAP_DAC_READ_SEARCH under ProtectSystem=strict; repo URL, key, password in vault (`vault_offsite_backup_*`), /etc/offsite-backup.env root 0600. Restore needs the restic password (Vaultwarden + paper).
- Homepage: home.ixphat.xyz → .20:8083, uid 1104, config rendered from `caddy_proxies` + `homepage_cards`, mounted :ro, no docker.sock, no state. Behind Authelia forward_auth (`auth: true`), so open read-only to LAN/tailnet in a break-glass. Widgets read-only: Immich keys with only `server.statistics`, Gatus, Proxmox + Grafana cards = PromQL via Grafana's datasource proxy with a Viewer service-account token (`homepage`, made by hand); Prometheus stays on 127.0.0.1, pve API stays firewalled; no Pi-hole widget (v6 has no read-only key). Tag+digest pinned in defaults.
- Minecraft (ADR-019): Simply Crafted (Fabric) on itzg/minecraft-server, tag+digest and modpack version id pinned in roles/minecraft/defaults (client installs the same pack version). .20:25565 tcp, `docker_tailnet_ports`, no Caddy route. Whitelist `minecraft_whitelist` (group_vars), synchronized on each start. World in volume `minecraft-data`, not off-site. Subtle Effects excluded on the server only (ADR-019 update).
- ezBookkeeping: ezb.ixphat.xyz → .20:8082, uid 1103, SQLite in /opt/ezbookkeeping/data, registration off, trusted proxy = Caddy only, secret_key in vault (signs logins). Tag+digest pinned; DB schema updates itself on start. Login: Authelia OIDC only (client `ezbookkeeping`, matched by username, auto-register off, linked by hand); password login is break-glass via `-e ezbookkeeping_password_login=true`. Not behind forward_auth; its own token lasts 30 days.
