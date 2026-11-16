#!/usr/bin/env bash
# Builds Gatus from source with the pins in ansible/roles/gatus/defaults/main.yml (R-031).
# Run on the controller (WSL): scripts/build-gatus.sh -> build/gatus and its SHA-256.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
defaults=$repo/ansible/roles/gatus/defaults/main.yml
pin() { sed -n "s/^$1: *\"\{0,1\}\([0-9A-Za-z.]*\).*/\1/p" "$defaults"; }
version=$(pin gatus_version) commit=$(pin gatus_commit) want=$(pin gatus_sha256)
go_version=$(pin gatus_go_version) go_sha=$(pin gatus_go_sha256)
goroot=$HOME/.local/$go_version
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Pinned Go toolchain, verified before unpacking
if [ ! -x "$goroot/bin/go" ]; then
  curl -fsSLo "$work/go.tgz" "https://go.dev/dl/$go_version.linux-amd64.tar.gz"
  echo "$go_sha  $work/go.tgz" | sha256sum -c --quiet -
  mkdir -p "$goroot" && tar -xzf "$work/go.tgz" -C "$goroot" --strip-components=1
fi

# Source at the pinned tag; fail if the tag was moved to another commit
git -c advice.detachedHead=false clone -q --depth 1 --branch "$version" https://github.com/TwiN/gatus.git "$work/src"
got=$(git -C "$work/src" rev-parse HEAD)
[ "$got" = "$commit" ] || { echo "tag $version is $got, pinned $commit" >&2; exit 1; }

# Static, reproducible build: modules checked against go.sum + sum.golang.org, no toolchain download
mkdir -p "$repo/build"
(cd "$work/src" && CGO_ENABLED=0 GOOS=linux GOARCH=amd64 GOFLAGS=-mod=readonly GOTOOLCHAIN=local \
  "$goroot/bin/go" build -trimpath -ldflags='-s -w -buildid=' -o "$repo/build/gatus" .)

sha=$(sha256sum "$repo/build/gatus" | cut -d' ' -f1)
echo "gatus $version ($go_version): $sha"
if [ -z "$want" ]; then
  echo "gatus_sha256 is empty: put the hash above into $defaults"
elif [ "$sha" != "$want" ]; then
  echo "MISMATCH: pinned gatus_sha256 is $want" >&2; exit 1
else
  echo "matches pinned gatus_sha256"
fi
