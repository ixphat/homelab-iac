#!/usr/bin/env bash
# B-132: the owner starts, stops or checks one Immich instance on VM 120 by hand; no container is removed
# B-132 usage, in the clone: scripts/immich-switch.sh <start|stop|check> <family|camellia>
set -euo pipefail
usage() { echo "usage: scripts/immich-switch.sh <start|stop|check> <family|camellia>" >&2; exit 2; }
[[ $# == 2 && $2 =~ ^(family|camellia)$ ]] || usage
compose="sudo docker compose -f /opt/immich-$2/compose.yml"
case $1 in
  start) remote="$compose up --detach --wait" ;;
  # B-132: up --no-start starts nothing; it drops an old "always" policy, which would start the instance again after a reboot
  stop) remote="$compose stop --timeout 60 && $compose up --no-start" ;;
  check) remote="sudo immich-dump-check $2" ;;
  *) usage ;;
esac
now=$((10#$(TZ=Asia/Bangkok date +%H%M)))
if [[ $1 != check ]] && ((now >= 145 && now < 330 || now >= 415 && now < 450)); then
  echo "immich-switch: not now, the dump and the backups run (01:45-03:30, 04:15-04:50 Bangkok)" >&2
  exit 1
fi
[[ $1 != stop ]] || echo "Note: changes since the last dump (02:00) stay only in the database and the VM backup. Left on, it gets a dump first and stops at 05:00."
cd "$(dirname "$0")/.."
trap 'rbw lock || echo "immich-switch: RBW MAY STILL BE UNLOCKED, run: rbw lock" >&2' EXIT
rbw unlock
# shellcheck disable=SC2016
ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh phat@192.168.1.20 "$1"' immich-switch "$remote"
