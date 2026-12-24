#!/usr/bin/env bash
# B-132 test: the rendered night stop and dump check against the fake docker. Called by render.yml: night-stop.sh <folder with the rendered scripts>
set -euo pipefail
work=$1
export FAKE=$work/fake-night PATH=$work/bin:$PATH
backups=$work/mnt/immich-camellia/backups
mkdir -p "$FAKE" "$work/bin" "$backups" "$work/opt/immich-camellia"
touch "$work/opt/immich-camellia/compose.yml"
stub() { printf '#!/bin/bash\n%s\n' "$2" >"$work/bin/$1"; chmod +x "$work/bin/$1"; }
# shellcheck disable=SC2016
stub systemctl 'cat "$FAKE/offsite" || exit 1; [[ $1 != is-active || $(<"$FAKE/offsite") == active ]] || exit 3'
# shellcheck disable=SC2016
stub pgrep '[[ ! -e $FAKE/pgrep-fails ]] || exit 2; [[ -e $FAKE/ssh ]]'
# shellcheck disable=SC2016
stub sleep 'echo >>"$FAKE/slept"; if [[ -e $FAKE/ssh-ends ]]; then rm -f "$FAKE/ssh"; fi'

dump() { # B-132: <file> <rows> [cut]
  {
    printf 'COPY public.album (id) FROM stdin;\nx\n\\.\nCOPY public.asset (id) FROM stdin;\n'
    for ((i = 0; i < $2; i++)); do echo "row$i"; done
    [[ ${3-} == cut ]] || printf '\\.\n--\n-- PostgreSQL database dump complete\n--\n\n\\unrestrict key\n'
  } | gzip >"$1"
}
good=$backups/immich-db-backup-20261225T020000-v3.4.3-pg14.sql.gz
reset() {
  rm -rf "$FAKE" "$backups"
  mkdir -p "$FAKE" "$backups"
  echo running >"$FAKE/state"; echo inactive >"$FAKE/offsite"; echo 3 >"$FAKE/photos"; : >"$FAKE/log"
  dump "$good" 3
}
fails=0
expect() { # B-132: <case> <exit code> <state after> <text in the output>
  local out rc=0
  out=$("$work/immich-night-stop" 2>&1) || rc=$?
  if [[ $rc != "$2" || $(<"$FAKE/state") != "$3" || $out != *"$4"* ]]; then
    echo "night-stop: FAILED: $1: exit $rc, state $(<"$FAKE/state"), output: $out" >&2
    fails=1
  fi
  if [[ $3 == running && $out == *"is off"* ]]; then echo "night-stop: FAILED: $1 claims it is off" >&2; fails=1; fi
}

reset; expect "good dump" 0 created "immich-camellia is off"
grep -q 'update --restart=no' "$FAKE/log" || { echo "night-stop: FAILED: old restart policy kept" >&2; fails=1; }
reset; echo created >"$FAKE/state"; expect "already off" 0 created ""
reset; rm "$good"; expect "no dump" 1 running "none from the last 4 hours"
reset; touch -d '-5 hours' "$good"; expect "old dump" 1 running "none from the last 4 hours"
reset; dump "$good" 3 cut; expect "dump cut off, gzip whole" 1 running "no end line"
reset; truncate -s -9 "$good"; expect "gzip cut off" 1 running "is damaged"
reset; echo 4 >"$FAKE/photos"; expect "photo added after the dump" 1 running "it holds 3 photos and videos, the database 4"
reset; echo activating >"$FAKE/offsite"; expect "off-site backup runs" 1 running "off-site backup is running"
[[ $(wc -l <"$FAKE/slept") == 30 ]] || { echo "night-stop: FAILED: did not wait 30 minutes" >&2; fails=1; }
reset; rm "$FAKE/offsite"; expect "systemctl does not answer" 1 running "off-site backup is running, or systemctl"
reset; touch "$FAKE/ssh"; expect "Ansible run" 1 running "logged in over SSH"
reset; touch "$FAKE/ssh" "$FAKE/ssh-ends"; expect "Ansible run that ends" 0 created "is off"
reset; touch "$backups/immich-db-backup-x.sql.gz.tmp"; expect "dump being written" 1 running "dump is being written"
reset; touch "$FAKE/pgrep-fails"; expect "pgrep fails" 1 running "or pgrep fails"
reset; rm -r "$backups"; expect "no dump folder" 1 running "its folder cannot be read"
reset; touch "$FAKE/ssh-late"; expect "login during the dump check" 1 running "logged in over SSH"
reset; touch "$FAKE/stuck"; expect "stop fails halfway, start brings it back" 1 running "did not stop cleanly"
reset; touch "$FAKE/stuck" "$FAKE/no-start"; expect "stop and start fail" 1 created "is half stopped"
exit "$fails"
