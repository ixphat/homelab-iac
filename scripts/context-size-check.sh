#!/usr/bin/env bash
# B-72: files loaded into the agent's context stay under a size cap; raising a cap needs the owner's OK.
# Usage: scripts/context-size-check.sh [repo root]
set -euo pipefail
shopt -s nullglob
cd "${1:-$(dirname "$0")/..}"
fail=0
cap() { # max-lines max-bytes files...
  local lines=$1 bytes=$2 f l b; shift 2
  for f in "$@"; do
    [ -f "$f" ] || { echo "::error::context-size: $f missing" >&2; fail=1; continue; }
    l=$(wc -l < "$f") b=$(wc -c < "$f")
    if [ "$l" -gt "$lines" ] || [ "$b" -gt "$bytes" ]; then
      echo "::error::context-size: $f has $l lines, $b bytes; cap $lines lines, $bytes bytes. Shorten it or move detail to docs/" >&2
      fail=1
    fi
  done
}
cap 100 12000 CLAUDE.md
cap 40 6500 .claude/rules/*
cap 25 2000 .claude/skills/*/*
cap 30 2000 .claude/agents/*
[ "$fail" = 0 ] && echo "context-size: all files under their caps"
exit "$fail"
