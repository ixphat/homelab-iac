#!/bin/sh
# restore.sh FILE         loads a backup into a second database and shows how many rows it has. Changes nothing
# restore.sh FILE --live  does the same, then puts it in place of the live data, which is backed up first
set -eu
case "${1:-}" in /*) file=$1 ;; *) file=$PWD/${1:-} ;; esac
. "$(dirname -- "$0")/common.sh"
[ -f "$file" ] && [ -r "$file" ] || fail "say which file: restore.sh FILE [--live]"
case "${2:-}" in '' | --live) ;; *) fail "unknown option $2" ;; esac

next=fihnancee_restore
same_postgres
# A changed database container waits until the live data was saved.
compose up -d --no-recreate --wait db || fail "the database does not start. See: $DOCKER compose logs db"
[ "$(query postgres "select 1 from pg_database where datname = 'fihnancee'")" = 1 ] ||
	fail "there is no installation yet. Run update.sh first."
readable "$file" || fail "$file is not a complete fihnancee backup. Nothing was changed."

app=
old=
finish() {
	status=$?
	trap '' HUP INT TERM
	[ "$status" -ne 0 ] || exit 0
	if [ -n "$old" ] && [ "$(query postgres "select 1 from pg_database where datname = '$old'")" = 1 ]; then
		echo "Failed after the swap. LIVE: the restored data. The data from before is still there, as database $old and in $saved" >&2
	else
		[ -z "$app" ] || "$DOCKER" start "$app" > /dev/null
		query postgres "drop database if exists $next with (force)" || true
		echo "Failed. LIVE: the data from before, unchanged." >&2
	fi
	exit "$status"
}
trap finish EXIT

query postgres "drop database if exists $next with (force)"
query postgres "create database $next"
"$DOCKER" compose exec -T db pg_restore -U postgres --exit-on-error -d "$next" < "$file"
# An older backup is brought up to date here, so a problem shows before the live data is touched.
state=$(update_step "$next" check)
case "$state" in
	current) update_step "$next" ;;
	old\ *) update_step "$next" "${state#old }" ;;
	*) fail "$file holds no fihnancee data" ;;
esac
echo "Rows in the backup:" >&2
query "$next" "select '  ' || tablename || ': ' || (xpath('/row/c/text()',
	query_to_xml(format('select count(*) c from %I', tablename), false, true, '')))[1]
	from pg_tables where schemaname = 'public' order by tablename" >&2

if [ -z "${2:-}" ]; then
	query postgres "drop database $next with (force)"
	echo "No change. The backup is good. Add --live to put it in place."
	exit 0
fi

app=$(compose ps -q app)
[ -z "$app" ] || "$DOCKER" stop "$app" > /dev/null
# Keeps every older backup, because one of them may be the file that is being restored.
saved=$(./backup.sh --keep-all)
old=fihnancee_before_$(date +%Y%m%d_%H%M%S)
# Both renames or none, so there is always a live database.
compose exec -T db psql -U postgres -d postgres -v ON_ERROR_STOP=1 -q --single-transaction \
	-c "alter database fihnancee rename to $old" -c "alter database $next rename to fihnancee"
compose up -d --wait --wait-timeout 180 app
query postgres "drop database $old with (force)"
echo "Changed: restored from $file. The data from before is in $saved"
