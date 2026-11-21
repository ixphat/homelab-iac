#!/usr/bin/env bash
# Builds the custom Caddy from caddy/ (go.mod + go.sum) with the pins in ansible/roles/caddy/defaults/main.yml (ADR-008).
# scripts/build-caddy.sh -> build/caddy, build/caddy.modules.txt (module list = SBOM) and the binary's SHA-256.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
defaults=$repo/ansible/roles/caddy/defaults/main.yml
pin() { sed -n "s/^$1: *\"\{0,1\}\([0-9A-Za-z.]*\).*/\1/p" "$defaults"; }
go_version=$(pin caddy_go_version) go_sha=$(pin caddy_go_sha256) want=$(pin caddy_sha256)
goroot=$HOME/.local/$go_version

# Pinned Go toolchain, verified before unpacking
if [ ! -x "$goroot/bin/go" ]; then
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  curl -fsSLo "$work/go.tgz" "https://go.dev/dl/$go_version.linux-amd64.tar.gz"
  echo "$go_sha  $work/go.tgz" | sha256sum -c --quiet -
  mkdir -p "$goroot" && tar -xzf "$work/go.tgz" -C "$goroot" --strip-components=1
fi

# Static, reproducible build: every module checked against go.sum + sum.golang.org, go.mod may not change;
# no VCS stamp, so a repo commit does not change the hash
mkdir -p "$repo/build"
(cd "$repo/caddy" && CGO_ENABLED=0 GOOS=linux GOARCH=amd64 GOFLAGS="-mod=readonly -buildvcs=false" GOTOOLCHAIN=local \
  "$goroot/bin/go" build -trimpath -ldflags='-s -w -buildid=' -o "$repo/build/caddy" .)
"$goroot/bin/go" version -m "$repo/build/caddy" >"$repo/build/caddy.modules.txt"

sha=$(sha256sum "$repo/build/caddy" | cut -d' ' -f1)
echo "caddy ($go_version): $sha"
if [ -z "$want" ]; then
  echo "caddy_sha256 is empty: put the hash above into $defaults"
elif [ "$sha" != "$want" ]; then
  echo "MISMATCH: pinned caddy_sha256 is $want" >&2; exit 1
else
  echo "matches pinned caddy_sha256"
fi
