#!/usr/bin/env bash
# This admin PC's side of runbook 1b (R-046): receive VM 120's Syncthing folders.
# Adds only what is missing, each folder in one call with its settings, so nothing syncs before
# receive-only, ignoreDelete and versioning are set. Device IDs are never printed.
# Run as the owner (Syncthing user service running): scripts/syncthing-receiver.sh <VM 120 device ID> [dest dir]
set -euo pipefail
vm=${1:?usage: syncthing-receiver.sh <VM 120 device ID> [dest dir]}
dest=${2:-$HOME/homelab-sync}
[[ $vm =~ ^[A-Z2-7]{7}(-[A-Z2-7]{7}){7}$ ]] || { echo "not a Syncthing device ID" >&2; exit 1; }
[[ $dest == /* && $dest != *[\"\\]* ]] || { echo "dest must be an absolute path without quotes" >&2; exit 1; }
folders=(camellia backups) # = the folders in syncthing_config, ansible/roles/syncthing/defaults
st() { syncthing cli "$@"; }

# VM 120 has discovery off and can't reach the tailnet: this PC dials its static address
if ! st config devices list | grep -qx "$vm"; then
  st config devices add-json "{\"deviceID\":\"$vm\",\"name\":\"docker\",\"addresses\":[\"tcp://192.168.1.20:22000\"]}"
fi

install -d -m 700 "$dest" # mode on dest only; parents get the default

# camellia: skip what backup-policy.md excludes (Immich regenerates it); written before the folder
# is added, so a new receiver never pulls it. An existing, different .stignore is only reported.
ign=$'/thumbs\n/encoded-video'
install -d -m 700 "$dest/camellia"
if [[ ! -e $dest/camellia/.stignore ]]; then
  printf '%s\n' "$ign" >"$dest/camellia/.stignore"
elif [[ $(<"$dest/camellia/.stignore") != "$ign" ]]; then
  echo "camellia: .stignore differs from backup-policy.md (/thumbs, /encoded-video), fix by hand" >&2; exit 1
fi

for f in "${folders[@]}"; do
  if ! st config folders list | grep -qx "$f"; then
    st config folders add-json "{\"id\":\"$f\",\"label\":\"$f\",\"path\":\"$dest/$f\",\"type\":\"receiveonly\",\"ignoreDelete\":true,
      \"versioning\":{\"type\":\"staggered\",\"params\":{\"maxAge\":\"31536000\"}},\"devices\":[{\"deviceID\":\"$vm\"}]}"
  fi
  # An existing folder is never changed, only checked
  type=$(st config folders "$f" type get) del=$(st config folders "$f" ignore-delete get)
  ver=$(st config folders "$f" versioning type get) shared=$(st config folders "$f" devices list | grep -cx "$vm" || true)
  echo "$f: type=$type ignoreDelete=$del versioning=$ver shared_with_vm120=$shared"
  [[ $type == receiveonly && $del == true && $ver == staggered && $shared == 1 ]] || { echo "$f: not as runbook 1b requires, fix in the GUI" >&2; exit 1; }
done
