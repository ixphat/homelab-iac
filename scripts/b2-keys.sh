#!/bin/bash
# B2 application keys through the native API (the web console neither sets custom
# capabilities nor lists keys made here). Owner only: asks for a master key, saves nothing.
# Usage: b2-keys.sh list | create [vm120 | polka] | delete <key name>
#   create: a files-only key for VM 120 (ADR-012 amendment 2026-11-28, B-56) or VM 124 (ADR-035 #6)
# Prints key names and capabilities, never key IDs; create prints the new key once.
set -euo pipefail
api=https://api.backblazeb2.com/b2api/v4
caps='["listFiles","readFiles","writeFiles","readBuckets"]'

mode=${1:-}
case $mode in
  list) ;;
  create)
    case ${2:-vm120} in
      vm120) name=vm120-offsite-backup-files ;;
      polka) name=polka-offsite-backup-files ;;
      *) echo "usage: $0 create [vm120 | polka]" >&2; exit 2 ;;
    esac ;;
  delete) [[ -n ${2:-} ]] || { echo "usage: $0 delete <key name>" >&2; exit 2; } ;;
  *) echo "usage: $0 list | create [vm120 | polka] | delete <key name>" >&2; exit 2 ;;
esac

read -rsp 'Master keyID: ' id; echo
read -rsp 'Master application key: ' key; echo
# Credentials reach curl on stdin, never on its command line
auth=$(printf 'user = "%s:%s"\n' "$id" "$key" | curl -sS --fail-with-body -K - "$api/b2_authorize_account")
unset id key
acct=$(jq -r .accountId <<<"$auth")
url=$(jq -r .apiInfo.storageApi.apiUrl <<<"$auth")/b2api/v4
tok=$(jq -r .authorizationToken <<<"$auth")
unset auth
call() { curl -sS --fail-with-body -K - "$url/$1" -d "$2" <<<"header = \"Authorization: $tok\""; }
list() {
  echo "== Keys (name: capabilities | buckets | prefix); key IDs not shown"
  call b2_list_keys "{\"accountId\":\"$acct\",\"maxKeyCount\":1000}" |
    jq -r '.keys[] | "\(.keyName): \(.capabilities | join(",")) | buckets=\(.bucketIds // [] | length) | prefix=\(.namePrefix // "none")"'
}

list
case $mode in
  create)
    read -rp "Create $name with $caps? [y/N] " ok
    [[ $ok == y ]] || { echo "Nothing created"; exit 3; } # non-zero: a chained vault edit doesn't start
    read -rp 'Bucket name: ' bucket
    [[ $bucket =~ ^[A-Za-z0-9-]{6,63}$ ]] || { echo "bad bucket name" >&2; exit 1; }
    bid=$(call b2_list_buckets "{\"accountId\":\"$acct\",\"bucketName\":\"$bucket\"}" | jq -er '.buckets[0].bucketId')
    new=$(call b2_create_key "{\"accountId\":\"$acct\",\"keyName\":\"$name\",\"capabilities\":$caps,\"bucketIds\":[\"$bid\"]}")
    jq -r '"Created \(.keyName): \(.capabilities | join(",")) | buckets=\(.bucketIds | length) | prefix=\(.namePrefix // "none")"' <<<"$new"
    echo "Copy both lines into Vaultwarden now: shown once. Never paste them in chat."
    jq -r '"keyID: \(.applicationKeyId)\nkey:   \(.applicationKey)"' <<<"$new"
    ;;
  delete)
    ids=$(call b2_list_keys "{\"accountId\":\"$acct\",\"maxKeyCount\":1000}" | jq -r --arg n "$2" '.keys[] | select(.keyName == $n) | .applicationKeyId')
    n=$(grep -c . <<<"$ids" || true)
    (( n == 1 )) || { echo "need exactly one key named '$2', found $n" >&2; exit 1; }
    read -rp "Delete key '$2'? This cuts its access at once. Type the name again: " again
    [[ $again == "$2" ]] || { echo "Nothing deleted"; exit 3; }
    call b2_delete_key "{\"applicationKeyId\":\"$ids\"}" | jq -r '"Deleted \(.keyName) at '"$(date '+%F %T %Z')"'"'
    list
    ;;
esac
