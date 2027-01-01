#!/bin/sh
# Writes one database dump to $BACKUP_DIR/YYYY-MM-DD/polka.dump and deletes dumps older than 14 days.
set -eu
umask 077
: "${DOCKER:=docker}" "${DB_CONTAINER:=polka-db}" "${BACKUP_DIR:=/opt/backups/polka}" "${KEEP_DAYS:=14}"

folder="$BACKUP_DIR/$(date +%F)"
mkdir -p "$folder"
trap 'rm -f "$folder/polka.dump.tmp"' EXIT

"$DOCKER" exec "$DB_CONTAINER" pg_dump -U polka -Fc polka > "$folder/polka.dump.tmp"
# An unreadable dump must fail here, not on the day it is needed.
"$DOCKER" exec -i "$DB_CONTAINER" pg_restore --list < "$folder/polka.dump.tmp" | grep -q 'TABLE DATA public guilds'
mv "$folder/polka.dump.tmp" "$folder/polka.dump"

# Only after a good dump, and only folders named like a date.
find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -name '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' -mtime "+$KEEP_DAYS" -exec rm -r {} +
echo "Backup written: $folder/polka.dump"
