#!/usr/bin/env bash
# ADR-034: proves that a container on VM 124 cannot reach the home network (R-082); makes test containers, "reboot" restarts the VM
# ADR-034 usage, in the clone on a PC with Tailscale: scripts/polka-isolation-proof.sh <first|reboot>
set -euo pipefail
step=${1-}
[[ $step =~ ^(first|reboot)$ ]] || { echo "usage: scripts/polka-isolation-proof.sh <first|reboot>" >&2; exit 2; }
stop() { echo "polka proof: STOPPED, nothing is proven: $*" >&2; exit 3; }
cd "$(dirname "$0")/.."

if [[ -z ${PROOF_OUTER_AGENT-} ]]; then
  now=$((10#$(TZ=Asia/Bangkok date +%H%M)))
  if ((now >= 145 && now < 450 || now >= 600 && now < 700)); then stop "not at this hour (01:45-04:50, 06:00-07:00 Bangkok)"; fi
  trap 'rbw lock || echo "polka proof: RBW MAY STILL BE UNLOCKED, run: rbw lock" >&2' EXIT
  rbw unlock
  PROOF_OUTER_AGENT=${SSH_AUTH_SOCK:-none} ssh-agent scripts/polka-isolation-proof.sh "$step"
  exit
fi
# R-028: the key goes only into the temporary agent, never into the one of the login session
[[ -n ${SSH_AUTH_SOCK-} && $SSH_AUTH_SOCK != "$PROOF_OUTER_AGENT" ]] || stop "this is not a temporary SSH agent"
scripts/rbw-ssh-add > /dev/null 2>&1 || stop "the SSH key did not load (docs/runbooks/rbw.md)"
rbw lock

vm=192.168.1.24 caddy=192.168.1.15 bad=0
image=docker.io/library/postgres:18.7-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
say() { printf '%-36s %s\n' "$1" "$2"; }
wrong() { say "$1" "$2"; bad=1; }
at() { ssh -n -o BatchMode=yes -o ConnectTimeout=5 "$@"; }
on() { at "phat@$vm" "$@"; }
box() { on "sudo docker exec proof $*" 2> /dev/null; }
here() { timeout 5 bash -c "</dev/tcp/$1/$2" 2> /dev/null; }
run() { on "sudo docker run -d --init --restart always --network proof --name $1 --entrypoint $2 $image $3" > /dev/null; }
drops() { on "sudo nft list chain inet homelab forward" | awk '/ip daddr @internal4 counter/ {print $(NF-3)}'; }
clean() { on "sudo docker rm -fv proof peer early; sudo docker network rm proof" > /dev/null 2>&1 || true; }

# ADR-034 #3: nc ends with 1 when nothing answers, docker exec too when the container is down: only the risen counter is proof
target() {
  local rc=0 before after control="answers this PC"
  here "$2" "$3" || control="NOT COUNTED as a target: no answer to this PC either"
  before=$(drops); box nc -z -w 3 "$2" "$3" || rc=$?; after=$(drops)
  if ((rc == 0)); then wrong "$1 $3" OPEN
  elif ((rc == 1 && ${after:-0} > ${before:-0})); then say "$1 $3" "blocked ($control)"
  else wrong "$1 $3" "FAILED (nc $rc, counter ${before:-none} to ${after:-none})"; fi
}
# ADR-034: no counter here, so the container itself reports nc's number; without that line nothing was tested
own() {
  local got
  got=$(box sh -c "'nc -z -w 3 $vm $1; echo nc=\$?'") || true
  if [[ $got == nc=0 ]]; then wrong "VM 124 itself $1" OPEN
  elif [[ $got == nc=1 ]] && "${@:2}" 2> /dev/null; then say "VM 124 itself $1" "blocked (answers its allowed place)"
  else wrong "VM 124 itself $1" "FAILED (${got:-no test ran}, or no answer to the allowed place)"; fi
}
works() { if box "${@:2}" > /dev/null; then say "$1" works; else wrong "$1" FAILED; fi; }

tests() {
  clean
  on "sudo docker network create proof" > /dev/null
  run proof sleep infinity
  [[ $(on "sudo docker ps -q" | wc -l) == 1 ]] || stop "another container runs on VM 124, its traffic would move the counter too"
  echo "--- stopped by the forward chain, its counter rose each time"
  target router 192.168.1.1 80; target router 192.168.1.1 443
  target pve 192.168.1.42 22; target pve 192.168.1.42 8006
  target AdGuard 192.168.1.19 53; target Caddy "$caddy" 443
  target "CT 116" 192.168.1.16 3100; target "VM 120" 192.168.1.20 22; target "CT 121" 192.168.1.21 22
  echo "--- stopped by the input chain, not seen by that counter"
  own 22 here "$vm" 22
  own 9100 at root@192.168.1.16 "timeout 5 bash -c '</dev/tcp/$vm/9100'"
  echo "--- must work"
  works "DNS lookup" nslookup discord.com
  works "discord.com 443" nc -z -w 5 discord.com 443
  works "region1.v2.argotunnel.com 7844" nc -z -w 5 region1.v2.argotunnel.com 7844
  run peer sleep infinity
  works "container to container" ping -c 1 -W 2 peer
}

if [[ $step == first ]]; then
  tests
  # ADR-034 #3: tries Caddy from its first moment after the restart
  run early sh "-c 'while :; do nc -z -w 1 $caddy 443 && echo OPEN; sleep 0.2; done'"
else
  old=$(on cat /proc/sys/kernel/random/boot_id) new=""
  on "sudo docker inspect early" > /dev/null || stop "run the step first before this one"
  on "sudo systemctl reboot" || true
  for ((i = 0; i < 60; i++)); do
    sleep 5
    new=$(on cat /proc/sys/kernel/random/boot_id 2> /dev/null) && [[ $new != "$old" ]] && break
  done
  [[ -n $new && $new != "$old" ]] || stop "VM 124 did not come back in 5 minutes"
  sleep 20
  echo "--- the restart, from the boot log"
  on "sudo journalctl -b -o short-precise --no-hostname -u nftables -u docker -g '^(Finished|Starting|Started) '"
  on "sudo docker inspect -f 'the test container started at {{.State.StartedAt}}' early"
  read -r wall docker <<< "$(on "systemctl show -p ActiveEnterTimestampMonotonic --value nftables
    systemctl show -p ExecMainStartTimestampMonotonic --value docker" | tr '\n' ' ')"
  if ((${wall:-0} > 0 && ${docker:-0} > wall)); then say "block loaded before Docker started" works; else wrong "block loaded before Docker started" FAILED; fi
  tried=$(on "sudo docker logs early 2>&1") || stop "the log of the test container cannot be read"
  if [[ $tried == *OPEN* ]]; then wrong "Caddy 443 during the restart" OPEN
  elif (($(drops) > 0)); then say "Caddy 443 during the restart" blocked
  else wrong "Caddy 443 during the restart" "FAILED (the test container did not try)"; fi
  tests
  clean
  on "sudo docker image rm $image" > /dev/null || true
fi

((bad == 0)) || { echo "VERDICT: NOT ISOLATED OR NOT PROVEN. Stop here and show this output"; exit 1; }
if [[ $step == first ]]; then echo "STEP 1 OF 2 IS GOOD, no verdict yet: the restart is not tested. The container 'early' keeps trying Caddy until step 2"
else echo "VERDICT: isolated, every line is as it must be"; fi
