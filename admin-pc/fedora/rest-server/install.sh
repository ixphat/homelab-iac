#!/bin/bash
# Installs the pinned rest-server and its unit on the Fedora PC (ADR-006, B-29). Run as root from this folder.
# Does not start it: htpasswd and restic init come first (docs/archive/admin-pc-session-2026-11-24.md, B-29).
set -euo pipefail
cd "$(dirname "$0")"

version=0.14.0
# From the release's SHA256SUMS, whose signature checked good against restic key CF8F18F2844575973F79D4E191A6868BD3F7A907
sha256=4c9c95bc079a0334e81fad379b19dc5c3353c71c2c88d652cafce2081c2b1c66
# HDD mount point, set by the owner from findmnt (runbook B29.1); never guessed
hdd=${HOMELAB_OFFSITE_HDD:-}

[[ $hdd == /* ]] || { echo "Set HOMELAB_OFFSITE_HDD to the HDD's mount point: stop" >&2; exit 1; }
[[ $hdd != /home* && $hdd != /root* && $hdd != /run/user* ]] || { echo "$hdd is hidden by the unit's ProtectHome: stop" >&2; exit 1; }
mountpoint -q "$hdd" || { echo "$hdd is not a mount point: stop" >&2; exit 1; }

dnf install -y restic httpd-tools

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -sSLo "$tmp/rs.tgz" "https://github.com/restic/rest-server/releases/download/v$version/rest-server_${version}_linux_amd64.tar.gz"
echo "$sha256  $tmp/rs.tgz" | sha256sum -c -
tar xzf "$tmp/rs.tgz" -C "$tmp"
install -o root -g root -m 0755 "$tmp/rest-server_${version}_linux_amd64/rest-server" /usr/local/bin/rest-server

id rest-server >/dev/null 2>&1 || useradd --system --no-create-home --home-dir / --shell /usr/sbin/nologin rest-server
install -d -o rest-server -g rest-server -m 0700 "$hdd/rest-server"
install -d -o root -g rest-server -m 0750 /etc/rest-server
sed "s|@DATA@|$hdd/rest-server|g" rest-server.service > "$tmp/unit"
install -o root -g root -m 0644 "$tmp/unit" /etc/systemd/system/rest-server.service
systemctl daemon-reload
/usr/local/bin/rest-server --version
