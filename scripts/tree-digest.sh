#!/usr/bin/env bash
# R-046 copy proof: per folder, file count, bytes and one sha256 over the sorted "hash  path" list.
# Prints only counts and digests, never file names or content; skips Syncthing's own top-level .st* entries.
# This PC: scripts/tree-digest.sh ~/homelab-sync/backups ~/homelab-sync/camellia
# VM 120:  ssh phat@192.168.1.20 'sudo bash -s -- /opt/backups /mnt/immich-camellia' < scripts/tree-digest.sh
set -euo pipefail
for d in "$@"; do
  cd "$d"
  list=$(find . -type f ! -path './.st*' -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum)
  files=$(grep -c . <<<"$list" || true)
  bytes=$(find . -type f ! -path './.st*' -printf '%s\n' | awk '{s += $1} END {print s + 0}')
  echo "$d: files=$files bytes=$bytes digest=$(sha256sum <<<"$list" | cut -c1-16)"
done
