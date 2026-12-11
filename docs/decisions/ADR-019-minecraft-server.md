# ADR-019: Minecraft server: itzg image + pinned modpack, tailnet-only, not backed up off-site

- Status: **withdrawn** (owner, 2026-12-10): the server lagged too much in play for long-term use. `roles/minecraft`, `docker_tailnet_ports` and `minecraft_whitelist` removed from the code; removing the container, world volume and image and the DOCKER-USER rule on VM 120 is the owner's next run (recorded in the next evidence entry). The text below is kept as the record of what ran.
- Was: accepted (owner, 2026-12-10)
- Related: `roles/minecraft` (removed), `roles/docker` (DOCKER-USER), [backup-policy](../policies/backup-policy.md), ADR-012, CIS 2.2, 4.4, 11.2

- **Decision**: a personal Minecraft Java server as one more compose app on VM 120 (`docker_apps`): `itzg/minecraft-server` pinned by tag + digest, modpack Simply Crafted (Modrinth, MIT) pinned to one version id (`minecraft_modpack_version`), so the server never updates itself and clients install the same version. No extra mods: the pack ships Lithium and FerriteCore; C2ME is alpha-only for MC 26.2 and overlaps with the pack's Distant Horizons chunk generation.
- **Update 2026-12-10**: Subtle Effects (`SubtleEffects-fabric-26.2-1.15.0.jar`) is excluded on the server (`MODRINTH_EXCLUDE_FILES`): its server mixin threw a ClassCastException (`FirstTickAccessor`) whenever a player touched water, which kicked the player with "Internal server error". Modrinth marks it server-optional; clients keep it. `MODRINTH_FORCE_SYNCHRONIZE` stays on: every start re-syncs mods and the pack's config overrides, so the server matches the code (no hand edits to server config).
- **Exposure**: port 25565 on the VM's LAN IP, admitted by DOCKER-USER only from CT 113 (`docker_tailnet_ports`; the userspace subnet router sources tailnet traffic from its LAN IP), so LAN hosts are rejected and nothing is public. No Caddy route (raw TCP). The Tailscale policy grants it to the two PCs only. Other players would need a Tailscale grant and a change to the single-user rule (CLAUDE.md) first: a new decision.
- **Access**: whitelist enforced from `minecraft_whitelist` (group_vars, empty = nobody).
- **Backup**: the world lives in the named volume `minecraft-data`, outside `offsite_backup_paths`, so it is not in B2 or the Syncthing copies; only VM 120's local vzdump holds it. Out of off-site scope: game data, not owner data.
- **Whitelist**: `ONLINE_MODE` on; `EXISTING_WHITELIST_FILE: SYNCHRONIZE`, so the file always equals `minecraft_whitelist`.
- **Resources**: 4 GB heap, container capped at 5 GB of VM 120's 12 GB.
