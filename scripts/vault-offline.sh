#!/usr/bin/env bash
# Opens a copy of the newest Vaultwarden backup on this PC only, then removes it (R-066): vault-offline.sh [backup folder], needs podman
set -euo pipefail
src=${1:-/mnt/c/Users/Phat/Phat/Backups/homelab-backups/vaultwarden}
cd "$(dirname "$0")/.."
img=$(sed -n 's/^vaultwarden_image: //p' ansible/roles/vaultwarden/defaults/main.yml)
day=$(find "$src" -mindepth 1 -maxdepth 1 -type d -name '20??-??-??' -printf '%f\n' | sort | tail -1)
if podman container exists vwtest; then echo 'Already running: container vwtest'; exit 1; fi
d=$(mktemp -d -p /dev/shm vwtest.XXXX)
cleanup() {
  trap '' INT TERM HUP
  podman stop -t 3 vwtest >/dev/null 2>&1 || true
  rm -rf -- "$d"
  if podman container exists vwtest || [ -e "$d" ]; then echo "NOT cleaned up: $d"; else echo 'Removed: container and copy'; fi
}
trap cleanup EXIT
umask 077
cp -- "$src/$day/db.sqlite3" "$src/$day/rsa_key.pem" "$d/"
chmod 600 "$d"/*
podman run --rm --pull=missing -v "$d:/data:Z" --entrypoint openssl "$img" req -x509 -newkey rsa:2048 -nodes -days 2 \
  -subj /CN=localhost -addext subjectAltName=DNS:localhost -keyout /data/k.pem -out /data/c.pem 2>"$d/ssl.log" ||
  { cat "$d/ssl.log"; exit 1; }
podman run -d --rm --name vwtest --cap-drop all --security-opt no-new-privileges -p 127.0.0.1:18443:8443 -v "$d:/data:Z" \
  -e ROCKET_PORT=8443 -e 'ROCKET_TLS={certs="/data/c.pem",key="/data/k.pem"}' -e SIGNUPS_ALLOWED=false \
  -e DOMAIN=https://localhost:18443 "$img" >/dev/null
ok=0
for _ in $(seq 20); do
  curl -sf --cacert "$d/c.pem" -m 2 -o /dev/null https://localhost:18443/alive && ok=1 && break
  sleep 1
done
[ "$ok" = 1 ] || { podman logs vwtest | tail -20; exit 1; }
echo "Backup of $day is running: https://localhost:18443 (the browser warns about its throwaway certificate)"
read -rp 'Press Enter when you are done, everything is then removed: '
