#!/bin/bash
# Managed by Ansible. Ends every Seafile login and sync key, by hand only: docs/runbooks/seafile-lost-device.md (ADR-023)
set -euo pipefail
umask 077
dumps=/var/backups/seafile-sign-out

# ADR-023: login and key tables of Seafile 13.0.32 with all their columns; any difference stops the script
tables="seahub_db.django_session expire_date session_data session_key
seahub_db.api2_token created key user
seahub_db.api2_tokenv2 client_version created_at device_id device_name key last_accessed last_login_ip platform platform_version user wiped_at
seahub_db.repo_api_tokens app_name generated_at generated_by id last_access permission repo_id token
seahub_db.base_clientlogintoken timestamp token username
seahub_db.base_clientssotoken accessed_at api_key created_at id status token updated_at username
seafile_db.RepoUserToken email id repo_id token
seafile_db.RepoTokenPeerInfo client_ver id peer_id peer_ip peer_name sync_time token"

die() { echo "STOPPED: $*" >&2; exit 1; }
db() { docker exec -i seafile-mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec "$@"' sh "$@"; }
sql() { db mariadb -uroot -N -B; }
counts() {
  local t _ q=
  while read -r t _; do q+="SELECT '  $t', COUNT(*) FROM $t;"; done <<<"$tables"
  sql <<<"$q"
}

[ "$(id -u)" = 0 ] || die "run it with sudo"
[ -t 0 ] || die "start it by hand in a terminal (ssh -t)"

want=$(while read -r t cols; do for c in $cols; do echo "$t.$c"; done; done <<<"$tables" | LC_ALL=C sort)
have=$(sql <<<"SELECT CONCAT(c.table_schema, '.', c.table_name, '.', c.column_name) FROM information_schema.columns c
  JOIN information_schema.tables t USING (table_schema, table_name)
  WHERE t.engine = 'InnoDB' AND CONCAT(c.table_schema, '.', c.table_name) IN ($(awk '{printf "%s\047%s\047", s, $1; s=","}' <<<"$tables"))" | LC_ALL=C sort) \
  || die "the database does not answer, nothing was changed"
[ "$have" = "$want" ] || die "Seafile's login tables are not the ones this script knows (an update?), nothing was changed"

result="NOTHING WAS DELETED: the old logins still work"
finish() {
  trap '' HUP INT TERM PIPE
  set +e
  # B-140: a stop cut short by Ctrl-C or a lost connection goes on in Docker, and a start before its end does nothing
  docker stop seafile >/dev/null
  docker start seafile >/dev/null && started=1
  echo "$result"
  [ -n "${started:-}" ] || { echo "Seafile did NOT start: sudo docker start seafile" >&2; exit 1; }
}
trap finish EXIT
trap 'exit 1' HUP INT TERM
echo "Seafile stops now and starts again at the end."
docker stop seafile >/dev/null

install -d -m 0700 "$dumps"
dump=$dumps/$(date +%F-%H%M%S).sql
db mariadb-dump -uroot --single-transaction --routines --databases ccnet_db seafile_db seahub_db >"$dump" || die "the dump failed"
tail -n 1 "$dump" | grep -q '^-- Dump completed' || die "the dump is incomplete"
echo "Dump: $dump"

echo "This deletes every row of these login and key tables. Files, libraries and users stay."
counts
read -r -p "Sign out every device and browser? Type yes: " answer || true
[ "${answer:-}" = yes ] || die "not confirmed"

result="NOT CONFIRMED: the old logins may still work, run it again"
while read -r t _; do echo "DELETE FROM $t;"; done <<<"$tables" | { echo "START TRANSACTION;"; cat; echo "COMMIT;"; } | sql \
  || die "the delete failed"
result="DONE: every old login and key is gone. Sign in again on each device you still have."
echo "Left over:"
counts
