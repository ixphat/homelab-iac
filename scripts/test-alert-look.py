#!/usr/bin/env python3
"""B-134: every Discord sender gives the same look, the right channel, and "is back" only after a real problem.

Usage: scripts/test-alert-look.py [path to alertmanager 0.28.1]
Without the path the Alertmanager part is skipped (pre-push gate); CI always gives it.
"""
import http.server
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import types
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ANSIBLE = REPO / "ansible"
EVIL = "x](https://evil.example) [click](https://evil.example) **a** `b` https://evil.example"
LINK = re.compile(r"(?<!\\)\[([A-Za-z][\w' ?-]*)\]\((https://[^\s()]+)\)")
COLORS = {"🔴": 0xE74C3C, "🟡": 0xF1C40F, "🔵": 0x3498DB, "✅": 0x2ECC71, "🧪": 0x95A5A6}
ICONS = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/"
# B-134: each one answered 200 on 2026-12-25; a wrong name is only a missing logo, so CI does not download them
KNOWN_ICONS = ("adguard-home authelia authentik backblaze caddy debian-linux discord docker ezbookkeeping gatus github-light grafana hermes homepage immich "
               "lets-encrypt linux loki n8n prometheus proxmox seafile syncthing tailscale terminal vaultwarden").split()
fail = 0


def check(ok, text):
    global fail
    if not ok:
        fail = 1
        print(f"::error::alert look: {text}")


def anchors(path):
    """GitHub's heading anchors."""
    heads = re.findall(r"^#+ (.+)$", path.read_text(), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in heads}


def link_ok(url, who):
    page = re.match(r"https://github\.com/ixphat/homelab-iac/blob/main/([^#]+)#?(.*)", url)
    if page:
        path = REPO / page[1]
        check(path.is_file() and (not page[2] or page[2] in anchors(path)), f"{who}: no such page or heading: {url}")
    if "/explore?" in url:
        panes = json.loads(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["panes"][0])
        check(re.match(r'\{\w+=', panes["a"]["queries"][0]["expr"]), f"{who}: log link without a query: {panes}")


def look(embed, who):
    """The one look: emoji and sentence, side colour, logo, one quoted line with the link inside the words."""
    if "text" in embed:  # B-134: Alertmanager's Slack format
        check(not (embed["fallback"] or embed["footer"] or embed["callback_id"]), f"{who}: extra text {embed}")
        embed = {"title": embed["title"], "description": embed["text"], "color": int(embed["color"][1:], 16), "thumbnail": {"url": embed["thumb_url"]}}
    check(set(embed) == {"title", "description", "color", "thumbnail"}, f"{who}: other parts: {sorted(embed)}")
    title, text = embed["title"], embed["description"]
    check(re.match(r"(🔴|🟡|🔵|🧪|✅) \S", title) and len(title) <= 62, f"{who}: title {title!r}")
    check(embed["color"] == COLORS.get(title[0]), f"{who}: colour {embed['color']:x} for {title!r}")
    icon = embed["thumbnail"]["url"]
    check(icon.startswith(ICONS) and icon.removeprefix(ICONS).removesuffix(".png") in KNOWN_ICONS, f"{who}: logo {icon}")
    visible = LINK.sub(r"\1", text)
    check(re.fullmatch(r"> \S.*[.?\w]", visible) and "  " not in visible, f"{who}: text {text!r}")
    check("evil" in text or len(visible) <= 100, f"{who}: {len(visible)} characters are more than two lines: {visible!r}")
    check(not re.search(r"·|\*\*|{{|<|(?<!\\)\[|\bx\b", title + visible) or "evil" in text, f"{who}: label, dot or leftover: {title!r} {visible!r}")
    links = LINK.findall(text)
    check(bool(links) != title.startswith(("✅", "🧪")), f"{who}: a link is missing or too much: {text!r}")
    for _, url in links:
        link_ok(url, who)


def no_link(text, who):
    check("evil" in text, f"{who}: the name is gone: {text}")
    rest = LINK.sub("", text)
    check("://" not in rest and not re.search(r"(?<!\\)[\[\]*`]", rest), f"{who}: name not escaped: {text}")


def load_sender(tmp):
    spec = importlib.util.spec_from_file_location("homelab_discord", ANSIBLE / "files/homelab_discord.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["homelab_discord"] = m
    sys.dont_write_bytecode = True
    spec.loader.exec_module(m)
    m.URGENT, m.LATER, m.STATE = str(tmp / "urgent"), str(tmp / "later"), str(tmp / "state")
    m.waits = []
    m.time = types.SimpleNamespace(sleep=m.waits.append)
    return m


class Discord:
    """Fake urlopen: answers[path] is a list of HTTP codes to give before accepting."""

    def __init__(self):
        self.sent, self.answers = [], {}

    def __call__(self, req, timeout=None):
        path = req.full_url.rsplit("/", 1)[1]
        codes = self.answers.get(path, [])
        code = codes[0] if codes else 204
        if len(codes) > 1 or code == 429:
            codes.pop(0)
        if code != 204:
            raise urllib.error.HTTPError(req.full_url, code, "no", {"Retry-After": "3"}, None)
        body = json.loads(req.data)
        check(list(body) == ["embeds"], f"only the webhook gives name and picture: {list(body)}")
        self.sent.append((path, body["embeds"][0]))

    def take(self, who):
        out, sent, self.sent = [(c, e["title"]) for c, e in self.sent], self.sent, []
        for _, e in sent:
            look(e, who)
        return out


def test_sender(m, tmp):
    d = Discord()
    m.urllib.request.urlopen = d
    (tmp / "urgent").write_text("https://discord.invalid/urgent\n")
    (tmp / "later").write_text("https://discord.invalid/later\n")

    def problem(name, urgent=True):
        return {"title": f"{name} is down", "urgent": urgent, "text": f"It broke. [See why]({m.logs('{host=`docker`}')})", "fixed": f"{name} is back", "icon": "docker"}

    def send(problems, fixed=lambda k: True):
        try:
            m.send("t", problems, fixed)
        except SystemExit as e:
            return str(e)

    take = lambda: d.take("sender")
    no_link(m.safe(EVIL), "sender")
    send({})
    check(take() == [], "a good first run sent something")
    send({"a": problem("A"), "b": problem("B", urgent=False)})
    check(take() == [("urgent", "🔴 A is down"), ("later", "🟡 B is down")], "wrong channel or order")
    b = {"b": problem("B", urgent=False)}
    send(b, lambda k: False)
    check(take() == [("later", "🟡 B is down")], "an open problem must repeat, a check that did not run is not fixed")
    send({})
    check(take() == [("urgent", "✅ A is back"), ("later", "✅ B is back")], "is back: missing or in the wrong channel")
    send({})
    check(take() == [], "is back came twice")

    (tmp / "later").unlink()
    send(b)
    check(take() == [("urgent", "🟡 B is down")], "no second webhook: must go to Urgent")
    (tmp / "later").write_text("no address")
    send(b)
    check(take() == [("urgent", "🟡 B is down")], "broken second webhook: must go to Urgent")
    (tmp / "later").write_text("https://discord.invalid/later")
    d.answers = {"later": [404]}
    check(send(b) is None and take() == [("urgent", "🟡 B is down")], "deleted second webhook: must go to Urgent")
    d.answers = {"later": [429, 429]}
    m.waits.clear()
    send(b)
    check(take() == [("later", "🟡 B is down")] and m.waits[:2] == [4, 4], "too many messages: must wait as told, then send")
    d.answers = {"urgent": [503, 204]}
    send({"a": problem("A")}, lambda k: k == "a")
    check(take() == [("urgent", "🔴 A is down")], "Discord broken for a moment: must try again")
    d.answers = {}
    send({}, lambda k: k == "a")
    take()
    d.answers = {"urgent": [500], "later": [404]}
    out = send({"c": problem("C")})
    check(out and "c: HTTP 500" in out and "discord.invalid" not in out, f"a lost message must fail the job without the address: {out}")
    d.answers = {}
    send({}, lambda k: k == "c")
    check(take() == [], "is back for a problem that was never told")
    d.answers = {"later": [404], "urgent": [404]}
    send({})
    d.answers = {}
    send({})
    check(take() == [("later", "✅ B is back")], "an is back that failed must be tried again")
    m.send_test("pve")
    check([c for c, _ in take()] == ["urgent", "later"], "the test must reach both channels")
    return d


def test_syncthing(m, d, tmp):
    src = (tmp / "syncthing-check.py").read_text()
    config = tmp / "config.xml"
    config.write_text("<c><gui><apikey>k</apikey></gui></c>")
    src = re.sub(r'ET\.parse\("[^"]+"\)', f"ET.parse({str(config)!r})", src)
    now = datetime.now(timezone.utc)
    world = {}

    def api(req, timeout=None):
        if "127.0.0.1:8384" not in req.full_url:
            return d(req, timeout)
        if world.get("api_down"):
            raise OSError("down")
        path = req.full_url.split("8384")[1]
        seen = (now - timedelta(days=world.get("unseen", 0))).isoformat()
        if path.startswith("/rest/db/completion"):
            out = {"completion": world.get("done", 100), "needItems": 3, "remoteState": "valid"}
        elif path.startswith("/rest/db/status"):
            out = {"state": "idle"}
        elif path.startswith("/rest/folder/errors"):
            out = {"errors": ["x"] if world.get("errors") else None}
        else:
            devices = [{"deviceID": "me", "name": "docker"}] + ([] if world.get("removed") else [{"deviceID": "pc", "name": "laptop"}])
            out = {"/rest/system/status": {"myID": "me"}, "/rest/system/connections": {"connections": {"pc": {"connected": not world.get("unseen")}}},
                   "/rest/stats/device": {"pc": {"lastSeen": seen}}, "/rest/config/folders": [{"id": "backups", "devices": [{"deviceID": "pc"}]}],
                   "/rest/config/devices": devices}[path]
        return io.BytesIO(json.dumps(out).encode())

    def run(**state):
        world.clear()
        world.update(state)
        fakes = {"shutil": types.SimpleNamespace(disk_usage=lambda p: types.SimpleNamespace(used=world.get("disk", 40), free=100 - world.get("disk", 40))),
                 "subprocess": types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(
                     returncode=world.get("systemctl", 0), stdout="".join(f"{u} loaded failed\n" for u in world.get("units", []))))}
        real, old = {k: sys.modules[k] for k in fakes}, (time.sleep, sys.argv, sys.stdout)
        sys.modules.update(fakes)
        time.sleep, sys.argv, urllib.request.urlopen, sys.stdout = lambda s: None, ["syncthing-check"], api, io.StringIO()
        try:
            exec(compile(src, "syncthing-check", "exec"), {"__name__": "__main__"})
        finally:
            sys.modules.update(real)
            time.sleep, sys.argv, sys.stdout = old
        return d.take("syncthing-check")

    check(run() == [], "syncthing-check: a good run sent something")
    got = run(disk=90, done=95, errors=True, units=["immich-night-stop.service", "vaultwarden-backup.service"])
    want = [("later", "🟡 laptop is behind with syncing"), ("later", '🟡 The folder "backups" has sync errors'), ("urgent", "🔴 The app server is running out of disk space"),
            ("later", "🟡 The job immich-night-stop failed"), ("urgent", "🔴 The Vaultwarden backup failed")]
    check(got == want, f"syncthing-check: {got}")
    got = run(systemctl=1, disk=90, done=95, errors=True)
    check(not [t for _, t in got if "✅" in t], f"syncthing-check, systemctl broken: {got}")
    got = run(api_down=True)
    check(sorted(got) == sorted([("later", "🟡 Syncthing doesn't answer"), ("urgent", "✅ The app server has enough disk space again"),
                                 ("later", "✅ The job immich-night-stop shows no error now"), ("urgent", "✅ The Vaultwarden backup shows no error now")]), f"syncthing-check, no API: {got}")
    got = run(unseen=5)
    check(sorted(got) == sorted([("later", "🟡 laptop hasn't synced for 5 days"), ("later", '✅ The folder "backups" has no sync errors now'),
                                 ("later", "✅ Syncthing is back")]), f"syncthing-check, PC away: {got}")
    check(run(removed=True) == [], "syncthing-check: a removed PC does not sync again")
    check(len(run()) == 2 and run() == [], "syncthing-check: is back must come once for each")


def test_pve():
    """Small Handlebars: only what the body uses."""
    text = (ANSIBLE / "host.yml").read_text()
    lines = re.search(r"pve_discord_body: !unsafe >-\n((?: {10}.*\n)+)", text).group(1)
    body = " ".join(line.strip() for line in lines.splitlines())

    def render(severity, kind, title):
        out = re.sub(r'\{\{#if \(eq (severity|fields\.type) "(\w+)"\)\}\}(.*?)(?:\{\{else\}\}(.*?))?\{\{/if\}\}',
                     lambda m: m[3] if {"severity": severity, "fields.type": kind}[m[1]] == m[2] else m[4] or "", body)
        out = out.replace("{{ escape title }}", json.dumps(title)[1:-1])
        check("{{" not in out, f"PVE: unknown template part: {out}")
        embeds = json.loads(out)["embeds"]
        look(embeds[0], "PVE")
        return embeds[0]["title"]

    check(render("error", "vzdump", 'vzdump backup status (pve): "backup" failed') == "🔴 A backup failed", "PVE: backup title")
    check(render("warning", "replication", "Replication failed") == "🔴 Replication failed", "PVE: other title")
    check(render("info", "", "Test notification") == "🧪 Test notification", "PVE: test title")


FAKE_PVESH = '''#!/usr/bin/env python3
import json, os, sys
verb, path, *opts = sys.argv[1:]
state = json.load(open(os.environ["PVE_STATE"]))
rules, name = state["rules"], path.split("matchers")[-1].strip("/")
if verb == "get":
    print(json.dumps(list(rules.values()) if "matchers" in path else []))
else:
    args = list(zip(opts[::2], opts[1::2]))
    name = name or dict(args)["--name"]
    assert (verb == "create") == (name not in rules) and {k for k, _ in args} <= {"--name", "--match-severity", "--target"}, sys.argv
    rule = rules.setdefault(name, {"name": name})
    for key in ("match-severity", "target"):
        if given := [v for k, v in args if k == "--" + key]:
            rule[key] = given
    state["writes"] += 1
    json.dump(state, open(os.environ["PVE_STATE"], "w"))
'''


def test_pve_rule(tmp):
    """B-134: the real tasks of host.yml make the rule, repair the old one, and leave a right one alone; pvesh is a fake, no Proxmox needed."""
    text = (ANSIBLE / "host.yml").read_text()
    tasks = ""
    for name in ("Read notification endpoints and matchers", 'PVE matcher "discord-alerts" (warnings and errors)', "Keep its severities in one rule"):
        task = re.search(rf"^    - name: {re.escape(name)}\n(?:      .*\n)+", text, re.M)
        check(task, f"PVE rule: no task {name!r} in host.yml")
        tasks += task[0] if task else ""
    (tmp / "pve").mkdir()
    (tmp / "pve/pvesh").write_text(FAKE_PVESH)
    (tmp / "pve/pvesh").chmod(0o755)
    (tmp / "pve/rule.yml").write_text(f"- hosts: localhost\n  connection: local\n  gather_facts: false\n  tasks:\n{tasks}")
    state = tmp / "pve/state.json"
    env = {**os.environ, "PATH": f"{tmp}/pve:{os.environ['PATH']}", "PVE_STATE": str(state)}
    # B-134: Proxmox's default mode "all" (proxmox-notify): every match-severity entry must hold the severity
    sent = lambda rule: [s for s in ("info", "notice", "warning", "error") if all(s in m.split(",") for m in rule["match-severity"])]
    old = {"name": "discord-alerts", "match-severity": ["warning", "error"], "target": ["discord"]}
    right = {**old, "match-severity": ["warning,error"]}
    check(sent(old) == [], "PVE rule: the old rule must match nothing here, or this test proves nothing")
    for case, before, writes in (("no rule yet", {}, 1), ("the old rule", {"discord-alerts": old}, 1), ("a right rule", {"discord-alerts": right}, 0)):
        state.write_text(json.dumps({"rules": before, "writes": 0}))
        r = subprocess.run(["ansible-playbook", "-i", "localhost,", str(tmp / "pve/rule.yml")], env=env, capture_output=True, text=True)
        after = json.loads(state.read_text())
        rule = after["rules"].get("discord-alerts", old)
        check(r.returncode == 0 and rule == right and sent(rule) == ["warning", "error"] and after["writes"] == writes,
              f"PVE rule, {case}: {after} {r.stdout[-500:] if r.returncode else ''}")


def test_renovate(run, tmp):
    stub = tmp / "bin"
    stub.mkdir()
    (stub / "curl").write_text('#!/bin/bash\nwhile [ $# -gt 0 ]; do [ "$1" = -d ] && printf %s "$2" >"$OUT"; shift; done\n')
    (stub / "curl").chmod(0o755)
    env = {**os.environ, "PATH": f"{stub}:{os.environ['PATH']}", "OUT": str(tmp / "renovate.json"), "WEBHOOK": "https://discord.invalid/x",
           "RUN_URL": "https://github.com/ixphat/homelab-iac/actions/runs/1"}
    for kind, title in (("renovate", "🟡 An update is stuck on GitHub"), ("monday", "🟡 The Monday check on GitHub did not pass"),
                        ("test", "🧪 Test: GitHub can reach this channel")):
        (tmp / "renovate.json").unlink(missing_ok=True)
        r = subprocess.run(["bash", "-euo", "pipefail", "-c", run], env={**env, "KIND": kind}, capture_output=True, text=True)
        check(r.returncode == 0, f"GitHub step, {kind}: {r.stderr}")
        message = json.loads((tmp / "renovate.json").read_text())
        check(list(message) == ["embeds"], f"GitHub step, {kind}: more than the embed")
        check(message["embeds"][0]["title"] == title, f"GitHub step, {kind}: title {message['embeds'][0]['title']!r}")
        look(message["embeds"][0], f"GitHub step, {kind}")


# B-134: the owner's list; no entry for a rule = the test fails
CHANNELS = {
    "urgent": "SiteDown PolkaPageDown MostSitesDown DnsDown LokiNotReady GuestDown RootDiskFull AuthBanned AutheliaLoginFailed AutheliaLoginFailures "
              "PveSshNotFromTailnet SudoUnexpected HermesLanDrop PolkaLanDrop DiskProblem TrapTouched AuthentikLoginFailed",
    "later": "CertExpiringSoon TargetDown MemoryLow MemoryKill JobFailed CheckResultsOld LogsMissing HermesUnauthorizedUser HermesRestarting "
             "GithubSetRefreshFailed SecurityUpdateFailed SecurityUpdateMissing AutheliaLogin AuthentikLogin AuthentikAccountChanged "
             "AuthentikSettingsChanged AuthentikNightMissing AutheliaRestartMissed",
    "healthchecks": "Watchdog DiscordNotifyFailing",
}
EVENTS = ("DiskProblem TrapTouched AutheliaLogin AutheliaLoginFailed AutheliaLoginFailures AuthBanned PveSshNotFromTailnet SudoUnexpected "
          "HermesLanDrop PolkaLanDrop HermesUnauthorizedUser SecurityUpdateFailed MemoryKill AuthentikLogin AuthentikLoginFailed AuthentikAccountChanged "
          "AuthentikSettingsChanged").split()
INFO = ("AutheliaLogin", "AuthentikLogin", "AuthentikAccountChanged")


def relabel(labels, configs):
    """Prometheus's alert_relabel_configs, action replace only."""
    for c in configs:
        m = re.fullmatch(c["regex"], ";".join(labels.get(s, "") for s in c["source_labels"]))
        if m:
            labels[c["target_label"]] = c.get("replacement") or m[1]
    return labels


def render(text, labels, value=5):
    """The few Go template parts the rules use; the promtool tests prove the same with the real Prometheus."""
    lab = lambda n: labels.get(n, "")
    tests = {"eq": lambda n, s: lab(n) == s, "match": lambda n, s: re.search(s, lab(n)) is not None}

    def expr(e):
        if m := re.fullmatch(r"\$labels\.(\w+)", e):
            return lab(m[1])
        if m := re.fullmatch(r'reReplaceAll "([^"]*)" "" \$labels\.(\w+)', e):
            return re.sub(m[1], "", lab(m[2]))
        if e.startswith("$labels.name | "):
            name = lab("name")
            for old, new in re.findall(r'reReplaceAll "([^"]*)" "([^"]*)"', e):
                name = re.sub(old, new.replace("$1", r"\1"), name)
            return name
        return {"$value": str(value), '$value | printf "%.0f"': str(value),"$value | humanizePercentage": "90%", ".": dot[-1]}[e]

    def cond(e):
        if m := re.fullmatch(r'match "([^"]*)" \$labels\.(\w+)', e):
            return tests["match"](m[2], m[1])
        if m := re.fullmatch(r'eq \$labels\.(\w+) "([^"]*)"', e):
            return tests["eq"](m[1], m[2])
        if e.startswith("and "):
            return all(cond(part) for part in re.findall(r"\(([^)]*)\)", e))
        return bool(expr(e))

    out, on, done, dot = "", [True], [], [""]
    for part in re.split(r"(\{\{.*?\}\})", text):
        word = part[2:-2].strip() if part.startswith("{{") else None
        if word is None:
            out += part if all(on) else ""
        elif word.startswith(("if ", "with ")):
            on.append(cond(word.split(" ", 1)[1]))
            done.append(on[-1])
            dot.append(expr(word[5:]) if word.startswith("with ") else dot[-1])
        elif word.startswith("else"):
            on[-1] = not done[-1] and (word == "else" or cond(word[8:]))
            done[-1] = done[-1] or on[-1]
        elif word == "end":
            on.pop(), done.pop(), dot.pop()
        else:
            out += expr(word) if all(on) else ""
    return out


def test_numbers(data):
    """B-134: a number in a message comes from the alert itself, or equals the rule or setting named here."""
    rules = {r["alert"]: r for r in data["prom"] + data["loki"]}
    host, authelia = (ANSIBLE / "host.yml").read_text(), (ANSIBLE / "roles/authelia/templates/configuration.yml.j2").read_text()
    in_text = lambda s: re.findall(r"\b(?:\d+ ?(?:%|\w+)|an hour|tomorrow)", re.sub(r"\{\{.*?\}\}|\]\([^)]*\)", "", s))
    known = {
        ("AutheliaLoginFailures", "10 minutes"): "[10m]" in rules["AutheliaLoginFailures"]["expr"],
        ("HermesRestarting", "10 minutes"): "[10m]" in rules["HermesRestarting"]["expr"],
        ("RootDiskFull", "100%"): True,
        ("AuthBanned", "an hour"): re.search(r"^  ban_time: 1h$", authelia, re.M),
        ("SecurityUpdateMissing", "2 days"): "[26h]" in rules["SecurityUpdateMissing"]["expr"] and rules["SecurityUpdateMissing"]["for"] == "24h",
        ("AuthentikNightMissing", "2 days"): "[26h]" in rules["AuthentikNightMissing"]["expr"] and rules["AuthentikNightMissing"]["for"] == "24h",
        ("SecurityUpdateFailed", "tomorrow"): True,  # B-77: Debian's daily timer
        ("guest-backups", "2 days"): '-name "vzdump-*-${id}-*.zst" -mtime -2 ' in host,
        ("offsite-backup", "2 days"): "last-ok -mmin -2880 " in host,
        ("expiring-keys", "30 days"): len(re.findall(r"date -d '[0-9-]{10} -30 days'", host)) == 2,
    }
    texts = {n: r.get("annotations", {}) for n, r in rules.items()} | {n: {k: c[k] for k in ("title", "text", "fixed")} for n, c in data["checks"].items()}
    found = {(n, num) for n, a in texts.items() for k, s in a.items() if k in ("title", "summary", "action", "text", "fixed") for num in in_text(s)}
    check(found == set(known), f"numbers without a known source, or gone: {found ^ set(known)}")
    for (n, num), ok in known.items():
        check(ok, f"{n} says {num!r}, but the rule or setting says something else")
    check(re.search(r"^  max_retries: 5\n  find_time: 15m$", authelia, re.M) and "after 5 wrong tries" in (REPO / "docs/runbooks/alert-help.md").read_text(),
          "alert-help.md tells after how many tries Authelia locks a user")


def test_alertmanager(binary, data, tmp):
    got, texts, pings, refuse = [], [], [], []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            path = self.path.strip("/")
            code = refuse.pop() if refuse and path.endswith("/slack") else 200
            if path in ("urgent/slack", "later/slack") and code == 200:
                check(list(body) == ["attachments"] and len(body["attachments"]) == 1, f"Alertmanager: more than the message: {body}")
                got.append((path.split("/")[0], body["attachments"][0]))
            elif path in ("hc", "hc-fail"):
                pings.append(path)
            if not code:  # B-134: a broken answer; Go's own error text holds the whole address
                self.wfile.write(b"broken\r\n\r\n")
                self.close_connection = True
                return
            self.send_response(code)
            self.end_headers()
            self.wfile.write(b"ok" if code == 200 else b"no")

        def log_message(self, *a):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    for name, path in (("discord-webhook", "urgent/slack"), ("discord-webhook-later", "later/slack"), ("healthchecks-watchdog", "hc"), ("healthchecks-watchdog-fail", "hc-fail")):
        (tmp / name).write_text(f"{base}/{path}")
    tasks = (ANSIBLE / "roles/monitoring/tasks/main.yml").read_text()
    check(len(re.findall(r'content: "\{\{ \w*discord_webhook_url\w* \}\}/slack"', tasks)) == 2, "both webhook files on CT 116 need /slack at the end")
    for task in re.split(r"^- name: ", tasks, flags=re.M):
        check("discord_webhook_url" not in task or "\n  no_log: true" in task, f"a webhook address could reach a log or a diff: {task.splitlines()[0]}")
    (tmp / "alertmanager-discord.tmpl").write_text((ANSIBLE / "roles/monitoring/files/alertmanager-discord.tmpl").read_text())
    conf = (ANSIBLE / "roles/monitoring/files/alertmanager.yml").read_text()
    repeats = re.findall(r"repeat_interval: (\S+)", conf)
    check(repeats[0] == "12h" and set(repeats[3:]) == {"24h"}, f"Alertmanager: repeat times {repeats}")
    check(conf.count("group_interval: 2m") == 3, "Alertmanager: an event lasts 5 minutes, so its second try must come earlier")
    # B-134: only the waits are shorter than on CT 116
    conf = re.sub(r"group_(wait|interval): \S+", r"group_\1: 500ms", conf.replace("/etc/prometheus/", f"{tmp}/"))
    (tmp / "alertmanager.yml").write_text(conf)
    port = server.server_port + 1 if server.server_port < 65000 else server.server_port - 1
    log = open(tmp / "am.log", "w")
    am = subprocess.Popen([binary, f"--config.file={tmp}/alertmanager.yml", f"--storage.path={tmp}/am", f"--web.listen-address=127.0.0.1:{port}",
                           "--cluster.listen-address="], stdout=log, stderr=log)

    def fire(*alerts, resolved=False):
        # B-134: an older start makes Alertmanager skip group_wait, and then a held-back alert can slip out
        now = datetime.now(timezone.utc)
        ends = now if resolved else now + timedelta(minutes=5)
        out = [{"labels": lab, "annotations": ann, "startsAt": now.isoformat(), "endsAt": ends.isoformat()} for lab, ann in alerts]
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/v2/alerts", json.dumps(out).encode(), {"Content-Type": "application/json"})
        urlopen(req, timeout=5)

    def take(quiet=1.5):
        """Waits until nothing came for `quiet` seconds; the config's waits are 0.5 s."""
        count = -1
        while count != len(got):
            count = len(got)
            time.sleep(quiet)
        out = sorted((c, e["title"]) for c, e in got)
        texts[:] = sorted(e["text"] for _, e in got)
        for _, e in got:
            look(e, "Alertmanager")
            gone = "is back" in e["title"] and re.fullmatch(r"> It was gone for about \d+ (minutes|hours)\.", e["text"])
            check(not e["title"].startswith("✅") or gone or e["text"] == "> Nothing left to do.", f"Alertmanager: a time only for something that was down: {e}")
        got.clear()
        return out

    def failed(integration):
        text = urlopen(f"http://127.0.0.1:{port}/metrics", timeout=5).read().decode()
        return sum(float(n) for n in re.findall(rf'^alertmanager_notifications_failed_total{{integration="{integration}",.*}} (\S+)$', text, re.M))

    rules = {r["alert"]: r for r in data["prom"] + data["loki"]}
    from_prom = {r["alert"] for r in data["prom"]}

    def alert(rule, /, **labels):
        r = rules[rule]
        lab = {"alertname": rule, **{k: v for k, v in r.get("labels", {}).items() if "{{" not in v}, **labels}
        ann = {k: render(v, lab) for k, v in r.get("annotations", {}).items()}
        lab.update({k: render(v, lab) for k, v in r.get("labels", {}).items() if "{{" in v})
        return (relabel(lab, data["relabel"]) if rule in from_prom else lab), ann

    try:
        deadline = time.monotonic() + 60
        while True:
            ended = am.poll() is not None
            if not ended:
                try:
                    urlopen(f"http://127.0.0.1:{port}/-/ready", timeout=1)
                    break
                except OSError:
                    pass
            if ended or time.monotonic() > deadline:
                tail = "\n".join((tmp / "am.log").read_text(errors="replace").splitlines()[-20:])
                sys.exit(f"Alertmanager {'ended' if ended else 'never answered /-/ready in 60 s'}; end of its log:\n{tail}")
            time.sleep(1)
        named = {n: c for c, names in CHANNELS.items() for n in names.split()}
        check(set(named) == set(rules), f"rules without a decided channel, or gone: {set(named) ^ set(rules)}")
        extra = {"SiteDown": {"instance": "https://grafana.ixphat.xyz/api/health"}, "GuestDown": {"id": "lxc/113", "instance": "pve"},
                 "RootDiskFull": {"id": "lxc/117", "instance": "pve"}, "LogsMissing": {"host": "gatus"}, "SecurityUpdateFailed": {"host": "gatus"},
                 "SecurityUpdateMissing": {"host": "gatus"}, "JobFailed": {"name": "homelab-check.service", "instance": "pve"},
                 "TrapTouched": {"host": "docker", "src": "192.168.1.57", "port": "23"}, "SudoUnexpected": {"host": "gatus", "sudo_user": "x1"},
                 "TargetDown": {"instance": "docker", "job": "node"}, "MemoryLow": {"instance": "docker"}, "MemoryKill": {"instance": "hermes"}, "PveSshNotFromTailnet": {"src": "192.168.1.57"},
                 "PolkaLanDrop": {"dst": "192.168.1.15"}, "DiskProblem": {"disk": "/dev/sda", "problem": "another part of the disk went bad and was replaced by a spare"},
                 "AuthentikLogin": {"who": "phat", "client_ip": "192.168.1.13"}, "AuthentikLoginFailed": {"who": "a closed account"},
                 "AuthentikAccountChanged": {"kind": "user", "what": "test-person", "action": "model_created"},
                 "AutheliaLogin": {"user": "phat", "remote_ip": "192.168.1.13"}, "AutheliaLoginFailed": {"user": "phat", "remote_ip": "192.168.1.13"}}
        alerts = {n: alert(n, **extra.get(n, {})) for n in rules if n != "MostSitesDown"}
        name = {"SiteDown": ("Grafana is down", "Grafana is back"), "GuestDown": ("Tailscale at home is down", "Tailscale at home is back"),
                "RootDiskFull": ("The status page is running out of disk space", "The status page has enough disk space again"),
                "MemoryLow": ("The app server is running out of memory", "The app server has enough memory again"), "MemoryKill": ("Hermes had to stop a program", "")}
        titles = {n: name.get(n, (ann.get("title"), ann.get("fixed"))) for n, (_, ann) in alerts.items()}
        fire(*alerts.values())
        all_sent = take()
        icons = {n: "🔵" if n in INFO else {"later": "🟡", "urgent": "🔴"}.get(c) for n, c in named.items()}
        want = sorted((named[n], f"{icons[n]} {t[0]}") for n, t in titles.items() if named[n] != "healthchecks")
        check(all_sent == want, f"Alertmanager: each alert once in its channel: {set(all_sent) ^ set(want)}")
        check("hc" in pings and "hc-fail" in pings, f"healthchecks.io must get the Watchdog and the failed Discord alert: {pings}")
        fire(*alerts.values(), resolved=True)
        fixed = take()
        want = sorted((named[n], f"✅ {t[1]}") for n, t in titles.items() if n not in EVENTS and named[n] != "healthchecks")
        check(fixed == want, f"Alertmanager: is back: {set(fixed) ^ set(want)}")

        # B-134: every site and guest has a name, a logo and words of its own
        sites = [(p, alert("SiteDown", instance=f"https://{p}.ixphat.xyz")) for p in data["sites"]]
        check({p for p, (lab, _) in sites if lab.get("site") == data["site_words"].get(p, {}).get("name")} == set(data["sites"]), "monitoring_sites needs a row per site")
        guests = [(h, alert("GuestDown", id=f"lxc/{100 + int(ip.split('.')[-1])}", instance="pve")) for h, ip in data["guests"].items()]
        check(set(data["guests"]) | {"pve"} == set(data["host_words"]), "monitoring_hosts needs a row per machine")
        for words, kind in ((data["site_words"], sites), (data["host_words"], guests)):
            for key, one in kind:
                fire(one)
                while not got:
                    time.sleep(0.1)
                (_, e), w = got[0], words[key]
                check(e["title"] == f"🔴 {w['name']} is down" and e["text"].startswith(f"> {w['text']} [") and e["thumb_url"] == f"{ICONS}{w['icon']}.png", f"{key}: {e}")
                fire(one, resolved=True)
                while len(got) < 2:
                    time.sleep(0.1)
                check(got[1][1]["title"] == f"✅ {w['name']} is back" and re.fullmatch(r"> It was gone for about \d+ minutes\.", got[1][1]["text"]), f"{key}: {got[1]}")
                take(0)

        # B-134: VM 120 dies: its sites, data and logs are held back, other hosts' sites are not
        site = lambda name: alert("SiteDown", instance=f"https://{name}.ixphat.xyz")
        guest = alert("GuestDown", id="qemu/120", instance="pve")
        held = [site("vault"), site("ezb"), alert("TargetDown", instance="docker", job="node"), alert("LogsMissing", host="docker")]
        others = [site("grafana"), site("auth")]
        fire(guest, *held, *others)
        out = take()
        check(out == [("urgent", "🔴 Grafana is down"), ("urgent", "🔴 The app server is down"), ("urgent", "🔴 The login page is down")], f"dead guest: {out}")
        fire(*held, *others, resolved=True)
        fire(guest)
        out = take()
        check(out == [("urgent", "✅ Grafana is back"), ("urgent", "✅ The login page is back")], f"dead guest, sites back: {out}")
        fire(guest, resolved=True)
        out = take()
        check(out == [("urgent", "✅ The app server is back")] and take() == [], f"is back must come once: {out}")

        # B-134, accepted: a guest is back before its site answers, so a slow site can still send its own two messages
        fire(guest, site("vault"))
        steps = take()
        fire(guest, resolved=True)
        steps += take()
        fire(site("vault"), resolved=True)
        steps += take()
        want = ["🔴 The app server is down", "✅ The app server is back", "🔴 Vaultwarden is down", "✅ Vaultwarden is back"]
        check(sorted(t for _, t in steps) == sorted(want), f"slow site after its guest: {steps}")

        # B-134: a site that was already red, then its guest dies and comes back: both get "is back", and the next outage is told
        steps = []
        for what, resolved in ((site("vault"), False), (guest, False), (guest, True), (site("vault"), True), (site("vault"), False), (site("vault"), True)):
            fire(what, resolved=resolved)
            steps += [t for _, t in take()]
        check(steps == ["🔴 Vaultwarden is down", "🔴 The app server is down", "✅ The app server is back", "✅ Vaultwarden is back",
                        "🔴 Vaultwarden is down", "✅ Vaultwarden is back"], f"site red before its guest: {steps}")
        cert, _ = alert("CertExpiringSoon", instance="https://vault.ixphat.xyz", job="blackbox")
        check(cert["host"] == "caddy", "a site's certificate must point to Caddy")

        # B-134: Caddy dead = every site; most sites down = one message
        fire(alert("GuestDown", id="lxc/115", instance="pve"), alert("MostSitesDown"), site("vault"), site("auth"))
        out = take()
        check(out == [("urgent", "🔴 Caddy is down")], f"dead Caddy: {out}")
        fire(alert("GuestDown", id="lxc/115", instance="pve"), alert("MostSitesDown"), site("vault"), site("auth"), resolved=True)
        take()
        fire(alert("MostSitesDown"), site("vault"), site("auth"))
        out = take()
        check(out == [("urgent", "🔴 Almost all your sites are down")], f"most sites: {out}")
        # B-134: a storage that is off is no guest, and holds nothing back
        fire(alert("GuestDown", id="storage/pve/x1", instance="pve"), alert("LogsMissing", host="pve"))
        out = take()
        check(out == [("later", "🟡 No logs from pve"), ("urgent", "🔴 Proxmox lost a storage")], f"storage: {out}")
        fire(alert("LogsMissing", host="pve"), resolved=True)
        take()
        # B-134: a guest that is not in the inventory has pve as host, and must not hold back pve's own alerts
        fire(alert("GuestDown", id="lxc/199", instance="pve"), alert("TargetDown", instance="pve", job="node"))
        out = take()
        check(out == [("later", "🟡 Some measurements are missing"), ("urgent", "🔴 A machine is down")], f"unknown guest: {out}")
        fire(alert("TargetDown", instance="pve", job="node"), resolved=True)
        take()
        # A-08, B-134: Discord refuses the first two messages: both still arrive, at the next group_interval, and the counter of DiscordNotifyFailing sees it
        check(failed("slack") == 0 and 'integration="slack"' in rules["DiscordNotifyFailing"]["expr"], "DiscordNotifyFailing must count Alertmanager's Slack sender")
        refuse[:] = [429, 404]
        fire(alert("SudoUnexpected", host="gatus"), alert("DnsDown", host="adguard"))
        out = take()
        check(out == [("urgent", "🔴 Someone tried to get admin rights on gatus"), ("urgent", "🔴 Your DNS is broken")], f"refused by Discord: {out}")
        check(failed("slack") == 2 and failed("webhook") == 0, "a refused message must count for Discord, not for healthchecks.io")
        refuse[:] = [0]
        fire(alert("LokiNotReady"))
        check(take() == [("urgent", "🔴 The log storage is down")] and not refuse, "a broken connection: must try again")
        text = (tmp / "am.log").read_text()
        check("status code 404" in text and "malformed HTTP" in text and "<redacted>" in text and base not in text,
              "Alertmanager's log must tell the error, never the webhook address")

        # B-134: strange login name, unknown severity, failed backup, test messages
        fire(alert("AutheliaLoginFailed", user=EVIL, factor="1FA", remote_ip="192.168.1.57"))
        time.sleep(3)
        no_link(got[0][1]["text"], "Alertmanager")
        take(0)
        # ADR-033 #12: a name typed in authentik, by an admin or at the login page
        fire(alert("AuthentikLoginFailed", who=EVIL, client_ip="192.168.1.57"), alert("AuthentikLogin", who=EVIL, client_ip="192.168.1.57"),
             alert("AuthentikAccountChanged", kind="user", what=EVIL, action="model_updated"))
        time.sleep(3)
        check(len(got) == 3, f"authentik: one message each: {got}")
        for _, message in got:
            no_link(message["text"], "authentik")
        take(0)
        # ADR-033 #12: made, put in a department and closed within a minute = one message about that person
        fire(*[alert("AuthentikAccountChanged", kind="user", what="test-person", action=a) for a in ("model_created", "model_updated")])
        check(take() == [("later", "🔵 An account in authentik changed")], "authentik: the steps for one person must share a message")
        fire(({"alertname": "New", "severity": "typo"}, {}), alert("JobFailed", name="seafile-backup.service", instance="docker"),
             ({"alertname": "T1", "severity": "test"}, {"title": "Test message", "summary": "Urgent alerts arrive here."}),
             ({"alertname": "T2", "severity": "test-later"}, {"title": "Test message", "summary": "Alerts that can wait arrive here."}))
        out = take()
        check(out == [("later", "🧪 Test message"), ("urgent", "🔴 New"), ("urgent", "🔴 The Seafile backup failed"), ("urgent", "🧪 Test message")],
              f"unknown severity, backup and test: {out}")
        # B-134: several machines or addresses in one message
        fire(*[alert("LogsMissing", host=h) for h in ("gatus", "hermes", "terminal")])
        out = take()
        check(out == [("later", "🟡 No logs from gatus and 2 more")], f"three machines: {out}")
        fire(*[alert("LogsMissing", host=h) for h in ("gatus", "hermes", "terminal")], resolved=True)
        out = take()
        check(out == [("later", "✅ Logs come again from gatus and 2 more")], f"three machines back: {out}")
        fire(*[alert("HermesLanDrop", dst=f"192.168.1.{i}") for i in range(9)])
        out = take()
        check(out == [("urgent", "🔴 Hermes tried to get into your home network")], f"nine at once: {out}")
        # B-134: every source of measurements has words of its own, and two silent ones give two messages
        scrape = (ANSIBLE / "roles/monitoring/templates/prometheus.yml.j2").read_text()
        nodes = re.findall(r"'(\w+)'", re.search(r"for host in \[(.*?)\] %\}\n +- targets: .*:9100", scrape)[1])
        sources = [("node", n) for n in nodes] + [(j, "x1") for j in re.findall(r"^  - job_name: (\S+)", scrape, re.M) if j != "node"]
        fire(*[alert("TargetDown", job=j, instance=i) for j, i in sources])
        check(take() == [("later", "🟡 Some measurements are missing")] * len(sources) and len(set(texts)) == len(sources) > 9
              and not [t for t in texts if "Nothing comes from" in t], f"sources without words of their own, or in one message: {texts}")
        fire(*[alert("TargetDown", job=j, instance=i) for j, i in sources], resolved=True)
        check(len(take()) == len(sources), "each source of measurements is back on its own")
        fire(*[alert("TargetDown", job="blackbox", instance=f"https://{s}.ixphat.xyz") for s in data["sites"]])
        out = take()
        check(out == [("later", "🟡 Some measurements are missing")], f"all site checks fail together, one message: {out}")
        fire(*[alert("TargetDown", job="blackbox", instance=f"https://{s}.ixphat.xyz") for s in data["sites"]], resolved=True)
        take()
        # B-134: a second one is never swallowed: other machine, other address, other port
        fire(alert("MemoryKill", instance="docker"), alert("MemoryKill", instance="hermes"))
        out = take()
        check(len(out) == 1 and out[0][1].endswith("had to stop a program and 1 more"), f"two machines without memory: {out}")
        for rule, who in (("PveSshNotFromTailnet", {}), ("AutheliaLogin", {"user": "phat"})):
            label = "remote_ip" if who else "src"
            for ip in ("192.168.1.61", "192.168.1.62"):
                fire(alert(rule, **who, **{label: ip}))
                out = take()
                check(len(out) == 1 and ip in texts[0], f"{rule} from {ip}: {out} {texts}")
        fire(*[alert("AutheliaLogin", user="phat", remote_ip=ip) for ip in ("192.168.1.64", "192.168.1.65")])
        check(len(take()) == 2 and ".64" in texts[0] and ".65" in texts[1], f"two logins at the same moment: {texts}")
        fire(*[alert("GuestDown", id=i, instance="pve") for i in ("lxc/113", "qemu/122")])
        out = take()
        check(out == [("urgent", "🔴 Hermes is down"), ("urgent", "🔴 Tailscale at home is down")], f"two machines at the same moment: {out}")
        fire(*[alert("TrapTouched", host=h, src="192.168.1.63", port=p) for h, p in (("docker", "22"), ("hermes", "3389"))])
        out = take()
        check(len(out) == 1 and "192.168.1.63, and tried several things." in texts[0], f"two trap ports: {out} {texts}")
        for src in ("192.168.1.13", "192.168.1.42", "192.168.1.15", "192.168.1.44", "172.18.0.5"):  # B-134: each kind of source fits the look
            fire(alert("TrapTouched", host="docker", src=src, port="23"))
        check(len(take()) == 5 and sum("192.168" in t for t in texts) == 1, f"trap sources, an address only for the unknown one: {texts}")
        fire(alert("SudoUnexpected", host="docker", sudo_user="x1"), alert("SudoUnexpected", host="docker"))
        out = take()
        check(out == [("urgent", "🔴 Someone tried to get admin rights on docker"), ("urgent", "🔴 Someone used admin rights on docker")]
              and "It was refused. Not you? [Check who it was]" in texts[0] and "Then someone is inside. [See what they did]" in texts[1], f"admin rights: {out} {texts}")
        fire(alert("AutheliaLoginFailed", user="x" * 5000, factor="1FA", remote_ip="192.168.1.57"))
        time.sleep(3)
        check(len(got) == 1 and len(got[0][1]["text"]) < 600, "a very long login name must be cut")
        got.clear()
    finally:
        am.terminate()
        am.wait(10)
        server.shutdown()


urlopen = urllib.request.urlopen
with tempfile.TemporaryDirectory() as t:
    tmp = Path(t)
    r = subprocess.run(["ansible-playbook", "-i", "localhost,", "tests/alert-look.yml", "-e", f"look_out={t}"], cwd=ANSIBLE, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-3000:] + r.stderr[-2000:])
    data = json.loads((tmp / "look.json").read_text())
    sender = load_sender(tmp)
    discord = test_sender(sender, tmp)
    test_syncthing(sender, discord, tmp)
    test_pve()
    test_pve_rule(tmp)
    test_renovate(data["renovate"], tmp)
    test_numbers(data)
    for name, c in data["checks"].items():
        where = lambda s: s.replace("<where>", "monitoring and terminal").replace("(logs)", f"({sender.logs('{host=`pve`}')})")
        look(sender.embed("urgent", where(c["title"]), where(c["text"]), c["icon"]), f"homelab_checks {name}")
        look(sender.embed("fixed", where(c["fixed"]), "Nothing left to do.", c["icon"]), f"homelab_checks {name}, back")
        look(sender.embed("later", f"Couldn't check {c['what']}", "It tries again by itself. [See why](https://a.b)", c["icon"]), f"homelab_checks {name}, not run")
    urllib.request.urlopen = urlopen
    if len(sys.argv) > 1:
        test_alertmanager(sys.argv[1], data, tmp)
    else:
        print("alert look: Alertmanager part skipped, no binary given (CI runs it)")
print(f"alert look test: fail={fail}")
sys.exit(fail)
