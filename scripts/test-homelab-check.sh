#!/usr/bin/env bash
# B-76: runs the rendered homelab-check with stub commands; checks each result, the Discord text and the exit code.
# B-76, B-134: --discord <rendered script> prints only the Discord part, one block per message; that makes ansible/tests/homelab-check-discord.txt after a wanted change.
# shellcheck disable=SC2016
set -uo pipefail
ansible=$(cd "$(dirname "$0")/../ansible" && pwd)
golden=$ansible/tests/homelab-check-discord.txt
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
export S=$t/s NOW=1798506000 DOW=1 # B-76: Tuesday 2026-12-29 08:00 +07; DOW is what the script sees as the weekday
r=$t/root prom=$t/root/var/lib/prometheus/node-exporter/homelab-check.prom
if [ "${1-}" = --discord ]; then src=$2; else
  render() { # B-132: <folder> <family on> <camellia on>
    mkdir -p "$t/$1"
    (cd "$ansible" && TMPDIR=$t/$1 ansible-playbook -i localhost, tests/render-scripts.yml \
      -e "{\"immich_on\": {\"family\": $2, \"camellia\": $3}}" >"$t/$1.log" 2>&1) || { tail -30 "$t/$1.log"; return 1; }
  }
  pids=()
  render on true true & pids+=($!)
  render off false true & pids+=($!)
  render both-off false false & pids+=($!)
  render_access() { # B-52: an inventory copy without the vault, so each host's own variables count
    mkdir -p "$t/inv/group_vars/all"; cp "$ansible/inventory.yml" "$t/inv/"; cp "$ansible/group_vars/all/main.yml" "$t/inv/group_vars/all/"
    (cd "$ansible" && ansible-playbook -i "$t/inv/inventory.yml" tests/homelab-access.yml -e "access_out=$t/access.json" >"$t/access.log" 2>&1) \
      || { tail -30 "$t/access.log"; return 1; }
  }
  render_access & pids+=($!)
  for p in "${pids[@]}"; do wait "$p" || exit 1; done
  src=$t/on/homelab-render-test/homelab-check
  python3 "${0%/*}/test-homelab-access.py" "$t/access.json" >"$t/access-test" 2>&1 & access_test=$!
fi
mkdir "$t/bin" "$t/py"
sandbox() { sed -E "s#/(etc|mnt|var/lib)/#$r/\1/#g; s#/usr/local/lib#$t/lib#g" "$1" >"$t/check"; }
mkdir "$t/lib"; sed -E "s#/(etc|var/lib)/#$r/\1/#g" "$ansible/files/homelab_discord.py" >"$t/lib/homelab_discord.py"
sandbox "$src"
# B-52: only the answers; scripts/test-homelab-access.py tests the comparison itself
cat >"$t/lib/homelab_access.py" <<'PY'
import os, sys
on = lambda n: os.path.exists(f"{os.environ['S']}/{n}")
if on("access-unknown"):
    print("unknown\tcaddy\taccount root has an unknown SSH key (authorized_keys, line 3)")
if on("access-missing"):
    print("missing\tgatus\tthe sudo rule for phat")
if on("access-unread"):
    print("unread\tcaddy\tcould not read who has access: no answer in time")
if on("access-crash"):
    sys.exit(1)
print("note\tpve\taccess (B-52): 13 of 13 lists read\ndone")
PY

stub() { printf '#!/bin/bash\non() { [ -e "$S/$1" ]; }\n%s\n' "$2" >"$t/bin/$1"; chmod +x "$t/bin/$1"; }
# B-76: what any host answers; each file in $S switches one fault on
guest='answer() {
  case "$*" in
    *curl*) ! on monitoring-down ;;
    *"openssl x509 -checkend"*) ! on certs-expiring && ! on certs-unreadable ;;
    *"openssl x509 -noout"*) ! on certs-unreadable ;;
    "id -nG alloy") on groups-unreadable && return 1; on groups-wrong && echo "alloy adm" || echo "alloy systemd-journal" ;;
    find*) on offsite-old || on vm-down || echo /var/lib/offsite-backup/last-ok ;;
    true) ;;
    bash*) on hosts-unreadable && return 1; printf "apt curl\nservice cron\n"; on drift && echo "apt nmap"; true ;;
  esac
}'
stub pct "$guest"'
if [ "$1" = list ]; then on list-fails && exit 1; printf "VMID Status Name\n"; on no-guests || printf "115 running caddy\n121 running terminal\n"; exit 0; fi
shift 3; answer "$@"'
stub qm "$guest"'
if [ "$1" = list ]; then printf " VMID NAME\n"; on no-guests || printf " 120 docker\n"; exit 0; fi
on vm-down && exit 1
shift 4; out=$(answer "$@"); rc=$?; jq -n --arg o "$out" --argjson rc $rc "{\"out-data\": \$o, exitcode: \$rc}"'
stub runuser "$guest"'
shift 3; answer "$@"'
stub id "$guest"'
answer id "$@"'
stub df 'on df-fails && exit 1; echo Use%; on disk-full && echo " 91%" || echo " 40%"'
stub mountpoint '! on unmounted'
stub lvs 'on lvs-fails && exit 5; on pool-full && echo "  90.10  12.00" || echo "  50.00  10.00"'
stub systemctl 'on killed && { kill -TERM $PPID; sleep 0.2; }; ! on units-stopped'
stub tailscale 'echo 100.64.0.1'
stub openssl 'if [ "$1" = s_client ]; then on certs-unreadable || echo CERT; exit 0; fi
grep -q CERT && ! { on certs-expiring && [ "$2" = -checkend ]; }'
stub nft 'on nft-fails && exit 1; on nft-tables && echo "table inet proxmox-firewall"; true'
stub date 'on bad-date && [ "$1" = -d ] && exit 1; case "$*" in +%s) echo "$NOW" ;; +%u) echo "$DOW" ;; *) exec /usr/bin/date "$@" ;; esac'
cat >"$t/py/sitecustomize.py" <<'PY'
import io, json, os, re, time, urllib.request
S = os.environ["S"]
time.sleep = lambda s: None
on = lambda n: os.path.exists(f"{S}/{n}")
def urlopen(req, data=None, timeout=None):
    url = req if isinstance(req, str) else req.full_url
    if "tailscale" in url:
        if on("api-down"):
            raise OSError("down")
        return io.BytesIO(json.dumps({"access_token": "x"} if "oauth" in url else {"acls": [1] if on("policy-differs") else []}).encode())
    if on("discord-down"):
        raise OSError("down")
    e = json.loads(req.data)["embeds"][0]
    with open(f"{S}/sent", "a") as f:
        f.write(f"[{url.rsplit('/', 1)[1]}] {e['title']}\n{re.sub(r'\]\([^)]*\)', ']', e['description'])}\n")
urllib.request.urlopen = urlopen
PY

fail=0
bad() { echo "::error::homelab-check, $name: $*"; fail=1; }
setup() { # B-76: a clean host, then the named faults
  name=$1; shift
  rm -rf "$r" "$S"; mkdir -p "$S" "$r"/etc/{homelab-software-baseline,pve/nodes/pve} "$r"/mnt/data1tb/{pve-backup/dump,immich-family/backups,immich-camellia/backups} "${prom%/*}"
  touch "$r"/mnt/data1tb/pve-backup/dump/vzdump-{lxc-115,qemu-120}-x.zst "$r"/mnt/data1tb/immich-{family,camellia}/backups/immich-db-backup-1.sql.gz
  for h in pve $(grep -oP '^ *drift \K[a-z0-9]+(?= (yes|no) )' "$t/check"); do printf 'apt curl\nservice cron\n' >"$r/etc/homelab-software-baseline/$h.txt"; done
  echo '{"acls": []}' >"$r/etc/homelab-tailscale-policy.json"
  printf 'TS_CLIENT_ID=x\nTS_CLIENT_SECRET=x\n' >"$r/etc/homelab-tailscale-oauth"
  mkdir -p "$r/var/lib"
  echo https://discord.invalid/urgent >"$r/etc/homelab-discord-webhook"; echo https://discord.invalid/later >"$r/etc/homelab-discord-webhook-later"
  echo '[OPTIONS]' >"$r/etc/pve/nodes/pve/host.fw"
  local f; for f in "$@"; do touch "$S/$f"; done
}
run() { # B-76: prints name, exit code and Discord bodies with the sandbox path taken out
  rm -f "$S/sent"
  PATH=$t/bin:$PATH PYTHONPATH=$t/py bash "$t/check" "$@" >"$t/out" 2>"$t/err"; rc=$?
  { echo "== $name: exit $rc"; cat "$S/sent" 2>/dev/null; } | sed "s#$r##g" >>"$t/discord"
}
old_times() { grep -E '_result|_timestamp' "$prom" | sed -E "s/(timestamp_seconds.*) [0-9]+$/\1 1000/" >"$t/old" && cp "$t/old" "$prom"; }
want() { # B-76: <value> <new|1000|none> <check>...
  local v=$1 when=$2 c got; shift 2; [ "$when" = new ] && when=$NOW; [ "$when" = none ] && when=
  for c in "$@"; do
    got=$(awk -v c="{check=\"$c\"}" '$1 == "homelab_check_result" c {a = $2} $1 == "homelab_check_last_run_timestamp_seconds" c {b = $2} END {print a "|" b}' "$prom" 2>/dev/null)
    [ "$got" = "$v|$when" ] || bad "$c is '$got', want '$v|$when' (result|time)"
  done
}
all=(data-disk-space guest-disk-pool guest-backups immich-family-dumps immich-camellia-dumps monitoring-running security-updates-timer disk-health-watch
  expiring-keys internal-certificates log-reader-rights offsite-backup firewall-takeover software-drift tailscale-policy access-unknown access-missing)
new=1; [ "${1-}" = --discord ] && new=0 # B-76: the script before B-76 writes no results
check() { [ $new = 0 ] || "$@"; }

setup passed; run; check want 1 new "${all[@]}"
check test ! -s "$t/err" || bad "a good run wrote to stderr: $(head -3 "$t/err")"
if [ $new = 1 ]; then
  grep -vqE '^(# TYPE homelab_check_[a-z_]+ gauge|homelab_check_(result|last_run_timestamp_seconds|max_age_seconds)\{check="[a-z-]+"\} -?[0-9]+)$' "$prom" && bad "unexpected line in the results file"
  [ "$(grep -c '^# TYPE' "$prom") $(cut -d'{' -f1 "$prom" | uniq | sort | uniq -d)" = "3 " ] || bad "lines of one metric are not together"
  [ "$(stat -c %a "$prom") $(ls "${prom%/*}")$(ls -d "$r"/var/lib/homelab-check.* 2>/dev/null)" = "644 homelab-check.prom" ] || bad "file mode or leftover temporary file"
  [ "$(grep -cE 'max_age_seconds\{check="(software-drift"\} 612000|guest-backups"\} 93600)$' "$prom")" = 2 ] || bad "wrong maximum age"
  diff <(grep -oP '(^|[ (])(failed|passed|unsure|"\$verdict"|not_due) \K[a-z-]+(?=( "| pve "| Tailscale "|$|;| ;;))' "$t/check" | sort -u) <(printf '%s\n' "${all[@]}" | sort) || bad "check names in the script differ from this test's list"
  diff <(grep -oP 'max_age_seconds\{check="\K[a-z-]+' "$prom" | sort) <(printf '%s\n' "${all[@]}" | sort) || bad "homelab_checks differs from this test's list"
  grep -A1 'firewall-takeover:$' "$ansible/group_vars/all/main.yml" | grep -qF 'cis: []' || bad "firewall-takeover has a CIS number, but it does not prove that pve's firewall is on (B-43)"
  old_times
fi
DOW=2 run; check want 1 1000 software-drift; check want 1 new guest-backups tailscale-policy

setup tuesday-first-run; DOW=2 run; check want -1 none software-drift
setup drift-by-hand; DOW=2 run --drift; check want 1 new software-drift
setup test-message; run --test; check test ! -e "$prom" || bad "--test must not touch the results"

# B-134: "is back" once, and never for a check that did not run (not due, unreadable, crashed)
setup told disk-full pool-full drift; run; rm "$S"/{disk-full,pool-full,drift}; touch "$S/lvs-fails"
DOW=2; name=told-2-one-fixed; run; DOW=1
touch "$S/df-fails"; name=told-3-crashed; run; rm "$S"/{df-fails,lvs-fails}
name=told-4-rest-fixed; run; name=told-5-quiet; run

setup failed disk-full pool-full units-stopped monitoring-down certs-expiring groups-wrong offsite-old nft-tables drift policy-differs access-unknown access-missing
rm "$r"/mnt/data1tb/pve-backup/dump/*115* "$r"/mnt/data1tb/immich-family/backups/*; echo 'nftables: 1' >>"$r/etc/pve/nodes/pve/host.fw"
mapfile -t faulty < <(printf '%s\n' "${all[@]}" | grep -vx immich-camellia-dumps)
NOW=1826000000 run; NOW=1826000000 check want 0 new "${faulty[@]}"; NOW=1826000000 check want 1 new immich-camellia-dumps
setup some-wrong-some-unreadable groups-wrong drift vm-down; run; check want 0 new log-reader-rights software-drift # B-134: a machine that is off is not named as bad
setup policy-and-drift policy-differs drift; run; check want 0 new tailscale-policy software-drift; check want 1 new firewall-takeover

# B-52: one Urgent message for a test key, no "resolved" while its machine cannot be read, "resolved" once after its removal
setup access-key access-unknown; run; check want 0 new access-unknown; check want 1 new access-missing
rm "$S/access-unknown"; touch "$S/access-unread"; name=access-key-unread; run; check want -1 "$NOW" access-unknown access-missing
rm "$S/access-unread"; touch "$S/access-crash"; name=access-crash; run; check want -1 "$NOW" access-unknown access-missing
rm "$S/access-crash"; name=access-key-gone; run; check want 1 new access-unknown access-missing; name=access-quiet; run
setup access-by-hand access-unknown; run --access; check test ! -e "$prom" || bad "--access must not touch the results"
grep -q 'unknown.*caddy.*line 3' "$t/out" || bad "--access does not print the finding"

setup could-not-run; run; check old_times
touch "$S"/{access-unread,unmounted,lvs-fails,list-fails,certs-unreadable,groups-unreadable,vm-down,nft-fails,hosts-unreadable,api-down}
name=could-not-run-2; run
check want -1 1000 data-disk-space guest-disk-pool guest-backups internal-certificates log-reader-rights offsite-backup firewall-takeover software-drift tailscale-policy access-unknown access-missing
check want 1 new monitoring-running expiring-keys
DOW=2; name=not-due-keeps-could-not-run; run; check want -1 1000 software-drift; DOW=1

setup no-guests no-guests; run; check want -1 none guest-backups
setup failed-and-unreadable list-fails nft-fails; echo 'nftables: 1' >>"$r/etc/pve/nodes/pve/host.fw"; run; check want 0 new firewall-takeover; check want -1 none guest-backups
setup mistyped-date bad-date; run; check want -1 none expiring-keys; check want 1 new internal-certificates

setup crashed; run; check old_times; touch "$S/df-fails"
name=crashed-2; run; check want -1 1000 "${all[@]}"
setup monday-drift drift; run; check old_times; touch "$S/df-fails"
DOW=2; name=tuesday-crash; run; check want 0 1000 software-drift; check want -1 1000 guest-backups; DOW=1
setup killed; run; check old_times; touch "$S/killed"
name=killed-2; run; check want 1 new data-disk-space monitoring-running; check want -1 1000 disk-health-watch tailscale-policy software-drift

if [ $new = 1 ]; then # B-76: a switched-off check is a row without code
  sed -i 's/^declare -A max_hours=(/&[switched-off]=26 /' "$t/check"
  setup switched-off; run; want -1 none switched-off; want 1 new guest-backups
  sed -i 's/\[switched-off\]=26 //' "$t/check"; sed -i '/^== switched-off/d' "$t/discord"
fi

setup discord-down discord-down disk-full; run; check want 0 new data-disk-space; check want 1 new tailscale-policy
setup results-not-writable disk-full; rm -r "${prom%/*}"; run
[ $new = 0 ] || grep -q 'could not write' "$t/err" || bad "no journal line about the failed write"
[ -z "$(ls -d "$r"/var/lib/homelab-check.* 2>/dev/null)" ] || bad "leftover temporary file after a failed write"
setup damaged-old-file; printf 'homelab_check_result{check="software-drift"} 7\nhomelab_check_last_run_timestamp_seconds{check="software-drift"} x\n\0' >"$prom"
DOW=2 run; check want -1 none software-drift; check want 1 new guest-backups

[ $new = 1 ] || { cat "$t/discord"; exit 0; }
name="Discord text"; diff "$golden" "$t/discord" || bad "differs from $golden"

# B-132: family off, camellia on
sandbox "$t/off/homelab-render-test/homelab-check"
family=$r/mnt/data1tb/immich-family/backups/immich-db-backup-1.sql.gz camellia=$r/mnt/data1tb/immich-camellia/backups/immich-db-backup-1.sql.gz
one_each() { # B-132: every check has exactly one result
  diff <(grep -oP '^homelab_check_result\{check="\K[a-z-]+' "$prom" | sort) <(printf '%s\n' "${all[@]}" | sort) || bad "not one result per check"
}
setup off-on-purpose; echo x >"$family"; touch -d '20 days ago' "$family"
echo 'container immich-family-redis-1' >>"$r/etc/homelab-software-baseline/docker.txt"
run; one_each; want 3 new immich-family-dumps; want 1 new immich-camellia-dumps software-drift
[ ! -e "$S/sent" ] || bad "sent a message: $(cat "$S/sent")"
setup off-without-dump; : >"$family"; touch -d '20 days ago' "$camellia"
echo 'container immich-camellia-redis-1' >>"$r/etc/homelab-software-baseline/docker.txt"
run; one_each; want 0 new immich-family-dumps immich-camellia-dumps software-drift
grep -q 'immich-family is off on purpose, but no database backup is left' "$t/out" || bad "failed, but the log does not say why"
grep -q 'missing: container immich-camellia-redis-1' "$t/out" || bad "a stopped container of an instance that is on was not reported"
sandbox "$t/both-off/homelab-render-test/homelab-check"
setup both-off; echo x | tee "$family" >"$camellia"; touch -d '20 days ago' "$family" "$camellia"
printf 'container immich-%s-redis-1\n' camellia family >>"$r/etc/homelab-software-baseline/docker.txt"
run; one_each; want 3 new immich-family-dumps immich-camellia-dumps; want 1 new software-drift
[ ! -e "$S/sent" ] || bad "sent a message: $(cat "$S/sent")"
check old_times; touch "$S/df-fails"
name=both-off-crashed; run; want -1 1000 "${all[@]}"
name="access comparison (B-52)"; wait "$access_test" || bad "failed"; cat "$t/access-test"
echo "homelab-check test: fail=$fail"
exit "$fail"
