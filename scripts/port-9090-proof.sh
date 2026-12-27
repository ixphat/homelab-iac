#!/usr/bin/env bash
# ADR-015: proves that Prometheus on CT 116 answers only n8n (R-079); changes nothing, except that c restarts CT 116
# ADR-015 usage, in the clone: scripts/port-9090-proof.sh <a|b|c>; a: closed for VM 120, b: open for n8n, c: closed for VM 120 during a restart
set -euo pipefail
say() { echo "port 9090, proof $step: $*"; }
wrong() { say "$*"; exit 1; }
unclear() { say "NOT CLEAR, nothing is proven: $*" >&2; exit 3; }
step=${1-}
[[ $step =~ ^[abc]$ ]] || { echo "usage: scripts/port-9090-proof.sh <a|b|c>" >&2; exit 2; }
cd "$(dirname "$0")/.."

if [[ -z ${PROOF_OUTER_AGENT-} ]]; then
  now=$((10#$(TZ=Asia/Bangkok date +%H%M)))
  if ((now >= 145 && now < 450 || now >= 600 && now < 700)); then
    unclear "not at this hour (01:45-04:50, 06:00-07:00 Bangkok)"
  fi
  trap 'rbw lock || echo "port-9090-proof: RBW MAY STILL BE UNLOCKED, run: rbw lock" >&2' EXIT
  rbw unlock
  PROOF_OUTER_AGENT=${SSH_AUTH_SOCK:-none} ssh-agent scripts/port-9090-proof.sh "$step"
  exit
fi

# R-079: the key goes only into the temporary agent, never into the one of the login session
[[ -n ${SSH_AUTH_SOCK-} && $SSH_AUTH_SOCK != "$PROOF_OUTER_AGENT" ]] || unclear "this is not a temporary SSH agent"
scripts/rbw-ssh-add > /dev/null 2>&1 || unclear "the SSH key did not load (docs/runbooks/rbw.md)"
[[ $step == c ]] || rbw lock

on() { ssh -n -o BatchMode=yes -o ConnectTimeout=5 "$@"; }
# R-079: only the connection counts; a slow answer would look closed to curl
connect() { echo "timeout $1 bash -c '</dev/tcp/192.168.1.16/$2' 2> /dev/null"; }
# R-079: VM 120 may reach 3100 (logs), so a closed 9090 is the firewall and not a broken path
control() { on phat@192.168.1.20 "$(connect 5 3100)" || unclear "VM 120 does not answer, or it cannot reach CT 116 at all"; }

case $step in
  a)
    rc=0; on phat@192.168.1.20 "$(connect 5 9090)" || rc=$?
    ((rc != 0)) || wrong "OPEN for VM 120. That is wrong: stop Prometheus on CT 116 first"
    control
    ((rc == 124)) || unclear "the firewall of CT 116 did not drop the question (exit $rc)"
    say "closed for VM 120, as it must be" ;;
  b)
    on phat@192.168.1.25 "sudo docker exec n8n true" > /dev/null 2>&1 || unclear "VM 125 does not answer, or n8n does not run"
    answer=$(on phat@192.168.1.25 "sudo docker exec n8n wget -qO- -T 5 http://192.168.1.16:9090/-/ready" 2> /dev/null) || true
    [[ $answer == "Prometheus Server is Ready."* ]] || wrong "closed for n8n, or Prometheus is not ready. The report would say no data"
    say "open for n8n, as it must be" ;;
  c)
    control
    exec 3< <(on phat@192.168.1.20 "end=\$((SECONDS + 150)); n=0; open=0; up=0; while ((SECONDS < end)); do
      $(connect 0.3 9090) && open=\$((open + 1)); last=0; $(connect 0.3 3100) && last=1
      up=\$((up + last)); n=\$((n + 1)); sleep 0.1; done; echo \$n \$open \$up \$last")
    sleep 5
    reboot=0; scripts/rbw-pve-sudo "pct reboot 116" > /dev/null || reboot=$?
    rbw lock
    # R-079: an open port is said first, whatever else went wrong
    read -r asked open up last <&3 || unclear "no answer from VM 120"
    ((open == 0)) || wrong "OPEN for VM 120, $open of $asked times. That is wrong: stop Prometheus on CT 116 first"
    ((reboot == 0)) || unclear "CT 116 did not restart"
    ((up > 0 && up < asked && last == 1)) || unclear "VM 120 did not see CT 116 go away and come back (seen $up of $asked times)"
    started=$(on root@192.168.1.16 "systemctl show -p ActiveEnterTimestampMonotonic --value nftables prometheus" | tr -s '\n' ' ') \
      || unclear "CT 116 did not say when its services started"
    read -r firewall prometheus <<< "$started"
    ((firewall > 0 && prometheus > firewall)) || wrong "closed all $asked times, but the firewall did not start before Prometheus"
    say "closed all $asked times during the restart, and the firewall started first" ;;
esac
