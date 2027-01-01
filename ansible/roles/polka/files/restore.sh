#!/bin/sh
# restore.sh FILE         loads the dump into a second database and shows what is in it; the live one is not touched
# restore.sh FILE --live  does the same, then puts it in place of the live one, which is kept under another name
set -eu
: "${DOCKER:=docker}" "${DB_CONTAINER:=polka-db}" "${APP_CONTAINER:=polka}"
file="${1:?Usage: restore.sh FILE [--live]}"
mode="${2:-check}"
case "$mode" in check | --live) ;; *) echo "Unknown option: $mode" >&2; exit 2 ;; esac
[ -r "$file" ] || { echo "Cannot read $file" >&2; exit 2; }

query() { "$DOCKER" exec "$DB_CONTAINER" psql -U polka -d "$1" -v ON_ERROR_STOP=1 -qAtc "$2"; }

query postgres 'drop database if exists polka_restore'
query postgres 'create database polka_restore'
"$DOCKER" exec -i "$DB_CONTAINER" pg_restore -U polka -d polka_restore --no-owner --exit-on-error < "$file"
echo "The dump is readable. It holds:"
for table in guilds setup_runs member_checks actions; do echo "  $table: $(query polka_restore "select count(*) from $table")"; done

if [ "$mode" = check ]; then
	query postgres 'drop database polka_restore'
	echo "Only checked. The live database was not touched."
	exit 0
fi

old="polka_before_$(date +%Y%m%d_%H%M%S)"

# Runs however the switch ends, so the bot never stays stopped.
finish() {
	status=$?
	trap '' INT TERM HUP
	set +e
	# After Ctrl-C the first stop may be half done, and a start would then be lost.
	"$DOCKER" stop "$APP_CONTAINER" > /dev/null 2>&1
	if ! "$DOCKER" start "$APP_CONTAINER" > /dev/null; then
		echo "THE BOT IS NOT RUNNING. Start it with: $DOCKER start $APP_CONTAINER" >&2
		[ "$status" -ne 0 ] || status=1
	fi
	case "$(query postgres "select count(*) from pg_database where datname = '$old'")" in
		1)
			echo "LIVE NOW: the restored dump. The previous database is kept as $old. To delete it later:"
			echo "  $DOCKER exec $DB_CONTAINER dropdb -U polka $old"
			;;
		0) echo "LIVE NOW: the previous database, unchanged. The dump was not put in place." >&2 ;;
		*) echo "Cannot tell which database is live. If one named $old exists, it is the restored dump." >&2 ;;
	esac
	exit "$status"
}
trap finish EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

"$DOCKER" stop "$APP_CONTAINER" > /dev/null
# Both renames or none, so there is always a live database.
"$DOCKER" exec "$DB_CONTAINER" psql -U polka -d postgres -v ON_ERROR_STOP=1 -q --single-transaction \
	-c "alter database polka rename to $old" -c 'alter database polka_restore rename to polka'
