#!/usr/bin/env bash
# B-102 Seafile restore test (ADR-023): latest restic snapshot into a scratch stack that never touches the live one.
# Run on VM 120 as root, outside the no-touch windows: seafile-restore-test.sh run | down (B-102)
set -euo pipefail
rt=/var/tmp/restore-seafile
p=seafile-rt
live_env=/opt/seafile/.env
# Output also goes to the journal, so Loki holds the times (identifier seafile-restore-test, B-102)
exec > >(tee >(logger -t seafile-restore-test)) 2>&1
say() { echo "$(date '+%F %T %z') $*"; }
# Read, never sourced; compose strips the single quotes env.j2 puts around values, docker run does not (ADR-023)
envval() { local v; v=$(grep -m1 "^$1=" "$live_env" | cut -d= -f2-); v=${v#\'}; v=${v%\'}; [[ -n $v ]] || { echo "$1 missing in $live_env" >&2; return 1; }; printf '%s' "$v"; }
image() { docker inspect -f '{{.Config.Image}}' "$1"; }

case "${1:-}" in
run)
  # No-touch windows, nothing starts from 01:45 (backup-policy.md, B-102)
  hm=$(( 10#$(TZ=Asia/Bangkok date +%H%M) ))
  if (( (hm >= 145 && hm < 330) || (hm >= 415 && hm < 450) )); then
    say "inside a backup no-touch window (01:45-03:30, 04:15-04:50 +07): not started"; exit 1
  fi
  # The scratch caps add 2 GiB (1408m + 512m + 128m, as live); keep 1 GiB spare (B-102)
  avail_kib=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
  (( avail_kib >= 3 * 1024 * 1024 )) || { say "MemAvailable $(( avail_kib / 1024 )) MiB, below 3 GiB: not started"; exit 1; }
  [[ ! -e $rt && -z $(docker ps -aq --filter "name=^$p") && -z $(docker network ls -q --filter "name=^$p") ]] \
    || { say "scratch folder, containers or network left over: run down first"; exit 1; }
  t0=$(date +%s)
  say "start; free space:"; df -h /var/tmp | tail -n 1; free -h | sed -n 2p
  # Same images as the live stack: seaf-fsck must match the version that wrote the data (ADR-023)
  db_img=$(image seafile-mysql)
  redis_img=$(image seafile-redis)
  sf_img=$(image seafile)
  say "images: ${db_img%%@*} ${redis_img%%@*} ${sf_img%%@*}"

  (
    set -a
    # shellcheck source=/dev/null
    . /etc/offsite-backup.env
    set +a
    restic --no-cache snapshots --host docker --latest 1
    restic --no-cache restore latest --host docker --include /opt/seafile-data --include /opt/backups/seafile --target "$rt" --quiet
  )
  dump=$(find "$rt/opt/backups/seafile" -mindepth 1 -maxdepth 1 -name '20??-??-??' | sort | tail -n 1)
  [[ -n $dump ]] || { say "no dump in the snapshot"; exit 1; }
  say "restored: dump ${dump##*/}, data $(du -sh "$rt/opt/seafile-data" | cut -f1), $(( $(date +%s) - t0 )) s"

  MYSQL_ROOT_PASSWORD=$(envval INIT_SEAFILE_MYSQL_ROOT_PASSWORD)
  REDIS_PASSWORD=$(envval REDIS_PASSWORD)
  export MYSQL_ROOT_PASSWORD REDIS_PASSWORD
  docker network create --internal "$p-net" >/dev/null
  docker run -d --name "$p-db" --network "$p-net" \
    --network-alias db -e MYSQL_ROOT_PASSWORD -m 512m -v "$rt/mysql:/var/lib/mysql" "$db_img" >/dev/null
  docker run -d --name "$p-redis" --network "$p-net" --network-alias redis \
    -e REDIS_PASSWORD -m 128m "$redis_img" sh -c 'exec redis-server --requirepass "$REDIS_PASSWORD" --save "" --appendonly no' >/dev/null
  for _ in $(seq 60); do
    docker exec "$p-db" healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 && break
    sleep 2
  done
  docker exec "$p-db" healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 || { say "scratch DB not healthy"; docker logs --tail 30 "$p-db"; exit 1; }
  sql() { docker exec -i "$p-db" sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mariadb -uroot'; }
  for db in ccnet_db seafile_db seahub_db; do sql < "$dump/$db.sql"; done
  # The dumps hold no users; the password goes over stdin, and MariaDB's error text could quote it (INC-002)
  pw=$(envval SEAFILE_MYSQL_DB_PASSWORD); pw=${pw//\\/\\\\}; pw=${pw//\'/\'\'}
  sql <<< "CREATE USER 'seafile'@'%' IDENTIFIED BY '$pw'; GRANT ALL ON ccnet_db.* TO 'seafile'@'%'; GRANT ALL ON seafile_db.* TO 'seafile'@'%'; GRANT ALL ON seahub_db.* TO 'seafile'@'%';" 2>/dev/null || { unset pw; say "create user failed"; exit 1; }
  unset pw
  say "dumps imported: $(sql <<< 'SELECT COUNT(*) FROM seafile_db.Repo' | tail -n 1) libraries, $(sql <<< 'SELECT COUNT(*) FROM ccnet_db.EmailUser' | tail -n 1) users"

  # No published port, internal network: reachable only by docker exec (B-102)
  docker run -d --name "$p" --network "$p-net" --env-file <(sed -E "s/^([A-Z_]+)='(.*)'$/\1=\2/" "$live_env") -m 1408m -v "$rt/opt/seafile-data:/shared" "$sf_img" >/dev/null
  ok=
  for _ in $(seq 60); do
    docker exec "$p" curl -fsS http://localhost/api2/ping/ 2>/dev/null | grep -q pong && { ok=1; break; }
    sleep 5
  done
  [[ -n $ok ]] || { say "scratch Seafile did not answer /api2/ping/"; docker logs --tail 30 "$p"; exit 1; }
  say "scratch Seahub answers /api2/ping/, $(( $(date +%s) - t0 )) s"

  fsck_ok=1
  docker exec "$p" /opt/seafile/seafile-server-latest/seaf-fsck.sh || { fsck_ok=; say "seaf-fsck reported errors"; }
  docker exec "$p" /opt/seafile/seafile-server-latest/seaf-fsck.sh --export /shared/export > "$rt/export.log" 2>&1 \
    || { say "seaf-fsck --export failed, see $rt/export.log"; exit 1; }
  say "exported files: $(find "$rt/opt/seafile-data/export" -type f | wc -l)"
  # Export log and paths off the journal, basename only: export folder names can carry the library owner's account (B-102)
  hashes=$(find "$rt/opt/seafile-data/export" -type f -name 'b102-restore-test*' -exec sha256sum {} + | sed -E 's|  .*/|  |')
  [[ -n $hashes ]] || { say "test file b102-restore-test* not in the export"; exit 1; }
  say "test file: $hashes"
  [[ -n $fsck_ok ]] || { say "seaf-fsck failed, restore not proven; tear down with: seafile-restore-test.sh down"; exit 1; }
  say "done, restore time $(( $(date +%s) - t0 )) s; tear down with: seafile-restore-test.sh down"
  ;;
down)
  docker rm -f "$p" "$p-redis" "$p-db" >/dev/null 2>&1 || true
  docker network rm "$p-net" >/dev/null 2>&1 || true
  rm -rf "$rt"
  say "left over: $(docker ps -a --filter "name=^$p" -q | wc -l) containers, $(docker network ls --filter "name=^$p" -q | wc -l) networks, $rt $([[ -e $rt ]] && echo present || echo gone)"
  say "live stack: $(docker ps --filter name=^seafile --format '{{.Names}} {{.Status}}' | grep -v "^$p" | paste -sd ';')"
  ;;
*)
  echo "usage: seafile-restore-test.sh run|down" >&2; exit 2 ;;
esac
