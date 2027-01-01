#!/bin/bash
# Managed by Ansible (roles/polka, ADR-035). Makes the nightly dump, then keeps a copy of the newest one in latest/
# ADR-035 #5: only latest/ goes off-site. A failed dump leaves the old copy there, so no good copy is pushed out by an empty folder
set -euo pipefail
umask 077
export BACKUP_DIR="${BACKUP_DIR:-/opt/backups/polka}"
"${POLKA_DIR:-/opt/polka}/backup.sh"

newest=$(find "$BACKUP_DIR" -path '*/20??-??-??/polka.dump' | sort | tail -n 1)
mkdir -p "$BACKUP_DIR/latest"
install -m 600 "$newest" "$BACKUP_DIR/latest/.polka.dump.tmp"
mv "$BACKUP_DIR/latest/.polka.dump.tmp" "$BACKUP_DIR/latest/polka.dump"
