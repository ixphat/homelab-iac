# shellcheck shell=sh
# Shared by backup.sh, restore.sh and update.sh. Not a command of its own.
# Only the result goes to standard output, one line. Everything else goes to standard error.
umask 077
cd "$(dirname -- "$0")" || exit 1
[ -n "${DOCKER:-}" ] || { command -v docker > /dev/null && DOCKER=docker || DOCKER=podman; }
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

fail() { echo "Failed: $*" >&2; exit 1; }
[ -r .env ] || fail "there is no readable .env next to compose.yaml. Copy .env.example and fill it in."

# No command may wait for input or swallow the input of the script that called this one.
compose() { "$DOCKER" compose "$@" < /dev/null; }

# A setting for the scripts: from the environment, else from .env, else the default.
setting() {
	eval "value=\${$1:-}"
	[ -n "$value" ] || value=$(sed -n "s/^$1=//p" .env | tail -n 1)
	echo "${value:-$2}"
}

# Every main version of PostgreSQL has its own folder in the volume. Another one would start with an empty database,
# and the first visitor could sign up again. This asks the new image and starts no server.
same_postgres() {
	compose run --rm -T --no-deps --entrypoint sh db -c 'for d in /var/lib/postgresql/[0-9]*; do
		[ ! -d "$d" ] || [ "${d##*/}" = "$PG_MAJOR" ] || exit 1; done' ||
		fail "compose.yaml names another main version of PostgreSQL than the data, or its image cannot be loaded.
Nothing was changed. Take the deploy files from before. Such a move needs a backup and a new, empty installation."
}

query() { compose exec -T db psql -U postgres -d "$1" -v ON_ERROR_STOP=1 -qAtc "$2"; }

# The update step for one database: update_step NAME [check | CODE]
update_step() {
	name=$1
	shift
	compose run --rm -T --no-deps -e DB_NAME="$name" update bun db/update.js "$@"
}

# Reads a dump to its last byte. A list of its contents would also work for a file that was cut off.
readable() {
	"$DOCKER" compose exec -T db pg_restore -f /dev/null < "$1" &&
		"$DOCKER" compose exec -T db pg_restore --list < "$1" | grep -q 'TABLE DATA public entry '
}
