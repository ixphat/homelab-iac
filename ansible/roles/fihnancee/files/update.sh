#!/bin/sh
# Installs fihnancee, or brings it to the version and settings in .env. Run it as often as you like.
set -eu
. "$(dirname -- "$0")/common.sh"

running() {
	ids=$(compose ps -aq db app)
	# shellcheck disable=SC2086
	[ -z "$ids" ] || "$DOCKER" inspect --format '{{.Id}} {{.State.StartedAt}}' $ids | sort
}

compose config -q || fail "compose.yaml and .env do not fit together, see above. Nothing was started."
before=$(running)
app=$(compose ps -aq app)
compose up -d --wait db || fail "the database does not start. See: $DOCKER compose logs db"
state=$(update_step fihnancee check) || fail "the update step does not work, see above. The app was not touched."

image=$(setting FIHNANCEE_IMAGE '')
backup=
if [ "$state" != new ] && { [ "$state" != current ] || [ -z "$app" ] ||
	[ "$("$DOCKER" inspect --format '{{.Image}}' "$app")" != "$("$DOCKER" image inspect --format '{{.Id}}' "$image")" ]; }; then
	was_on=
	if [ -n "$app" ]; then
		was_on=$("$DOCKER" inspect --format '{{if .State.Running}}yes{{end}}' "$app")
		# What is entered between the backup and the update would be in no backup.
		"$DOCKER" stop "$app" > /dev/null
	fi
	backup=$(./backup.sh) || {
		[ -z "$was_on" ] || "$DOCKER" start "$app" > /dev/null
		fail "no backup, so nothing was updated.${was_on:+ The version from before is running again.}"
	}
	case "$state" in
		old\ *) update_step fihnancee "${state#old }" || {
			echo "Backup: $backup" >&2
			fail "the update was taken back, the data is as before. The app stays stopped.
To go back, put the old image into .env and run update.sh again${was_on:+. It was: $("$DOCKER" inspect --format '{{.Config.Image}}' "$app")}"
		} ;;
	esac
fi

compose up -d --wait --wait-timeout 180 app || fail "the app does not answer. See: $DOCKER compose logs update app"

if [ "$(running)" = "$before" ]; then
	echo "No change."
elif [ "$state" = new ]; then
	echo "Changed: installed."
elif [ -n "$backup" ]; then
	echo "Changed: new version. Backup before it: $backup"
else
	echo "Changed: started with the settings in .env."
fi
