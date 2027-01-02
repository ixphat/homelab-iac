#!/usr/bin/env python3
"""B-52: tests ansible/files/homelab_access.py on made-up machines, called by scripts/test-homelab-check.sh.

  scripts/test-homelab-access.py <access list as host.yml renders it>

The machines are folders built from that list, so an untouched lab must give no finding. pct, qm and pveum are stubs that
run the real reading script on such a folder. Nothing on this computer is read: every path in the script is moved into the folder.
"""
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parent.parent / "ansible/files/homelab_access.py"
WANT = json.loads(Path(sys.argv[1]).read_text())
TEST_KEY = "ssh-ed25519 AAAAtestkey"
NODE_KEY = "ssh-rsa AAAAnodekey"
EMAIL = "someone@example.org"
STOCK = "\n".join(["# comment", "Defaults\tenv_reset", "Defaults\tmail_badpass", "Defaults\tuse_pty",
                   'Defaults\tsecure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"',
                   "root\tALL=(ALL:ALL) ALL", "%sudo\tALL=(ALL:ALL) ALL", "@includedir /etc/sudoers.d", ""])
STUB = """#!{python}
import json, os, subprocess, sys, time
tool, args, top = os.path.basename(sys.argv[0]), sys.argv[1:], "{top}"
if "HC_PING" in os.environ:
    sys.exit("secret in the environment")
if tool == "pveum":
    state = json.load(open(top + "/pveum.json"))
    name = args[0] if args[0] != "user" else " ".join(args[:3 if args[1] == "token" else 2])
    if state.get(name) is None:
        sys.exit(1)
    print(json.dumps(state[name].get(args[3], []) if name == "user token list" else state[name]))
    sys.exit()
kind = {{"pct": "ct", "qm": "vm"}}[tool]
if args == ["list"]:
    print("VMID NAME")
    [print(" " + n[3:], "x") for n in sorted(os.listdir(top)) if n.startswith(kind)]
    sys.exit()
args = args[1:] if tool == "qm" else args
root = top + "/" + kind + "-" + args[1]
fault = open(root + "/fault").read() if os.path.exists(root + "/fault") else ""
if fault == "off":
    sys.exit(255)
if fault == "hang":
    subprocess.Popen(["sleep", "8"], start_new_session=True)
    time.sleep(8)
if fault == "endless":
    while True:
        sys.stdout.write("K:root:authorized_keys:1:" + "x" * 5000 + "\\n")
if fault.startswith("say:"):
    out, rc = fault[4:], 0
else:
    path = root + "/bin:" + os.environ["PATH"]
    r = subprocess.run([a.replace("@ROOT@", root) for a in args[3:]], capture_output=True, env={{**os.environ, "PATH": path}})
    out, rc = r.stdout.decode("utf-8", "replace"), r.returncode
if tool == "pct":
    sys.stdout.buffer.write(out.encode())
    sys.exit(rc)
print(json.dumps({{"out-data": out, "exitcode": rc, "exited": 1, **({{"out-truncated": 1}} if fault == "cut" else {{}})}}))
"""


class Lab:
    """One made-up lab: a folder per machine and the answers of pveum."""

    def __init__(self, top, every=False):
        self.top, self.want = Path(top), copy.deepcopy(WANT)
        if not every:
            self.want["machines"] = {n: m for n, m in self.want["machines"].items() if n in ("pve", CT, VM, "terminal", "gatus")}
        p = self.want["proxmox"]
        tokens = {}
        for t, privsep in p["tokens"].items():
            user, _, name = t.partition("!")
            tokens.setdefault(user, []).append({"tokenid": name, "privsep": privsep, "expire": 0})
        self.pveum = {
            "user list": [{"userid": u, "enable": 1, "email": EMAIL} for u in p["users"]], "user token list": tokens, "group": [],
            "acl": [{"path": a[0], "type": a[1], "ugid": a[2], "roleid": a[3], "propagate": 1} for a in p["acls"]],
            "role": [{"roleid": r, "privs": ",".join(v), "special": 0} for r, v in p["roles"].items()] + [{"roleid": "Administrator", "privs": "X", "special": 1}]}
        for name, m in self.want["machines"].items():
            self.build(name, m)
        (self.top / "bin").mkdir()
        for tool in ("pct", "qm", "pveum"):
            stub = self.top / "bin" / tool
            stub.write_text(STUB.format(python=sys.executable, top=self.top))
            stub.chmod(0o755)

    def path(self, name, file=""):
        m = self.want["machines"][name]
        return self.top / (f"{m['kind']}-{m['vmid']}" if m["vmid"] else "pve") / file

    def build(self, name, m):
        passwd, shadow = ["root:x:0:0:root:/root:/bin/bash"], ["root:$y$SECRETHASH:1:0:99999:7:::"]
        passwd += ["sync:x:4:65534:sync:/bin:/bin/sync", "alloy:x:997:997::/var/lib/alloy:/bin/false", "_apt:x:42:65534::/nonexistent:/usr/sbin/nologin"]
        shadow += ["sync:*:1:0:99999:7:::", "alloy:!:1::::::", "_apt:!*:1::::::"]
        for i, u in enumerate(u for u in m["logins"] if u != "root"):
            passwd.append(f"{u}:x:{1000 + i}:{1000 + i}::/home/{u}:/bin/bash")
            shadow.append(f"{u}:!:1:0:99999:7:::")
        groups = ["root:x:0:", "adm:x:4:" + ",".join(m["groups"].get("sudo", [])), "sudo:x:27:" + ",".join(m["groups"].get("sudo", [])), "shadow:x:42:", "docker:x:990:"]
        self.write(name, "etc/passwd", "\n".join(passwd) + "\n")
        self.write(name, "etc/shadow", "\n".join(shadow) + "\n")
        self.write(name, "etc/group", "\n".join(groups) + "\n")
        for u, keys in m["logins"].items():
            if keys:
                self.write(name, self.keys(u), "# keys\n" + "\n".join(reversed(keys)) + "\n")
        if name == "pve":
            self.write(name, self.keys("root"), f"{NODE_KEY} root@pve\n")
            self.write(name, "root/.ssh/id_rsa.pub", f"{NODE_KEY} root@pve\n")
        if m["sudo"] or m["groups"]:
            self.write(name, "etc/sudoers", STOCK)
            self.write(name, "etc/sudoers.d/README", "# only comments\n")
            self.write(name, "etc/sudoers.d/90-x", "# User rules\n" + "\n".join(r.replace("NOPASSWD: ALL", "NOPASSWD:  ALL") for r in m["sudo"]) + "\n")
        self.write(name, "etc/ssh/sshd_config", "Include /etc/ssh/sshd_config.d/*.conf\n#AuthorizedKeysFile .ssh/authorized_keys\nUsePAM yes\n")
        self.write(name, "etc/ssh/sshd_config.d/10-hardening.conf", "PermitRootLogin no\n")

    @staticmethod
    def keys(user):
        return ("root" if user == "root" else f"home/{user}") + "/.ssh/authorized_keys"

    def write(self, name, file, text):
        p = self.path(name, file)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def add(self, name, file, text):
        p = self.path(name, file)
        self.write(name, file, (p.read_text() if p.exists() else "") + text)

    def swap(self, name, file, old, new):
        text = self.path(name, file).read_text()
        assert old in text, (name, file, old)
        self.write(name, file, text.replace(old, new))

    def tool(self, name, tool, first):
        """A guest's own tool that runs the shell line `first` before the real one."""
        self.write(name, f"bin/{tool}", f'#!/bin/sh\n{first}\nexec {shutil.which(tool)} "$@"\n')
        self.path(name, f"bin/{tool}").chmod(0o755)

    def run(self, raw_list=None, mode=0o600, no_list=False):
        spec = importlib.util.spec_from_file_location("homelab_access", SOURCE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        script = re.sub(r"(?<![\w$/.])/(etc|root)/", r"@ROOT@/\1/", mod.READ).replace('p=$home/', 'p=@ROOT@$home/')
        real_run, mod.GUEST_SECONDS = mod.run, 60

        def run(argv, seconds=None, limit=mod.GUEST_BYTES):
            if argv[0] == "sh":
                argv = [a.replace("@ROOT@", str(self.path("pve"))) for a in argv]
            else:
                argv = [f"{self.top}/bin/{argv[0]}", *argv[1:]]
            hang = any((self.path(n) / "fault").exists() and (self.path(n) / "fault").read_text() == "hang" for n in self.want["machines"])
            answer = real_run(argv, seconds=3 if hang else 60, limit=limit)
            assert "SECRETHASH" not in answer, "a password hash left the machine"
            return answer

        mod.READ, mod.run = script.replace("export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin", "export LC_ALL=C"), run
        assert "@ROOT@/etc/passwd" in script and "@ROOT@/root/.ssh" in script
        (self.top / "pveum.json").write_text(json.dumps(self.pveum))
        file = self.top / "access.json"
        if not no_list:
            file.write_text(json.dumps(self.want) if raw_list is None else raw_list)
            file.chmod(mode)
        out = io.StringIO()
        with redirect_stdout(out):
            mod.main(str(file))
        return out.getvalue()


CASES = []


def case(*want):
    """want: the finding lines; each is a regex for a whole line."""
    def add(f):
        CASES.append((f.__name__.replace("_", " "), f, want))
        return f
    return add


CT, VM = "caddy", "docker"


@case()
def a_normal_day(lab):
    assert {"pve", CT, VM, "terminal", "gatus", "authentik"} <= lab.want["machines"].keys()


@case()
def a_package_adds_a_system_account(lab):
    lab.add(CT, "etc/passwd", "newpkg:x:900:900::/var/lib/newpkg:/usr/sbin/nologin\n")
    lab.add(CT, "etc/shadow", "newpkg:!:1::::::\n")
    lab.add(CT, "etc/group", "newpkg:x:900:\n")


@case(rf"unknown\t{VM}\taccount guest1 can log in")
def a_new_user(lab):
    lab.add(VM, "etc/passwd", "guest1:x:1050:1050::/home/guest1:/bin/bash\n")
    lab.add(VM, "etc/shadow", "guest1:!:1::::::\n")


@case(rf"unknown\t{CT}\taccount toor is a second root \(user ID 0\)")
def a_second_root_without_a_shell(lab):
    lab.add(CT, "etc/passwd", "toor:x:00:100::/root2:/usr/sbin/nologin\n")


@case(rf"unknown\t{CT}\taccount root is in the list twice")
def root_twice(lab):
    lab.add(CT, "etc/passwd", "root:x:0:0:root:/root:/bin/bash\n")


@case(r"unknown\tpve\taccount alloy has an empty password")
def an_empty_password_in_shadow(lab):
    lab.swap("pve", "etc/shadow", "alloy:!:", "alloy::")


@case(rf"unknown\t{CT}\taccount root has an empty password")
def an_empty_password_in_passwd(lab):
    lab.swap(CT, "etc/passwd", "root:x:", "root::")


@case(rf"unknown\t{CT}\taccount alloy has a password")
def a_system_account_with_a_password(lab):
    lab.swap(CT, "etc/shadow", "alloy:!:", "alloy:$y$SECRETHASH:")


@case(rf"unknown\t{VM}\taccount alloy is in the admin group sudo")
def an_unknown_account_in_sudo(lab):
    lab.swap(VM, "etc/group", "sudo:x:27:phat", "sudo:x:27:phat,alloy")


@case(rf"unknown\t{VM}\taccount phat is in the admin group docker")
def a_known_account_in_docker(lab):
    lab.swap(VM, "etc/group", "docker:x:990:", "docker:x:990:phat")


@case(rf"unknown\t{CT}\taccount alloy is in the admin group disk")
def an_equal_group(lab):
    lab.add(CT, "etc/group", "disk:x:6:alloy\n")


@case(rf"unknown\t{VM}\taccount alloy is in the admin group docker")
def docker_as_the_main_group(lab):
    lab.swap(VM, "etc/passwd", "alloy:x:997:997:", "alloy:x:997:990:")


@case(rf"unknown\t{VM}\taccount alloy is in the admin group docker")
def a_second_name_for_the_docker_group(lab):
    lab.add(VM, "etc/group", "harmless:x:990:alloy\n")


@case(rf"unknown\t{CT}\taccount root has an unknown SSH key \(authorized_keys, line 5\)")
def a_new_key_for_root(lab):
    lab.add(CT, Lab.keys("root"), f"{TEST_KEY} {EMAIL}\n")


@case(rf"unknown\t{VM}\taccount phat has an unknown SSH key \(authorized_keys2, line 1\)")
def a_new_key_for_a_normal_user(lab):
    lab.add(VM, Lab.keys("phat") + "2", f'from="1.2.3.4" {TEST_KEY} x')


@case(r"unknown\tterminal\taccount claude has an unknown SSH key \(authorized_keys, line 1\)")
def a_key_for_a_user_without_keys(lab):
    lab.add("terminal", Lab.keys("claude"), f"{TEST_KEY}\n")


@case(rf"unknown\t{CT}\taccount alloy has an unknown SSH key \(authorized_keys, line 1\)")
def a_key_for_a_system_account(lab):
    lab.add(CT, "var/lib/alloy/.ssh/authorized_keys", f"{TEST_KEY}\n")


@case(r"unknown\tterminal\taccount root has the key phat@terminal, which does not belong there \(authorized_keys, line 4\)")
def a_known_key_in_the_wrong_place(lab):
    lab.add("terminal", Lab.keys("root"), next(k for k in lab.want["machines"][CT]["logins"]["root"] if k.endswith("phat@terminal")) + "\n")


@case(rf"unknown\t{CT}\taccount root has an unknown SSH key \(authorized_keys, line 5\)")
def a_known_key_only_as_text_in_a_command(lab):
    known = lab.want["machines"][CT]["logins"]["root"][0]
    lab.add(CT, Lab.keys("root"), f'command="{known} " {TEST_KEY}\n')


@case(rf"unknown\t{CT}\taccount root has an unknown SSH key \(authorized_keys, line 1\)")
def the_node_key_of_pve_on_a_guest(lab):
    lab.swap(CT, Lab.keys("root"), "# keys", f"{NODE_KEY} root@pve")


@case(rf"unknown\t{VM}\ta sudo rule for alloy")
def a_new_sudo_rule(lab):
    lab.write(VM, "etc/sudoers.d/zz", "alloy ALL=(ALL) \\\n NOPASSWD: ALL\n")


@case(rf"unknown\t{VM}\ta sudo rule for \?1050", rf"unknown\t{VM}\ta sudo rule for Defaults", rf"unknown\t{VM}\ta sudo rule for \?include")
def sudo_rules_that_look_harmless(lab):
    lab.add(VM, "etc/sudoers", "#1050 ALL=(ALL) ALL\nDefaults !authenticate\n#include /tmp/x\n# 1050 is a comment\n")


@case()
def a_file_that_sudo_skips(lab):
    lab.write(VM, "etc/sudoers.d/old.bak", "alloy ALL=(ALL) ALL\n")


@case(rf"unknown\t{CT}\tan SSH setting that decides who gets in \(AuthorizedKeysFile\)", rf"unknown\t{CT}\tan SSH setting that decides who gets in \(match\)")
def keys_read_from_another_place(lab):
    lab.write(CT, "etc/ssh/sshd_config.d/99-x.conf", " AuthorizedKeysFile /tmp/keys\nmatch user x\n")


@case(r"unknown\tProxmox\tProxmox token root@pam!new", r"unknown\tProxmox\tProxmox account \(hidden\)@pve", r"unknown\tProxmox\tProxmox group admins",
      r"unknown\tProxmox\tProxmox right Administrator on /vms/120 for admins", r"unknown\tProxmox\tProxmox role Mine", r"unknown\tProxmox\tProxmox role TofuLXC: right Sys.Modify")
def new_in_proxmox(lab):
    lab.pveum["user token list"]["root@pam"] = [{"tokenid": "new", "privsep": 0}]
    lab.pveum["user list"].append({"userid": EMAIL + "@pve", "enable": 1})
    lab.pveum["group"].append({"groupid": "admins"})
    lab.pveum["acl"].append({"path": "/vms/120", "type": "group", "ugid": "admins", "roleid": "Administrator", "propagate": 1})
    lab.pveum["role"].append({"roleid": "Mine", "privs": "VM.Audit", "special": 0})
    next(r for r in lab.pveum["role"] if r["roleid"] == "TofuLXC")["privs"] += ",Sys.Modify"


@case(r"unknown\tProxmox\tProxmox token prometheus@pve!exporter has all rights of its account")
def a_token_that_got_wider(lab):
    lab.pveum["user token list"]["prometheus@pve"][0]["privsep"] = 0


@case(r"unknown\tProxmox\tguest 999 is not in the code")
def a_guest_that_is_not_in_the_code(lab):
    (lab.top / "ct-999").mkdir()


@case(rf"missing\t{CT}\taccount root does not have the key phat@fedora", rf"missing\t{VM}\taccount phat is not in the group sudo", r"missing\tgatus\tthe sudo rule for phat",
      r"missing\tterminal\taccount claude cannot log in or does not exist", r"missing\tProxmox\tProxmox token tofu@pve!fedora", r"missing\tProxmox\tProxmox right TofuVM on /vms/123 for tofu@pve")
def missing_entries(lab):
    lab.swap(CT, Lab.keys("root"), next(k for k in lab.want["machines"][CT]["logins"]["root"] if k.endswith("phat@fedora")), "")
    lab.swap(VM, "etc/group", "sudo:x:27:phat", "sudo:x:27:")
    lab.write("gatus", "etc/sudoers.d/90-x", "")
    lab.swap("terminal", "etc/passwd", "/home/claude:/bin/bash", "/home/claude:/usr/sbin/nologin")
    lab.pveum["user token list"]["tofu@pve"] = [t for t in lab.pveum["user token list"]["tofu@pve"] if t["tokenid"] != "fedora"]
    lab.pveum["acl"] = [a for a in lab.pveum["acl"] if (a["path"], a["roleid"]) != ("/vms/123", "TofuVM")]


GONE = "could not read who has access: "


@case(rf"unread\t{CT}\t{GONE}it is off or does not answer", rf"unread\t{VM}\t{GONE}it is off or does not answer", r"unknown\tgatus\taccount root has an unknown SSH key \(authorized_keys, line 5\)")
def guests_that_are_off_do_not_hide_another(lab):
    lab.write(CT, "fault", "off")
    lab.write(VM, "fault", "off")
    lab.add("gatus", Lab.keys("root"), f"{TEST_KEY}\n")


@case(rf"unread\t{CT}\t{GONE}no answer in time", rf"unread\t{VM}\t{GONE}no answer in time")
def guests_that_hang_and_hold_the_pipe(lab):
    lab.write(CT, "fault", "hang")
    lab.write(VM, "fault", "hang")


@case(rf"unread\t{CT}\t{GONE}the answer is too long", rf"unread\t{VM}\t{GONE}its guest agent gives no full answer")
def an_endless_and_a_cut_answer(lab):
    lab.write(CT, "fault", "endless")
    lab.write(VM, "fault", "cut")


@case(rf"unread\t{CT}\t{GONE}the answer is not complete", rf"unread\t{VM}\t{GONE}the answer has an unknown line", rf"unread\tgatus\t{GONE}its list of accounts has no root")
def answers_that_make_no_sense(lab):
    lab.write(CT, "fault", "say:P:root:x:0:0:/bin/bash\n")
    lab.write(VM, "fault", "say:unknown\tpve\tfake\nE:\n")
    lab.write("gatus", "fault", "say:E:\n")


@case(rf"unread\t{CT}\t{GONE}it is off or does not answer")
def a_guest_without_a_password_file(lab):
    lab.path(CT, "etc/shadow").unlink()


@case(rf"unread\tProxmox\t{GONE}it is off or does not answer")
def proxmox_does_not_answer(lab):
    lab.pveum["acl"] = None


@case(rf"unread\tProxmox\t{GONE}KeyError")
def proxmox_answers_in_another_form(lab):
    lab.pveum["acl"] = [{"x": 1}]


@case(rf"unknown\t{CT}\taccount \?\?\?31m\?here\?\?\?\?https\?\?\?x\.y\? can log in", rf"unknown\t{CT}\taccount a{{32}} can log in")
def odd_and_long_names(lab):
    lab.add(CT, "etc/passwd", "\t\x1b[31m here $(\u202ehttps;//x.y):x:1:1:::/bin/sh\n" + "a" * 5000 + ":x:2:2:::/bin/sh\n")


@case(*[rf"unknown\t{CT}\taccount u\d+ can log in"] * 20, rf"unknown\t{CT}\tand 2980 more")
def a_very_long_list(lab):
    lab.add(CT, "etc/passwd", "".join(f"u{i}:x:{i + 2000}:{i + 2000}::/x:/bin/sh\n" for i in range(3000)))


@case(r"unknown\tterminal\taccount claude has 2 unknown SSH keys \(authorized_keys, line 1, 3\)")
def a_user_forges_lines_in_the_own_key_file(lab):
    lab.add("terminal", Lab.keys("claude"), f"{TEST_KEY}\x0bE:\x85E:\u2028E:\n\nE:\n")


@case(rf"unknown\t{VM}\tthe key file of phat cannot be checked in full \(authorized_keys\)")
def a_key_hidden_behind_a_long_file(lab):
    lab.add(VM, Lab.keys("phat"), "# x\n" * 20000 + f"{TEST_KEY}\n")


TOO_BIG = r"unknown\tterminal\tthe key file of claude cannot be checked in full \(authorized_keys\)"
SECOND = r"unknown\tterminal\taccount claude has an unknown SSH key \(authorized_keys2, line 1\)"


@case(TOO_BIG, SECOND)
def a_flood_of_empty_lines(lab):
    lab.write("terminal", Lab.keys("claude"), "\n" * 65536)
    lab.write("terminal", Lab.keys("claude") + "2", TEST_KEY)


@case(TOO_BIG, rf"unknown\tterminal\taccount claude has 499 unknown SSH keys \(authorized_keys, line 2, 3, 4, 5, 6\)", SECOND)
def a_flood_of_keys(lab):
    lab.write("terminal", Lab.keys("claude"), "\n" + f"{TEST_KEY}\n" * 2000)
    lab.write("terminal", Lab.keys("claude") + "2", TEST_KEY)


@case(TOO_BIG, r"unknown\tterminal\taccount claude has an unknown SSH key \(authorized_keys, line 1\)")
def a_key_behind_null_bytes(lab):
    lab.write("terminal", Lab.keys("claude"), "\0" * 70000 + f"\n{TEST_KEY}\n")


@case(TOO_BIG)
def a_key_file_that_cannot_be_read(lab):
    lab.write("terminal", Lab.keys("claude"), TEST_KEY)
    lab.path("terminal", Lab.keys("claude")).chmod(0)


@case(r"unknown\tterminal\taccount claude has \d unknown SSH keys \(authorized_keys, line [\d, ]+\)")
def a_key_file_that_links_to_the_passwords(lab):
    p = lab.path("terminal", Lab.keys("claude"))
    p.parent.mkdir(parents=True)
    p.symlink_to(lab.path("terminal", "etc/shadow"))


@case(rf"unknown\t{CT}\taccount \(hidden\) can log in")
def an_account_named_like_an_email_address(lab):
    lab.add(CT, "etc/passwd", f"{EMAIL}:x:1:1:::/bin/sh\n")


@case(rf"unknown\t{VM}\ta sudo rule for alloy", rf"unknown\t{VM}\ta sudo rule for sync")
def sudo_rules_behind_a_comment_with_a_backslash(lab):
    lab.write(VM, "etc/sudoers.d/a", "# note \\\nalloy ALL=(ALL) ALL\n# last \\\n")
    lab.write(VM, "etc/sudoers.d/b", "sync ALL=(ALL) ALL\n")


@case(rf"unknown\t{VM}\ta sudo rule for alloy")
def a_sudo_rule_after_a_file_that_ends_in_a_backslash(lab):
    lab.write(VM, "etc/sudoers.d/a", "Defaults mail_badpass \\\n")
    lab.write(VM, "etc/sudoers.d/b", "alloy ALL=(ALL) ALL\n")


@case(TOO_BIG)
def a_key_file_that_blocks_while_it_is_read(lab):
    lab.write("terminal", Lab.keys("claude"), TEST_KEY)
    lab.tool("terminal", "head", 'case $3 in */claude/.ssh/*) sleep 20; exit 0 ;; esac')


@case(rf"unread\tterminal\t{GONE}it is off or does not answer")
def a_guest_that_cannot_go_through_a_key_file(lab):
    lab.tool("terminal", "awk", '[ -z "$U" ] || exit 2')


@case()
def a_key_file_that_is_a_pipe(lab):
    p = lab.path("terminal", Lab.keys("claude"))
    p.parent.mkdir(parents=True)
    os.mkfifo(p)


def one(number):
    name, change, want = CASES[number]
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(t, every=number == 0)
        change(lab)
        out = lab.run()
    lines = out.split("\n")
    errors = []
    if lines[-2:] != ["done", ""] or not re.fullmatch(r"note\tpve\taccess \(B-52\): \d+ of \d+ lists read", lines[-3]):
        errors.append(f"no proper end: {lines[-3:]}")
    got = lines[:-3]
    left = list(got)
    for w in want:
        hit = next((g for g in left if re.fullmatch(w, g)), None)
        errors += [] if hit else [f"not reported: {w}"]
        if hit:
            left.remove(hit)
    errors += [f"reported too much: {g!r}" for g in left[:5]]
    if re.search(r"SECRETHASH|AAAA|example\.org|[^\x20-\x7e\t\n]", out):
        errors.append("a hash, key, email address or odd character is in the output")
    return [f"{name}: {e}" for e in errors]


def broken_lists():
    text = json.dumps(WANT)
    less = {k: v for k, v in WANT["machines"].items() if k == "pve"}
    no_keys = copy.deepcopy(WANT)
    no_keys["machines"]["caddy"]["logins"] = {"root": []}
    trials = {"missing": {"no_list": True}, "empty": {"raw_list": ""}, "cut": {"raw_list": text[:500]}, "empty object": {"raw_list": "{}"}, "wrong type": {"raw_list": "[1]"},
              "no guests": {"raw_list": json.dumps({**WANT, "machines": less})}, "no keys": {"raw_list": json.dumps(no_keys)},
              "no accounts": {"raw_list": json.dumps({**WANT, "proxmox": {**WANT["proxmox"], "users": []}})}, "open to others": {"mode": 0o644}}
    errors = []
    for name, how in trials.items():
        with tempfile.TemporaryDirectory() as t:
            out = Lab(t).run(**how)
        if not re.fullmatch(r"unread\tpve\tthe list of known access is not usable \(\w+\), run host\.yml\ndone\n", out):
            errors.append(f"list {name}: {out[:200]!r}")
    return errors


os.environ["HC_PING"] = "secret"
if not shutil.which("sh"):
    sys.exit("no sh")
# B-52: processes, not threads: run() swaps stdout, and that is per process; fork, because Python 3.14 would load this file again in each one
with ProcessPoolExecutor(min(4, os.cpu_count() or 1), get_context("fork")) as pool:
    problems = [e for errors in pool.map(one, range(len(CASES))) for e in errors] + broken_lists()
print("\n".join(problems) or f"access comparison: {len(CASES)} cases and 9 broken lists as expected")
sys.exit(1 if problems else 0)
