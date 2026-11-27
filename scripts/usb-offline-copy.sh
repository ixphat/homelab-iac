#!/usr/bin/env bash
# Offline copy of the B2 off-site restic repo on the owner's 32 GB USB drive (ADR-013).
# Pulls from B2 with a read-only key and no lock, writes only to the USB repo. Owner runs it
# monthly from the ExpertBook, rbw unlocked, agent idle; secrets stay in memory, never printed.
#   scripts/usb-offline-copy.sh [--init] <USB repo path>      copy all new snapshots, check 10%
#   scripts/usb-offline-copy.sh --restore-test <USB repo path> newest Vaultwarden DB: USB vs B2
set -euo pipefail
die() { echo "usb-offline-copy: $*" >&2; exit 1; }
usage="usage: usb-offline-copy.sh [--init|--restore-test] <USB repo path>"

mode=copy
case ${1:-} in --init) mode=init; shift ;; --restore-test) mode=restore-test; shift ;; esac
(( $# == 1 )) || die "$usage"
repo=$1
[[ $repo == /* ]] || die "the USB repo path must be absolute"

# The drive (checked first, so CI can test it without restic): LUKS2 + ext4 on the USB stick, passed to WSL by usbipd (ADR-013). The disk under the
# dm-crypt (and any partition) must be removable or USB; ~32 GB also rules out the 1 TB WSL disk
media=$repo
[[ $mode == init ]] && media=$(dirname "$repo")
[[ -d $media ]] || die "$media is not a folder (drive not attached, opened or mounted?)"
read -r src fstype < <(findmnt -n -o SOURCE,FSTYPE --target "$media") || die "no mount found for $media"
[[ $src == /dev/* ]] || die "$media is not on a USB drive ($fstype $src)"
[[ $(lsblk -sno TYPE "$src") == *crypt* ]] || die "$src is not on a LUKS volume"
# lsblk -s lists $src first, then its parents: the last line is the disk
read -r rm tran < <(lsblk -srno RM,TRAN "$src" | tail -1) || die "no disk found for $src"
[[ $rm == 1 || $tran == usb ]] || die "$src is not on removable media"
size=$(df -B1 --output=size "$media" | tail -1)
(( size >= 25000000000 && size <= 34000000000 )) || die "filesystem is $size bytes, not a ~32 GB drive"

# A restic repo has a config file; --init only into a missing or empty folder
if [[ $mode == init ]]; then
  [[ ! -e $repo || -z $(ls -A "$repo") ]] || die "$repo is not empty: refusing --init"
else
  [[ -f $repo/config ]] || die "$repo is not a restic repo (use --init the first time)"
fi

restic version | grep -q '^restic 0\.20\.0 ' || die "restic 0.20.0 required (same pin as VM 120)"
# The binary itself, not only its version string: it gets both passwords and the B2 key (ADR-013)
pin=$(grep -oP '^offsite_backup_restic_binary_sha256: \K[0-9a-f]{64}' \
  "$(dirname "$0")/../ansible/roles/offsite_backup/defaults/main.yml") || die "restic binary pin not found in roles/offsite_backup/defaults"
[[ $(sha256sum <"$(command -v restic)") == "$pin  -" ]] || die "$(command -v restic) is not the pinned restic 0.20.0 binary"

# Secrets from the ops account (docs/runbooks/rbw.md); never written to disk or exported
rbw unlocked 2>/dev/null || die "rbw is locked: run rbw unlock first"
b2_repo=$(rbw get --field repository homelab-b2-readonly)
key_id=$(rbw get --field username homelab-b2-readonly)
key=$(rbw get homelab-b2-readonly)
b2_pw=$(rbw get homelab-restic-b2)
usb_pw=$(rbw get homelab-restic-usb)
[[ -n $b2_repo && -n $key_id && -n $key && -n $b2_pw && -n $usb_pw ]] || die "an rbw item or field is empty"
# Region from the URL, so restic skips GetBucketLocation (needs readBuckets)
region=
[[ $b2_repo =~ ^s3:https://s3\.([a-z0-9-]+)\.backblazeb2\.com/ ]] && region=${BASH_REMATCH[1]}
# Per-command env: AWS_* for the B2 side; --no-lock keeps B2 read-only (no lock file written)
usb() { RESTIC_PASSWORD=$usb_pw restic -r "$repo" "$@"; }
from_b2() {
  RESTIC_PASSWORD=$usb_pw RESTIC_FROM_PASSWORD=$b2_pw AWS_ACCESS_KEY_ID=$key_id \
    AWS_SECRET_ACCESS_KEY=$key AWS_DEFAULT_REGION=$region restic "$@" -r "$repo" --from-repo "$b2_repo"
}
b2() {
  RESTIC_PASSWORD=$b2_pw AWS_ACCESS_KEY_ID=$key_id AWS_SECRET_ACCESS_KEY=$key \
    AWS_DEFAULT_REGION=$region restic -r "$b2_repo" --no-lock "$@"
}

if [[ $mode == restore-test ]]; then
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  file=$(usb ls --recursive latest /opt/backups/vaultwarden | { grep -E '^/opt/backups/vaultwarden/[0-9-]+/db\.sqlite3$' || true; } | sort | tail -1)
  [[ -n $file ]] || die "no Vaultwarden db.sqlite3 in the newest USB snapshot"
  usb restore latest --include "$file" --target "$tmp/usb" >/dev/null
  b2 restore latest --include "$file" --target "$tmp/b2" >/dev/null
  [[ -f $tmp/usb$file && -f $tmp/b2$file ]] || die "restore produced no file"
  result=mismatch
  [[ $(sha256sum <"$tmp/usb$file") == "$(sha256sum <"$tmp/b2$file")" ]] && result=match
  echo "usb-offline-copy restore-test: $(date -Iseconds) file=$file result=$result"
  [[ $result == match ]]
  exit
fi

SECONDS=0
[[ $mode == init ]] && from_b2 init --copy-chunker-params
# All snapshots: copy skips those already on the USB, so only new data moves
from_b2 copy --no-lock
usb check --read-data-subset 10%
echo "usb-offline-copy $mode: $(date -Iseconds) snapshots=$(usb list snapshots | wc -l)" \
  "size=$(du -sh "$repo" | cut -f1) used=$(df --output=pcent "$repo" | tail -1 | tr -d ' ')" \
  "duration=${SECONDS}s check=ok restic=0.20.0"
