#!/usr/bin/python3
# B-52: compares who has access on Proxmox, pve and every guest with the list that host.yml renders; it only reads (ADR-014 C2)
# B-52 usage: homelab_access.py <list>; prints "<unknown|missing|unread|note> TAB <where> TAB <text>" and "done" as its last line
import json
import os
import re
import selectors
import signal
import stat
import subprocess
import sys
import time

GUEST_BYTES = 1 << 20
GUEST_SECONDS = 60
SHOWN = 20
NO_LOGIN = {f"{d}/{s}" for d in ("/bin", "/sbin", "/usr/bin", "/usr/sbin") for s in ("nologin", "false", "sync")}
ADMIN_GROUPS = {"root", "sudo", "wheel", "admin", "docker", "lxd", "incus", "incus-admin", "libvirt", "disk", "shadow"}
STOCK_SUDO = (
    "Defaults env_reset", "Defaults mail_badpass", "Defaults use_pty", "@includedir /etc/sudoers.d", "#includedir /etc/sudoers.d",
    'Defaults secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"', "root ALL=(ALL:ALL) ALL", "%sudo ALL=(ALL:ALL) ALL")

# B-52: runs on the machine itself. Every line gets a prefix here, so text in a user's own key file cannot pose as another line.
# B-52: of a password only "empty", "locked" or "set" leaves the machine
READ = r"""
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
exec 3>&1
awk -F: 'NF {print "P:" $1 ":" ($2 == "" ? "empty" : $2 == "x" ? "x" : $2 ~ /^[!*]/ ? "locked" : "set") ":" $3 ":" $4 ":" $7}' /etc/passwd || exit 1
awk -F: 'NF {print "S:" $1 ":" ($2 == "" ? "empty" : $2 ~ /^[!*]/ ? "locked" : "set")}' /etc/shadow || exit 1
awk -F: 'NF {print "G:" $1 ":" $3 ":" $4}' /etc/group || exit 1
while IFS=: read -r user _ _ _ _ home _ || [ -n "$user" ]; do
  for f in authorized_keys authorized_keys2; do
    p=$home/.ssh/$f
    [ -f "$p" ] || continue
    # B-52: read once and with a time limit, because the user can swap the file for one that blocks; what cannot be read in full is a finding
    text=$({ timeout 5 head -c 65537 "$p" || echo "B:$user:$f" >&3; printf .; } | tr '\000' '?')
    [ "${#text}" -le 65537 ] || echo "B:$user:$f"
    printf '%s\n' "${text%.}" | U=$user F=$f awk '
      NR > 500 {print "B:" ENVIRON["U"] ":" ENVIRON["F"]; exit}
      NF && $1 !~ /^#/ {print "K:" ENVIRON["U"] ":" ENVIRON["F"] ":" NR ":" ($0 ~ /(ssh|ecdsa|sk)-/ ? $0 : "other")}' || exit 1
  done
done </etc/passwd
for p in /etc/sudoers /etc/sudoers.d/*; do
  case $p in *~ | /etc/sudoers.d/*.*) continue ;; esac
  if [ -f "$p" ]; then awk '{print "R:" $0} END {print "R:"}' "$p" || exit 1; fi
done
for p in /etc/ssh/sshd_config /etc/ssh/sshd_config.d/*.conf; do
  if [ -f "$p" ]; then
    awk 'tolower($0) ~ /^[ \t"]*(authorizedkeys|trustedusercakeys|permitemptypasswords|hostbasedauthentication|match|include)/ {print "C:" $0}' "$p" || exit 1
  fi
done
if [ "${1-}" = own ]; then for p in /root/.ssh/id_*.pub; do if [ -f "$p" ]; then sed 's/^/O:/' "$p"; fi; done; fi
echo E:
"""


class Unread(Exception):
    """The text is ours, never the machine's."""


def clean(name):
    if "@" in name:  # B-52: may be an email address
        return "(hidden)"
    return re.sub(r"[^A-Za-z0-9._-]", "?", name)[:32] or "?"


def clean_pve(name):
    """B-52: a Proxmox account can be named after an email address; then only its realm is shown."""
    user, _, realm = name.rpartition("@")
    return ("(hidden)" if "@" in user else clean(user)) + "@" + "!".join(clean(p) for p in realm.split("!"))


def run(argv, seconds=GUEST_SECONDS, limit=GUEST_BYTES):
    """B-52: bounded in time and size; a guest can hold the pipe open or write without end."""
    env = {k: v for k, v in os.environ.items() if k != "HC_PING"}  # B-52: pct exec can hand its environment to the guest
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, start_new_session=True)
    out, end = b"", time.monotonic() + seconds
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(p.stdout, selectors.EVENT_READ)
            while True:
                if not sel.select(max(0, end - time.monotonic())):
                    raise Unread("no answer in time")
                chunk = os.read(p.stdout.fileno(), 65536)
                if not chunk:
                    break
                out += chunk
                if len(out) > limit:
                    raise Unread("the answer is too long")
        if p.wait(timeout=max(1, end - time.monotonic())) != 0:
            raise Unread("it is off or does not answer")
    except subprocess.TimeoutExpired:
        raise Unread("no answer in time") from None
    finally:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.stdout.close()
    return out.decode("utf-8", "replace")


def read_machine(vmid, kind):
    script = ["sh", "-c", READ, "sh"]
    if kind == "host":
        return run(script + ["own"])
    if kind == "ct":
        return run(["pct", "exec", str(vmid), "--"] + script)
    answer = json.loads(run(["qm", "guest", "exec", str(vmid), "--"] + script, limit=4 * GUEST_BYTES))
    if answer.get("exitcode") != 0 or answer.get("out-truncated"):
        raise Unread("its guest agent gives no full answer")
    return answer["out-data"]


def parse(text):
    facts = {k: [] for k in "PSGBKRCO"}
    lines = text.split("\n")  # B-52: not splitlines(), which also splits at characters a user can put in a key file
    if lines[-2:] != ["E:", ""]:
        raise Unread("the answer is not complete")
    for line in lines[:-2]:
        if line[1:2] != ":" or line[0] not in facts:
            raise Unread("the answer has an unknown line")
        facts[line[0]].append(line[2:])
    for k, n in {"P": 4, "S": 1, "G": 2, "B": 1, "K": 3}.items():
        facts[k] = [f.split(":", n) for f in facts[k]]
        if any(len(f) != n + 1 for f in facts[k]):
            raise Unread("the answer has a broken line")
    if not any(p[0] == "root" for p in facts["P"]) or not any(s[0] == "root" for s in facts["S"]):
        raise Unread("its list of accounts has no root")
    return facts


def number(text):
    return int(text) if re.fullmatch(r"[0-9]{1,10}", text) else None


def key_id(line):
    return " ".join(line.split()[:2])


def sudo_form(rule):
    return re.sub(r"\s*([=:,()!])\s*", r"\1", " ".join(rule.split()))


def sudo_rules(lines):
    rules, open_line = [], ""
    for line in lines + [""]:
        # B-52: sudo ends a comment at the line end, also after a backslash; "#includedir" and "#1000 ALL=..." are rules, not comments
        if not open_line and re.match(r"\s*#(?!include|[0-9-])", line):
            continue
        open_line += line
        if open_line.endswith("\\"):
            open_line = open_line[:-1] + " "
            continue
        rule, open_line = open_line.strip(), ""
        if rule:
            rules.append(rule)
    return rules


def check_accounts(want, facts):
    unknown, logins, shadow = [], want["logins"], {}
    for name, state in facts["S"]:
        shadow.setdefault(name, state)
    seen, can_log_in = set(), set()
    for name, state, uid, gid, shell in facts["P"]:
        shown = clean(name)
        state = shadow.get(name, "locked") if state == "x" else state
        if name in seen:
            unknown.append(f"account {shown} is in the list twice")
        seen.add(name)
        if state == "empty":
            unknown.append(f"account {shown} has an empty password")
        if number(uid) is None or number(gid) is None:
            unknown.append(f"account {shown} has no normal user ID")
        if number(uid) == 0 and name != "root":
            unknown.append(f"account {shown} is a second root (user ID 0)")
        if shell not in NO_LOGIN:
            can_log_in.add(name)
            if name not in logins:
                unknown.append(f"account {shown} can log in")
        elif state == "set" and name not in logins:
            unknown.append(f"account {shown} has a password")
    return unknown, [f"account {n} cannot log in or does not exist" for n in logins if n not in can_log_in]


def check_groups(want, facts):
    group_of = {0: "root"}  # B-52: by number too, because a second name for the same group gives the same rights
    for name, gid, _ in facts["G"]:
        if name in ADMIN_GROUPS and number(gid) is not None:
            group_of.setdefault(number(gid), name)
    members = {}
    for name, gid, users in facts["G"]:
        if name in ADMIN_GROUPS or number(gid) in group_of:
            members.setdefault(group_of.get(number(gid), name), set()).update(u for u in users.split(",") if u)
    for name, _, _, gid, _ in facts["P"]:
        if number(gid) in group_of:
            members.setdefault(group_of[number(gid)], set()).add(name)
    unknown = [f"account {clean(u)} is in the admin group {group}"
               for group in sorted(members) for u in sorted(members[group] - set(want["groups"].get(group, [])) - {"root"})]
    return unknown, [f"account {u} is not in the group {group}"
                     for group, users in want["groups"].items() for u in users if u not in members.get(group, set())]


def check_sudo(want, facts):
    stock, planned = {sudo_form(r) for r in STOCK_SUDO}, {sudo_form(r): r for r in want["sudo"]}
    live = {sudo_form(r): r for r in sudo_rules(facts["R"])}
    return ([f"a sudo rule for {clean(r.split()[0])}" for form, r in live.items() if form not in stock and form not in planned],
            [f"the sudo rule for {r.split()[0]}" for form, r in planned.items() if form not in live])


def check_ssh(facts):
    words = [re.split(r"[\s=]+", c.replace('"', "").strip(), maxsplit=1) for c in facts["C"]]
    return [f"an SSH setting that decides who gets in ({clean(w[0])})" for w in words
            if w[0].lower() != "include" or w[1:] != ["/etc/ssh/sshd_config.d/*.conf"]]


def check_keys(want, facts, labels):
    logins, own, found = want["logins"], {key_id(k) for k in facts["O"]}, {}
    unknown = [f"the key file of {clean(u)} cannot be checked in full ({clean(f)})" for u, f in facts["B"]]
    strange = {}
    for user, file, line, text in facts["K"]:
        key = key_id(text)
        found.setdefault(user, set()).add(key)
        if key in logins.get(user, []) or (user == "root" and key in own):
            continue
        if key in labels:
            unknown.append(f"account {clean(user)} has the key {labels[key]}, which does not belong there ({clean(file)}, line {clean(line)})")
        else:
            strange.setdefault((user, file), []).append(clean(line))
    # B-52: one line per file, so many keys of one user cannot push another finding out of the log
    unknown += [f"account {clean(u)} has {'an unknown SSH key' if len(n) == 1 else f'{len(n)} unknown SSH keys'} ({clean(f)}, line {', '.join(n[:5])})"
                for (u, f), n in strange.items()]
    return unknown, [f"account {user} does not have the key {labels[k]}"
                     for user, keys in logins.items() for k in keys if k not in found.get(user, set())]


def compare_machine(want, facts, labels):
    parts = [check_accounts(want, facts), check_groups(want, facts), check_sudo(want, facts), (check_ssh(facts), []), check_keys(want, facts, labels)]
    return [t for p in parts for t in p[0]], [t for p in parts for t in p[1]]


def pve_json(*args):
    return json.loads(run(["pveum", *args, "--output-format", "json"]))


def show_right(acl):
    path, _, who, role = acl
    return f"right {clean(role)} on {'/'.join(clean(p) if p else '' for p in path.split('/'))} for {clean_pve(who) if '@' in who else clean(who)}"


def compare_proxmox(want):
    unknown, missing = [], []

    def both(live, planned, text):
        unknown.extend(f"Proxmox {text(x)}" for x in sorted(live - planned))
        missing.extend(f"Proxmox {text(x)}" for x in sorted(planned - live))

    users = {u["userid"] for u in pve_json("user", "list")}
    tokens = {f"{u}!{t['tokenid']}": int(t.get("privsep", 1)) for u in sorted(users) for t in pve_json("user", "token", "list", u)}
    acls = {(a["path"], a["type"], a["ugid"], a["roleid"]) for a in pve_json("acl", "list")}
    roles = {r["roleid"]: set(filter(None, r["privs"].split(","))) for r in pve_json("role", "list") if not int(r.get("special") or 0)}
    both(users, set(want["users"]), lambda u: f"account {clean_pve(u)}")
    both(set(tokens), set(want["tokens"]), lambda t: f"token {clean_pve(t)}")
    both({g["groupid"] for g in pve_json("group", "list")}, set(), lambda g: f"group {clean(g)}")
    both(acls, {tuple(a) for a in want["acls"]}, show_right)
    both(set(roles), set(want["roles"]), lambda r: f"role {clean(r)}")
    for role in sorted(roles.keys() & want["roles"].keys()):
        both(roles[role], set(want["roles"][role]), lambda p, role=role: f"role {role}: right {clean(p)}")
    unknown += [f"Proxmox token {t} has all rights of its account" for t, privsep in want["tokens"].items() if privsep and not tokens.get(t, 1)]
    return unknown, missing


def unknown_guests(machines):
    known = {m["vmid"] for m in machines.values()}
    out = run(["pct", "list"]) + "\n" + run(["qm", "list"])
    live = {int(line.split()[0]) for line in out.split("\n") if re.match(r"\s*[0-9]+\s", line)}
    return [f"guest {i} is not in the code" for i in sorted(live - known)], []


def load(path):
    """B-52: a list that is gone, empty, broken or open to others must never read as "all fine"."""
    try:
        with open(path) as f:
            mode = os.fstat(f.fileno())
            if stat.S_IMODE(mode.st_mode) & 0o077 or mode.st_uid != os.geteuid():
                raise PermissionError
            want = json.load(f)
        proxmox, machines = want["proxmox"], want["machines"]
        good = [proxmox[k] for k in ("users", "tokens", "acls", "roles")] + ["pve" in machines, len(machines) > 1]
        for name, m in machines.items():
            good += [re.fullmatch(r"[a-z0-9-]+", name), m["kind"] in ("host", "ct", "vm"), "root" in m["logins"], any(m["logins"].values())]
            good += [isinstance(m["groups"], dict), isinstance(m["sudo"], list), m["kind"] == "host" or isinstance(m["vmid"], int)]
            good += [re.fullmatch(r"\S+ \S+ \S+", k) for keys in m["logins"].values() for k in keys]
        if not all(good):
            raise ValueError
    except Exception as e:
        raise Unread(f"the list of known access is not usable ({type(e).__name__}), run host.yml") from None
    labels = {key_id(k): k.split()[2] for m in machines.values() for keys in m["logins"].values() for k in keys}
    for m in machines.values():
        m["logins"] = {u: [key_id(k) for k in keys] for u, keys in m["logins"].items()}
    return proxmox, machines, labels


def say(kind, where, texts):
    texts = list(dict.fromkeys(texts))
    for text in texts[:SHOWN] + ([f"and {len(texts) - SHOWN} more"] if len(texts) > SHOWN else []):
        print(kind, where, text, sep="\t")


def attempt(where, check):
    """B-52: a fault in one machine's answer never stops the others; no text of the machine goes into the message."""
    try:
        unknown, missing = check()
    except Exception as e:
        say("unread", where, [f"could not read who has access: {e if isinstance(e, Unread) else type(e).__name__}"])
        return 0
    say("unknown", where, unknown)
    say("missing", where, missing)
    return 1


def main(path):
    try:
        proxmox, machines, labels = load(path)
    except Unread as e:
        say("unread", "pve", [str(e)])
    else:
        good = attempt("Proxmox", lambda: compare_proxmox(proxmox)) + attempt("Proxmox", lambda: unknown_guests(machines))
        for name, m in machines.items():
            good += attempt(name, lambda m=m: compare_machine(m, parse(read_machine(m["vmid"], m["kind"])), labels))
        say("note", "pve", [f"access (B-52): {good} of {len(machines) + 2} lists read"])
    print("done")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: homelab_access.py <list>")
    main(sys.argv[1])
