# Immich PostgreSQL 14 → supported major (B-35, R-044)

**Status: blocked on upstream** (checked 2026-11-21). Prepared only; nothing here has been run. When unblocked: an **on-site session**, between 08:00 and 22:00, **never during 02:00–03:30** (Immich dumps 02:00, app backups 02:30/02:35, vzdump 03:00). One instance per session: family first (static archive), camellia after family has run a week.

## What upstream says (Immich v3.4.1, the pinned version)

- Supported Postgres: "Immich is known to work with Postgres versions `>= 14, < 20`" ([postgres-standalone.md at v3.4.1](https://github.com/immich-app/immich/blob/v3.4.1/docs/docs/administration/postgres-standalone.md#prerequisites))
- No documented major-version upgrade for the bundled `database` container: [upgrading.md at v3.4.1](https://github.com/immich-app/immich/blob/v3.4.1/docs/docs/install/upgrading.md) covers only the VectorChord migration
- The release compose still pins 14: `ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0` in [docker-compose.yml at v3.4.1](https://github.com/immich-app/immich/blob/v3.4.1/docker/docker-compose.yml) and v3.4.2; our pin is that same digest (`ansible/roles/immich/defaults/main.yml`). This repo copies the postgres image from the release compose (CLAUDE.md), so moving off 14 alone would break that rule
- The only documented tools that cross versions: dump and restore via the command line ([backup-and-restore.md#restore-cli at v3.4.1](https://github.com/immich-app/immich/blob/v3.4.1/docs/docs/administration/backup-and-restore.md#restore-cli))
- Immich publishes newer images with the same VectorChord: `ghcr.io/immich-app/postgres` has `15-`, `16-` and `17-vectorchord0.4.3[-pgvectors0.2.0…]` tags (registry tag list, 2026-11-21)

## What to watch (each monthly check, [vulnerability-management.md](../policies/vulnerability-management.md#exceptions))

1. Each Immich release's `docker/docker-compose.yml`: the `database` image tag. **Unblocked** when it moves off `14-` (then this is a normal pinned bump, done with the steps below, using upstream's release notes)
2. Immich release notes and `docs/docs/install/upgrading.md` for a Postgres upgrade section; if one appears, it replaces the steps below
3. R-044 expiry **2027-02-21**: if still blocked, the owner decides: extend the exception, or take the fallback below (dump/restore into `17-vectorchord0.4.3` ahead of upstream, a recorded deviation from the release-compose rule)

## Steps (per instance; `<i>` = family or camellia; on VM 120, `cd /opt/immich-<i>`)

Agent first: bump `immich_postgres_image` in a branch to the upstream tag+digest, `services.yml --check --diff --limit docker`; the diff must touch only `immich-<i>`'s compose file. The real run comes only at step 5.

0. The instance must be on: `immich_on` for it is `true` and deployed ([runbook](immich-on-demand.md#change-the-setting)), or step 5 does not start the database
1. **Snapshot** VM 120, disk only (update.yml pattern; virtiofs data is outside it): `qm snapshot 120 pre-b35-<i>` on pve
2. **Dump with checksum**, app stopped so nothing writes:
   `sudo docker compose stop immich-server` then
   `sudo docker compose exec -T database pg_dump --clean --if-exists --dbname=immich --username=postgres | gzip > /opt/backups/immich-<i>-pre-b35.sql.gz && sha256sum /opt/backups/immich-<i>-pre-b35.sql.gz | sudo tee /opt/backups/immich-<i>-pre-b35.sql.gz.sha256`
   Also record `sudo docker compose exec -T database psql -U postgres -d immich -c '\dx'` (extensions: if `vectors` is still installed, the target tag must keep `-pgvectors0.2.0`)
3. **Restore test into a scratch container** (new major, no published port, throwaway volume):
   `sudo docker run -d --name b35-scratch -e POSTGRES_PASSWORD=scratch <new image@digest>`, wait 10 s, then
   `gunzip --stdout /opt/backups/immich-<i>-pre-b35.sql.gz | sed "s/SELECT pg_catalog.set_config('search_path', '', false);/SELECT pg_catalog.set_config('search_path', 'public, pg_catalog', true);/g" | sudo docker exec -i b35-scratch psql -U postgres -d postgres --single-transaction --set ON_ERROR_STOP=on`
   Pass: exit 0; asset count equal to the source (`SELECT count(*) FROM asset;` in both; table `asset` per `server/src/schema/tables/asset.table.ts` at v3.4.1). Then `sudo docker rm -f b35-scratch`
4. **Upgrade**: `sudo docker compose down` (no `-v`), `sudo mv postgres postgres-14` (kept for rollback, same disk), then step 5 creates an empty data dir with the new image
5. Owner runs `services.yml --limit docker` for real (new image); `sudo docker compose stop immich-server`; restore the dump into `database` with the step 3 pipe (`--dbname=immich --username=postgres`); `sudo docker compose up -d`
6. **Verify**: Immich login via Authelia; asset count in the UI and by SQL equal to step 3; `SELECT datname, checksum_failures FROM pg_stat_database;` all 0 or empty, `SHOW data_checksums;` on; one search and one face query work; Gatus green; next morning `homelab-check` sees the 02:00 dump
7. **Rollback** (any verify step fails): `sudo docker compose down`, `sudo rm -rf postgres && sudo mv postgres-14 postgres`, revert the pin commit, `services.yml --limit docker`; or `qm rollback 120 pre-b35-<i>` (whole VM, loses anything written since step 1)
8. After a week: `sudo rm -rf postgres-14`, `qm delsnapshot 120 pre-b35-<i>`, evidence entry, close B-35 and R-044 once both instances are done

Never: `docker compose down -v` or `rm -rf` of the live `postgres` folder before step 6 passes; anything on `/mnt/data1tb` (photos are not touched by this change).
