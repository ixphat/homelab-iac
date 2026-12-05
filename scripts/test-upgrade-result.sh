#!/usr/bin/env bash
# B-77: upgrade-result never turns a good run into FAILED (time zones, midnight, apt's skip, stamp path) and catches the bad ones.
# shellcheck disable=SC2016
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
script="$here/../ansible/roles/base/files/upgrade-result"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir "$t/bin"
printf '#!/bin/sh\necho "$START"\n' > "$t/bin/systemctl"
printf '#!/bin/sh\necho "$*" > "%s/log"\n' "$t" > "$t/bin/logger"
printf '#!/bin/sh\nfor a; do u=$a; done; echo "$u" > "%s/curl"\n' "$t" > "$t/bin/curl"
chmod +x "$t/bin/"*
printf '#!/bin/sh\n    UPGRADE_STAMP=%s/stamp\n' "$t" > "$t/apt.systemd.daily"
fail=0
shellcheck "$script" || { echo "::error::upgrade-result: shellcheck"; fail=1; }
# B-77 cases: name, service result, start ('' = unknown), stamp mtime ('' = no stamp, now = current time), HC_CHECK, expected verdict, expected ping ('' = none)
cases=(
  "run then stamp|success|2026-12-05 06:12:00 +0700|2026-12-05 06:15:00 +0700||ok|"
  "apt skipped, stamp earlier same day|success|2026-12-05 06:12:00 +0700|2026-12-05 00:30:00 +0700||ok|"
  "midnight +07: start 23:59:30, stamp 00:00:20|success|2026-12-05 23:59:30 +0700|2026-12-06 00:00:20 +0700||ok|"
  "midnight UTC: start 06:59:50 +07, stamp 07:00:10 +07|success|2026-12-05 06:59:50 +0700|2026-12-05 07:00:10 +0700||ok|"
  "start unknown, stamp now|success||now||ok|"
  "pve ping ok|success|2026-12-05 06:12:00 +0700|2026-12-05 06:15:00 +0700|apt-daily-upgrade|ok|https://hc.invalid/k/apt-daily-upgrade"
  "stamp from the day before|success|2026-12-05 06:12:00 +0700|2026-12-04 06:15:00 +0700|apt-daily-upgrade|FAILED|https://hc.invalid/k/apt-daily-upgrade/fail"
  "service failed, fresh stamp|exit-code|2026-12-05 06:12:00 +0700|2026-12-05 06:15:00 +0700||FAILED|"
  "no stamp file|success|2026-12-05 06:12:00 +0700|||FAILED|"
)
for tz in Asia/Bangkok UTC; do
  for c in "${cases[@]}"; do
    IFS='|' read -r name result start stamp hc want ping <<<"$c"
    rm -f "$t/stamp" "$t/log" "$t/curl"
    [[ -n $stamp ]] && touch -d "$stamp" "$t/stamp"
    [[ -n $start ]] && start=@$(date -d "$start" +%s)
    env -i PATH="$t/bin:/usr/bin:/bin" TZ="$tz" APT_DAILY="$t/apt.systemd.daily" SERVICE_RESULT="$result" \
      START="$start" HC_CHECK="$hc" HC_PING=https://hc.invalid/k bash "$script" 2>/dev/null
    got=$(cat "$t/log" 2>/dev/null); sent=$(cat "$t/curl" 2>/dev/null)
    [[ $got == "-t upgrade-result security update run $want"* ]] || { echo "::error::upgrade-result ($tz) $name: got '$got'"; fail=1; }
    [[ -n $stamp && $got == *unreadable* ]] && { echo "::error::upgrade-result ($tz) $name: stamp exists but logged unreadable"; fail=1; }
    [[ $sent == "$ping" ]] || { echo "::error::upgrade-result ($tz) $name: ping '$sent', want '$ping'"; fail=1; }
  done
done
# B-77: the stamp path comes from apt's own script; on a Debian/Ubuntu runner it must be apt's stamp
if [ -f /usr/lib/apt/apt.systemd.daily ]; then
  p=$(sed -n 's/^[[:space:]]*UPGRADE_STAMP=//p' /usr/lib/apt/apt.systemd.daily)
  [ "$p" = /var/lib/apt/periodic/upgrade-stamp ] || { echo "::error::upgrade-result: apt.systemd.daily stamp path is '$p'"; fail=1; }
fi
echo "upgrade-result test: fail=$fail"
exit "$fail"
