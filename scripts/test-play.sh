#!/usr/bin/env bash
# ADR-027 A10: scripts/play refuses before rbw is unlocked, always locks rbw again, and no secret reaches a saved log.
# ADR-027 A10, offline fixture: rbw, ssh-agent, ansible-playbook, uname and the clock are stubs; ansible-inventory is real, one call per limit.
# shellcheck disable=SC2016
set -uo pipefail
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR "${!ANSIBLE_@}"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
repo=$(cd "$(dirname "$0")/.." && pwd)
real=$(command -v ansible-playbook)
INVENTORY=$(command -v ansible-inventory); export INVENTORY
py=$(sed -n '1s/^#! *//p' "$real")
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
fail=0
bad() { echo "::error::play: $*"; fail=1; }

shellcheck "$repo/scripts/play" || fail=1

mkdir -p "$t/bin" "$t/home" "$t/origin/scripts" "$t/origin/ansible/group_vars/all"
stub() { printf '#!/usr/bin/env bash\n%s\n' "$2" > "$t/bin/$1"; chmod +x "$t/bin/$1"; }
stub rbw 'echo "rbw $1" >> "$T/calls"; [ "$1" != "${RBW_FAIL-}" ]'
stub ssh-agent 'exec "$@"'
stub uname 'echo "$NODE"'
stub date 'case $* in +%H%M) echo "$CLOCK" ;; +%Y%m%dT%H%M%S) exec /usr/bin/date "$1%N" ;; *) exec /usr/bin/date "$@" ;; esac'
stub ansible-inventory 'touch "$T/clone-code-ran"; [ -z "${LATE-}" ] || touch "$T/clone/late"; f=$T/inv-$(cksum <<<"$*" | tr " " -); [ -e "$f" ] || "$INVENTORY" "$@" > "$f"; cat "$f"'
stub ansible-playbook 'echo "playbook $*" >> "$T/calls"; [ -z "${ANSIBLE_LOG_PATH-}" ] || echo "text" >> "$ANSIBLE_LOG_PATH"
[ -z "${HANG-}" ] || { touch "$T/started"; sleep 30; }
exit "${RC:-0}"'
ln -s "$repo/scripts/host-run-check.sh" "$t/bin/host-run-check"
printf '#!/bin/sh\necho key >> "$T/calls"; exit "${KEY_RC:-0}"\n' > "$t/origin/scripts/rbw-ssh-add"; chmod +x "$t/origin/scripts/rbw-ssh-add"
cp "$repo/ansible/inventory.yml" "$repo/ansible/ansible.cfg" "$t/origin/ansible/"
echo '$ANSIBLE_VAULT;1.1;AES256' > "$t/origin/ansible/group_vars/all/vault.yml" # ADR-027 A10: unreadable, because no refusal may need the vault
git init -q -b main "$t/origin"
git -C "$t/origin" add .
commit() { git -C "$1" -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m "$2"; }
commit "$t/origin" one
first=$(git -C "$t/origin" rev-parse HEAD)
git clone -q "$t/origin" "$t/clone"; cd "$t/clone" || exit 1
git config "url.$t/origin.insteadOf" https://github.com/ixphat/homelab-iac.git
export T=$t HOME=$t/home PATH="$t/bin:$PATH" NODE=pc CLOCK=1200
state=$HOME/.local/state/homelab-runs
# ADR-027 A10: phat owns the real log folder on CT 121, and no test may write or prune there
sed "s#/var/log/homelab-runs#$t/none#g" "$repo/scripts/play" > "$t/play"; chmod +x "$t/play"

run() { : > "$t/calls"; out=$(printf '%b' "$answers" | "$t/play" "$@" 2>&1); rc=$?; }
refuse() {
  local text=$1 name=$2; shift 2
  run "$@"
  if [ "$rc" = 0 ] || ! grep -q -- "$text" <<<"$out"; then bad "$name: not refused with '$text' (exit $rc): $out"; fi
  if grep -q 'rbw unlock' "$t/calls"; then bad "$name: rbw was unlocked"; fi
}

answers="$first\nn\n"
refuse 'not accepted' "answer n on the first run" services gatus
[ ! -e "$state/accepted-sha" ] || bad "a refused commit was stored as accepted"
answers="$first\ny\n"
run services gatus --tags alloy -e a=b
[ "$rc" = 0 ] || bad "first good run: exit $rc: $out"
grep -q "NOTE, play .* differs from the clone's" <<<"$out" || bad "no note that the copy differs from the clone's"
[ "$(cat "$t/calls")" = "rbw unlock
key
playbook services.yml --limit=gatus --vault-password-file ../scripts/rbw-vault-pass --diff --tags=alloy -e a=b --check
rbw lock" ] || bad "good run, wrong calls: $(cat "$t/calls")"
log=$(ls "$state"/*.log)
[ "$(stat -c %a "$log") $(stat -c %a "$state")" = '600 700' ] || bad "log or folder mode on a PC"
has() { grep -q -- "$1" "$2" || bad "$3: no '$1' in: $(cat "$2")"; }
has "limit=gatus mode=check sha=$first" "$log" "log header"
has 'exit=0' "$log" "log end line"

answers='y\n'
RC=4 run host pve --apply
[ "$rc" = 4 ] || bad "Ansible's exit code 4 came back as $rc"
[ "$(tail -1 "$t/calls")" = 'rbw lock' ] || bad "rbw not locked after a failed run"
has 'playbook host.yml .*--become-password-file' "$t/calls" "host --apply"
if grep -q -- '--check' "$t/calls"; then bad "--apply still ran with --check"; fi
run services gatus
if grep -q become "$t/calls"; then bad "services got the become file"; fi

RBW_FAIL=unlock run services gatus
if [ "$rc" = 0 ] || [ "$(cat "$t/calls")" != $'rbw unlock\nrbw lock' ]; then bad "failed unlock: exit $rc, calls: $(cat "$t/calls")"; fi
KEY_RC=1 run services gatus
if [ "$rc" = 0 ] || [ "$(cat "$t/calls")" != $'rbw unlock\nkey\nrbw lock' ]; then bad "failed key load: exit $rc, calls: $(cat "$t/calls")"; fi

n=$(find "$state" -name '*.log' | wc -l)
for a in -v -vvv --verbose; do run services gatus "$a"; [ "$rc" = 0 ] || bad "$a: exit $rc"; done
run services gatus -e x_no_log=1
[ "$(find "$state" -name '*.log' | wc -l)" = "$n" ] || bad "a verbose or no_log run was saved"
for i in {1000..1509}; do echo old > "$state/20200101T00$i-services-check.log"; done
before=$(printf '%s\n' "$state"/*.log)
run services gatus
after=$(printf '%s\n' "$state"/*.log)
[ "$(wc -l <<<"$after")" = 500 ] || bad "not 500 logs kept"
[ "$(head -n -1 <<<"$after")" = "$(tail -n 499 <<<"$before")" ] || bad "not exactly the oldest logs removed"

rm "$t/bin/host-run-check"
PATH="$t/bin:/usr/bin:/bin" refuse 'host-run-check is not installed' "no host-run-check on the PATH" services gatus
ln -s "$repo/scripts/host-run-check.sh" "$t/bin/host-run-check"
refuse 'limit is missing' "no limit" services
refuse 'limit is missing' "flag as limit" services --apply
refuse 'limit is missing' "limit from a file" services @hosts
refuse 'first give the playbook' "unknown playbook" site gatus
refuse 'not allowed' "second limit" services gatus --limit=all
refuse 'not allowed' "other inventory" services gatus -i x
refuse 'no override' "CM-01 override" services gatus -e cm01_override=x
refuse 'one name=value' "vars file" services gatus -e @f
refuse 'one name=value' "JSON" services gatus -e '{"a":false}'
refuse 'command line' "secret as extra var" services gatus -e vault_x=1
refuse 'no host matches' "unknown host" services nosuch
for c in 0145 0200 0329 0415 0449 0600 0659; do CLOCK=$c refuse 'at this hour' "clock $c" services gatus; done
for c in 0008 0144 0330 0414 0450 0559 0700; do CLOCK=$c run services gatus; [ "$rc" = 0 ] || bad "clock $c refused: $out"; done
for l in terminal all containers '~term.*' 'gatus,terminal' 'all:!gatus' '*'; do NODE=terminal refuse 'includes CT 121' "on CT 121, limit $l" services "$l"; done
NODE=terminal run services 'containers:!terminal'; [ "$rc" = 0 ] || bad "limit without CT 121 refused there: $out"
run services terminal; [ "$rc" = 0 ] || bad "limit terminal refused on a PC: $out"
touch new; refuse 'not clean' "dirty tree" services gatus; rm new
commit . local; refuse "not GitHub's main" "unpushed commit" services gatus; git reset -q --hard origin/main
commit "$t/origin" two; refuse "not GitHub's main" "clone behind" services gatus
git pull -q --ff-only; answers='n\n'; rm -f "$t/clone-code-ran"
refuse ' two$' "new commit, not accepted" services gatus
[ ! -e "$t/clone-code-ran" ] || bad "the clone's inventory ran before the commits were accepted"
[ "$(cat "$state/accepted-sha")" = "$first" ] || bad "a commit that was not accepted was stored"

# ADR-027 A10: the clone changes while play waits for the yes, or while the limit is resolved
moved() {
  : > "$t/calls"; : > "$t/out"
  # shellcheck disable=SC2094
  { for _ in $(seq 100); do grep -q '^Run:' "$t/out" && break; sleep 0.1; done
    if [ "$2" = head ]; then commit "$t/origin" three; git pull -q --ff-only; else touch new; fi
    echo y; } | "$t/play" services gatus > "$t/out" 2>&1
  rc=$?
  if [ "$rc" = 0 ] || ! grep -q 'changed after the check' "$t/out"; then bad "$1: not refused (exit $rc): $(cat "$t/out")"; fi
  if grep -q 'rbw unlock' "$t/calls"; then bad "$1: rbw was unlocked"; fi
}
moved "HEAD moved after the question" head
[ "$(git log -1 --format=%s)" = three ] || bad "the test did not move HEAD"
moved "file added after the question" file; rm new
[ ! -e "$t/clone-code-ran" ] || bad "the clone's inventory ran after the clone had changed"
[ "$(cat "$state/accepted-sha")" = "$first" ] || bad "a commit was stored after the clone had changed"
answers='y\n'; LATE=1 refuse 'changed after the check' "file added while the limit is resolved" services gatus; rm late

cp "$t/play" "$t/origin/scripts/play"; cp "$repo/scripts/host-run-check.sh" "$t/origin/scripts/"
git -C "$t/origin" add .; commit "$t/origin" four; git pull -q --ff-only
run services gatus
if [ "$rc" != 0 ] || grep -q 'NOTE, play' <<<"$out"; then bad "same copies: exit $rc or a note: $out"; fi

# ADR-027 A10: signals go to the whole foreground group, as from a terminal; Python sends them, a background job of bash ignores INT
for s in INT:130 TERM:143 HUP:129; do
  : > "$t/calls"; rm -f "$t/started"
  HANG=1 python3 -I - "$t/play" "${s%:*}" "$t/started" <<'EOF'
import os, signal, subprocess, sys, time
signal.signal(signal.SIGINT, signal.SIG_DFL)
p = subprocess.Popen([sys.argv[1], "services", "gatus"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
p.stdin.write(b"y\n"); p.stdin.close()
for _ in range(200):
    if os.path.exists(sys.argv[3]): break
    time.sleep(0.1)
os.killpg(p.pid, signal.SIGTSTP)
time.sleep(0.3)
if os.waitpid(p.pid, os.WNOHANG | os.WUNTRACED)[0]: sys.exit("play was suspended")
os.killpg(p.pid, getattr(signal, "SIG" + sys.argv[2]))
sys.exit(p.wait(20))
EOF
  rc=$?
  [ "$rc" = "${s#*:}" ] || bad "SIG${s%:*}: exit $rc"
  [ "$(tail -1 "$t/calls")" = 'rbw lock' ] || bad "rbw not locked after SIG${s%:*}: $(cat "$t/calls")"
done

# ADR-027 A10: CT 121's logs, never readable by others; no setgid here, its sandbox refuses that (tests/render.yml checks 2750)
mkdir -m 750 "$t/shared"
sed "s#/var/log/homelab-runs#$t/shared#g" "$repo/scripts/play" > "$t/play121"; chmod +x "$t/play121"
printf 'y\n' | (umask 000; exec "$t/play121" services gatus) > /dev/null 2>&1
[ "$(stat -c %a "$t"/shared/*.log)" = 640 ] || bad "CT 121 log mode: $(ls -l "$t/shared")"

# ADR-027 A10, with the real Ansible: its log keeps the whole diff and the recap, and no value of a protected task, also when it fails
cat > "$t/secret.yml" <<EOF
- hosts: localhost
  gather_facts: false
  vars: { fake: FAKE-SECRET-4711 }
  tasks:
    - ansible.builtin.copy: { content: "plain-line-1\nplain-line-2\n", dest: "$t/plain", mode: "0600" }
    - ansible.builtin.copy: { content: "{{ fake }}\n", dest: "$t/s1", mode: "0600" }
      diff: false
    - ansible.builtin.copy: { content: "{{ fake }}\n", dest: "$t/s2", mode: "0600" }
      no_log: true
    - ansible.builtin.copy: { content: "{{ fake }}\n", dest: "$t/none/s3", mode: "0600" }
      diff: false
      ignore_errors: true
    - ansible.builtin.template: { src: "$t/s.j2", dest: "$t/s4", mode: "0600", validate: "/bin/false %s" }
      diff: false
      ignore_errors: true
    - ansible.builtin.lineinfile: { path: "$t/none/s5", line: "{{ fake }}" }
      diff: false
      ignore_errors: true
    - ansible.builtin.command: "sh -c 'echo {{ fake }}; exit 3'"
      no_log: true
      ignore_errors: true
    - ansible.builtin.assert: { that: "fake == 'x'" }
      no_log: true
EOF
echo '{{ fake }}' > "$t/s.j2"
(cd "$t" && umask 077 && ANSIBLE_LOG_PATH=$t/real.log ANSIBLE_NOCOLOR=1 "$real" -i localhost, -c local --diff secret.yml > "$t/screen" 2>/dev/null)
if grep -q 'FAKE-SECRET' "$t/real.log" "$t/screen"; then bad "a protected value reached the log or the screen"; fi
[ "$(grep -c 'FAILED!' "$t/real.log")" = 5 ] || bad "expected 5 failing tasks in the log: $(grep 'FAILED!' "$t/real.log")"
missing=$(sed -E 's/^[0-9-]+ [0-9:,]+ p=[0-9]+ u=\S+ n=ansible [A-Z]+\| ?//; s/[[:space:]]+$//' "$t/real.log" | sort -u > "$t/a"
  sed -E 's/[[:space:]]+$//' "$t/screen" | grep . | sort -u | comm -23 - "$t/a")
[ -z "$missing" ] || bad "on the screen but not in the log: $missing"
has '^+plain-line-2' "$t/real.log" "diff in the log"
has 'failed=1' "$t/real.log" "recap in the log"
[ "$(stat -c %a "$t/real.log")" = 600 ] || bad "Ansible's own log file mode"

# shellcheck disable=SC2086
$py "$repo/scripts/secret-output-check.py" "$repo" || fail=1
mkdir -p "$t/fx/ansible/group_vars/all" "$t/fx/ansible/roles/r/"{tasks,templates,defaults}
echo 'a: 1' > "$t/fx/ansible/group_vars/all/main.yml"
echo 'r_key: "{{ vault_k }}"' > "$t/fx/ansible/roles/r/defaults/main.yml"
echo 'k={{ r_key }}' > "$t/fx/ansible/roles/r/templates/e.j2"
cat > "$t/fx/ansible/roles/r/tasks/main.yml" <<'EOF'
- { name: bad direct, ansible.builtin.copy: { content: "{{ vault_k }}", dest: /x } }
- { name: bad template, ansible.builtin.template: { src: e.j2, dest: /x } }
- { name: bad loop, ansible.builtin.copy: { content: "{{ item }}", dest: /x }, loop: ["{{ r_key }}"], diff: false }
- { name: bad debug, ansible.builtin.debug: { var: r_key }, diff: false }
- { name: bad blockvar, vars: { inner_key: "{{ r_key }}" }, block: [{ name: bad inherited, ansible.builtin.debug: { var: inner_key } }] }
- { name: bad with, ansible.builtin.copy: { content: "{{ item }}", dest: /x }, with_items: ["{{ r_key }}"], diff: false }
- { name: bad lookup, ansible.builtin.copy: { content: '{{ lookup("template", "e.j2") }}', dest: /x } }
- { name: good fact, ansible.builtin.set_fact: { fact_key: "{{ r_key }}" }, no_log: true }
- { name: bad fact, ansible.builtin.debug: { var: fact_key } }
- { name: inc, ansible.builtin.include_tasks: x.yml, vars: { inc_key: "{{ r_key }}" } }
- { name: bad include, ansible.builtin.debug: { var: inc_key } }
- { name: Authelia config, ansible.builtin.debug: { var: r_key } }
- { name: hidden, no_log: true, block: [{ name: bad unhidden, no_log: false, ansible.builtin.debug: { var: r_key } }] }
- { name: good copy,ansible.builtin.copy: { content: "{{ r_key }}", dest: /x }, diff: false }
- { name: good block, no_log: true, block: [{ name: inner, ansible.builtin.debug: { var: vault_k } }] }
EOF
echo '[{ hosts: x, vars: { play_key: "{{ vault_k }}" }, tasks: [{ name: bad playvar, ansible.builtin.debug: { var: play_key } }] }]' > "$t/fx/ansible/site.yml"
# shellcheck disable=SC2086
got=$($py "$repo/scripts/secret-output-check.py" "$t/fx" | grep -o 'bad [a-z]*\|good [a-z]*\|inner\|Authelia config' | tr '\n' ' ')
[ "$got" = 'bad playvar bad direct bad template bad loop bad debug bad inherited bad with bad lookup bad fact bad include Authelia config bad unhidden ' ] || bad "secret-output-check fixture: $got"

echo "play test: fail=$fail"
exit "$fail"
