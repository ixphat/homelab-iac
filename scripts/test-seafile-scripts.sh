#!/usr/bin/env bash
# B-140: seafile-backup refuses an empty or cut-off dump; seafile-sign-out deletes only after a good dump and a yes, and always starts Seafile again.
# shellcheck disable=SC2016
set -uo pipefail
ansible=$(cd "$(dirname "$0")/../ansible" && pwd)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
export S=$t/s
fail=0
bad() { echo "::error::seafile-scripts: $*"; fail=1; }
mkdir "$t/bin"
stub() { printf '#!/bin/bash\n%s\n' "$2" >"$t/bin/$1"; chmod +x "$t/bin/$1"; }
stub docker 'case $1 in
  exec) while [ "$1" != sh ]; do shift; done; MYSQL_ROOT_PASSWORD=x exec "$@" ;;
  *) echo "$*" >>"$S/log"
    if [ "$1" = stop ] && [ -e "$S/line-drops" ]; then rm "$S/line-drops"; kill -HUP "$PPID"; exit 1; fi
    [ ! -e "$S/$1-fails" ] ;;
esac'
stub mariadb-dump 'db=${*: -1}
[ -e "$S/dump-fails" ] && exit 2
echo "-- MariaDB dump"
[ "$db" != seafile_db ] || [ -e "$S/no-library" ] || echo "INSERT INTO \`Repo\` VALUES"
[ "$db" != ccnet_db ] || [ -e "$S/no-user" ] || echo "INSERT INTO \`EmailUser\` VALUES"
[ -e "$S/cut-off" ] && [ "$db" = seahub_db ] || echo "-- Dump completed on 2026-12-27  2:40:00"'
stub mariadb 'q=$(cat)
case $q in
  *information_schema*) [ ! -e "$S/db-down" ] && cat "$S/layout" ;;
  *DELETE*) [ ! -e "$S/delete-fails" ] && echo "$q" >>"$S/deleted" ;;
  *COUNT*) echo "  counts" ;;
esac'
stub id 'echo 0'
stub chgrp true
stub install 'exec mkdir -p "${@: -1}"'
export PATH=$t/bin:$PATH

sed "s#{{ backup_dir }}#$t/backups#g; s#{{ backup_gid }}#0#g; s#{{ backup_keep }}#14#g" "$ansible/roles/seafile/templates/seafile-backup.sh.j2" >"$t/backup"
if grep -q '{[{%]' "$t/backup"; then echo "::error::seafile-scripts: a new variable in seafile-backup.sh.j2, add it here"; exit 1; fi
sed "s#/var/backups#$t/out#" "$ansible/roles/seafile/files/seafile-sign-out.sh" >"$t/sign-out"
layout=$(sed -n '/^tables="/,/"$/p' "$t/sign-out" | sed 's/^tables="//; s/"$//' |
  while read -r tab cols; do for c in $cols; do echo "$tab.$c"; done; done)

delete='START TRANSACTION;
DELETE FROM seahub_db.django_session;
DELETE FROM seahub_db.api2_token;
DELETE FROM seahub_db.api2_tokenv2;
DELETE FROM seahub_db.repo_api_tokens;
DELETE FROM seahub_db.base_clientlogintoken;
DELETE FROM seahub_db.base_clientssotoken;
DELETE FROM seafile_db.RepoUserToken;
DELETE FROM seafile_db.RepoTokenPeerInfo;
COMMIT;'

reset() { rm -rf "$S" "$t/out"; mkdir "$S"; echo "$layout" >"$S/layout"; for f in "$@"; do touch "$S/$f"; done; }

backup() { # B-140: <pass|stop> <text> <fault...>
  local want=$1 text=$2 rc=pass out; shift 2
  reset "$@"; rm -rf "$t/backups"; mkdir -p "$t/backups/seafile/$(date +%F)"
  echo old >"$t/backups/seafile/$(date +%F)/mark"
  out=$(bash "$t/backup" 2>&1) || rc=stop
  { [ "$rc" = "$want" ] && grep -q -- "$text" <<<"$out"; } || bad "backup ${*:-good}: wanted $want, got $rc: $out"
  if [ "$want" = stop ] && [ ! -e "$t/backups/seafile/$(date +%F)/mark" ]; then bad "backup $*: the older copy was replaced"; fi
}
backup pass 'backup ok'
backup stop 'no library' no-library
backup stop 'no user' no-user
backup stop 'dump incomplete: seahub_db' cut-off

signout() { # B-140: <answer> <text> <deleted|kept> <started|untouched> <fault...>
  local answer=$1 text=$2 rows=$3 state=$4 out log; shift 4
  reset "$@"
  if [ -e "$S/other-column" ]; then sed -i '1s/$/_new/' "$S/layout"; fi
  if [ -e "$S/no-table" ]; then sed -i '/api2_token\./d' "$S/layout"; fi
  out=$(printf '%s\n' "$answer" | script -qec "bash '$t/sign-out'" /dev/null 2>&1)
  log=$(tr '\n' ' ' 2>/dev/null <"$S/log")
  grep -q "$text" <<<"$out" || bad "sign-out '$answer' $*: '$text' not in: $out"
  [ "$(cat "$S/deleted" 2>/dev/null)" = "$([ "$rows" = deleted ] && echo "$delete")" ] || bad "sign-out '$answer' $*: rows not $rows"
  if [ "$rows" = kept ] && grep -q '^DONE' <<<"$out"; then bad "sign-out '$answer' $*: says DONE"; fi
  [ "$log" = "$([ "$state" = started ] && echo 'stop seafile stop seafile start seafile ')" ] || bad "sign-out '$answer' $*: docker calls: $log"
}
signout yes DONE deleted started
signout no 'not confirmed' kept started
signout '' 'not confirmed' kept started
signout yes 'dump failed' kept started dump-fails
signout yes 'dump is incomplete' kept started cut-off
signout yes 'NOT CONFIRMED' kept started delete-fails
signout yes 'NOTHING WAS DELETED' kept started stop-fails
signout yes 'NOTHING WAS DELETED' kept started line-drops
signout yes 'did NOT start' deleted started start-fails
signout yes 'nothing was changed' kept untouched other-column
signout yes 'nothing was changed' kept untouched no-table
signout yes 'nothing was changed' kept untouched db-down
reset
if echo yes | bash "$t/sign-out" >"$t/log" 2>&1 || [ -e "$S/log" ]; then bad "sign-out ran without a terminal"; fi
shellcheck "$ansible/roles/seafile/files/seafile-sign-out.sh" || fail=1
echo "seafile-scripts test: fail=$fail"
exit "$fail"
