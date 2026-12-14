#!/usr/bin/env bash
# B-104 proof (ADR-025): VM 120's B2 key can hide a throwaway file but cannot delete a version of it.
# Run on VM 120 as root, outside the no-touch windows: offsite-delete-proof.sh (B-104)
set -euo pipefail
# Output also goes to the journal, so Loki holds the times (identifier offsite-delete-proof, B-104)
exec > >(tee >(logger -t offsite-delete-proof)) 2>&1
say() { echo "$(date '+%F %T %z') $*"; }
# No-touch windows, nothing starts from 01:45 (backup-policy.md, B-104)
hm=$(( 10#$(TZ=Asia/Bangkok date +%H%M) ))
if (( (hm >= 145 && hm < 330) || (hm >= 415 && hm < 450) )); then
  say "inside a backup no-touch window (01:45-03:30, 04:15-04:50 +07): not started"; exit 1
fi
# Read, never sourced or printed: bucket name, key and version ID stay off the output (INC-002)
envval() { local v; v=$(grep -m1 "^$1=" /etc/offsite-backup.env | cut -d= -f2-); [[ -n $v ]] || { echo "$1 missing in /etc/offsite-backup.env" >&2; return 1; }; printf '%s' "$v"; }
repo=$(envval RESTIC_REPOSITORY); repo=${repo#s3:}; repo=${repo#https://}
host=${repo%%/*}; bucket=${repo#*/}; bucket=${bucket%%/*}
region=${host#s3.}; region=${region%%.*}
[[ $host == s3.*.backblazeb2.com && -n $bucket && $bucket != "$repo" ]] || { say "RESTIC_REPOSITORY is not a B2 S3 URL"; exit 1; }
# Outside restic's config, data/, index/, keys/, locks/ and snapshots/ (ADR-025)
url="https://$host/$bucket/scratch-proof/b104-$(date +%Y%m%dT%H%M%S).txt"
kid=$(envval AWS_ACCESS_KEY_ID); ksecret=$(envval AWS_SECRET_ACCESS_KEY)
hdr=$(mktemp); body=$(mktemp); trap 'rm -f "$hdr" "$body"' EXIT
# Credentials go to curl on stdin, never in argv (INC-002)
s3() { printf 'user = "%s:%s"\n' "$kid" "$ksecret" \
  | curl -sS -m 30 -K - --aws-sigv4 "aws:amz:$region:s3" -o "$body" -D "$hdr" -w '%{http_code}' "$@"; }

put=$(s3 -X PUT --data-binary "B-104 throwaway file, $(date -Is)" "$url") || true
vid=$(awk 'tolower($1) == "x-amz-version-id:" {print $2}' "$hdr" | tr -d '\r')
say "PUT throwaway file: $put, version ID $([[ -n $vid ]] && echo returned || echo missing) (expect 200, returned)"
[[ $put == 200 && -n $vid ]] || { say "upload failed: proof not run"; exit 1; }
hide=$(s3 -X DELETE "$url") || true
say "DELETE by name: $hide (expect 204, file hidden)"
get=$(s3 "$url?versionId=$vid") || true
say "GET that version: $get (expect 200, still readable)"
del=$(s3 -X DELETE "$url?versionId=$vid") || true
# Only the S3 error code: a 403 for another reason (clock, signature) must not pass as proof (B-104)
code=$(grep -o '<Code>[^<]*</Code>' "$body" | sed 's/<[^>]*>//g' || true)
say "DELETE that version: $del ${code:-no error code} (expect 403 AccessDenied, key cannot delete versions)"
if [[ $hide == 204 && $get == 200 && $del == 403 && $code == AccessDenied ]]; then
  say "proof passed: the hidden throwaway version stays until the lifecycle removes it"
else
  say "proof failed: see the codes above"; exit 1
fi
