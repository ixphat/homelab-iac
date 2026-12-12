#!/usr/bin/env bash
# Render every docs/assets/diagrams/*.d2 to SVG with the pinned d2 (E-168).
#   scripts/render-diagram.sh           write the SVGs
#   scripts/render-diagram.sh --check   fail if a committed SVG differs (CI)
set -euo pipefail
cd "$(dirname "$0")/.."
want=v0.10.1 # same version as security.yml, checked by test-comment-constraints.sh
[ "$(d2 --version)" = "$want" ] || { echo "d2 $want required, found: $(d2 --version 2>&1 || echo none)" >&2; exit 1; }
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
for src in docs/assets/diagrams/*.d2; do
  svg=${src%.d2}.svg
  if [ "${1:-}" = "--check" ]; then
    d2 --pad 20 "$src" "$t/out.svg" >/dev/null
    cmp -s "$t/out.svg" "$svg" || { echo "$svg is stale: run scripts/render-diagram.sh" >&2; exit 1; }
    echo "$svg is current"
  else
    d2 --pad 20 "$src" "$svg"
  fi
done
