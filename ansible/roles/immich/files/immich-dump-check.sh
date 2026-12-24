#!/bin/bash
# Managed by Ansible (roles/immich)
# B-132: is an instance's newest database dump recent, readable to its last line, and does it hold every photo the live database knows?
# B-132 usage, as root on VM 120 while the instance runs: immich-dump-check <family|camellia>
set -euo pipefail
name=${1-}
[[ $name =~ ^[a-z]+$ && -f /opt/immich-$name/compose.yml ]] || { echo "usage: immich-dump-check <family|camellia>" >&2; exit 2; }
bad() { echo "immich-$name: dump NOT OK: $*" >&2; exit 1; }

dir=/mnt/immich-$name/backups
dump=$(find "$dir" -maxdepth 1 -name 'immich-db-backup-*.sql.gz' -mmin -240 -printf '%T@ %p\n' | sort -n | tail -n 1 | cut -d' ' -f2-)
[[ -n $dump ]] || bad "none from the last 4 hours in $dir"
gzip -t "$dump" || bad "$dump is damaged"
# B-132: pg_dump writes its "complete" line only at the very end; a COPY after it would mean a glued file
read -r in_dump complete < <(gzip -dc "$dump" | awk '
  copy && /^\\\.$/ { copy = 0; next }
  copy { if (asset) n++; next }
  /^COPY / { copy = 1; asset = /^COPY public\.asset \(/; if (asset) seen = 1; done = 0; next }
  /^-- PostgreSQL database dump complete/ { done = 1 }
  END { print (seen ? n + 0 : "no"), done + 0 }')
[[ $complete == 1 ]] || bad "$dump has no end line, it was cut off"
live=$(docker compose -f "/opt/immich-$name/compose.yml" exec -T database psql -U postgres -d immich -Atqc 'SELECT count(*) FROM asset') \
  || bad "the database does not answer, is $name running?"
[[ $in_dump == "$live" ]] || bad "it holds $in_dump photos and videos, the database $live: make a new dump"
echo "immich-$name: dump OK: $(basename "$dump"), $(stat -c %s "$dump") bytes, $in_dump photos and videos, same as the database"
