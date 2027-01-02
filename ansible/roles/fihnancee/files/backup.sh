#!/bin/sh
# Writes one checked backup and then deletes the backups of this script that are older than BACKUP_KEEP_DAYS.
# backup.sh --keep-all  deletes nothing
set -eu
. "$(dirname -- "$0")/common.sh"

folder=$(setting BACKUP_DIR backups)
days=$(setting BACKUP_KEEP_DAYS 30)
case "$days" in '' | *[!0-9]* | 0*) fail "BACKUP_KEEP_DAYS must be a whole number from 1" ;; esac
case "${1:-}" in '' | --keep-all) ;; *) fail "unknown option $1" ;; esac

mkdir -p "$folder"
file="$folder/fihnancee-backup-$(date +%Y%m%d-%H%M%S).dump"
[ ! -e "$file" ] && [ ! -e "$file.tmp" ] || fail "there is a backup from this very second, try again"
trap 'rm -f "$file.tmp"' EXIT

compose exec -T db pg_dump -U postgres -Fc fihnancee > "$file.tmp" || fail "the database could not be saved"
readable "$file.tmp" || fail "the new backup cannot be read, so it does not count"
mv "$file.tmp" "$file"

# Only names this script makes, and never the new one.
[ -n "${1:-}" ] || find "$folder" -maxdepth 1 -type f ! -path "$file" -mmin "+$((days * 1440))" \
	-name 'fihnancee-backup-[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9].dump' \
	-exec rm -f {} +
echo "$file"
