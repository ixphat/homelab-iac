#!/usr/bin/env python3
"""ADR-015: the real n8n role with the real image and VM 125's real outgoing rules, against stand-ins for Prometheus, GitHub, Discord and healthchecks.io.

CI only: it installs into /opt/n8n and changes the network of the machine, so it needs a throwaway one and root.
"""
import email.parser
import email.policy
import http.server
import json
import os
import re
import secrets
import shutil
import sqlite3
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ANSIBLE = REPO / "ansible"
WORK = Path("/tmp/n8n-e2e")
DATA = Path("/opt/n8n/data")
MODE, LOG = WORK / "mode", WORK / "requests.jsonl"
UID = 10125
# ADR-015 #7: addresses out of VM 125's own lists; .20 and 1.1.1.1 are in none of them
OUTSIDE = {"api.github.com": "140.82.112.10", "discord.com": "162.159.128.233", "hc-ping.com": "159.69.66.229"}
ALL = ["192.168.1.16/24", "192.168.1.20/24", "1.1.1.1/32", *(f"{ip}/32" for ip in OUTSIDE.values())]
RUN_ID = 50744356590
PING = "/00000000-0000-4000-8000-000000000000"
ACCOUNT = {"email": "e2e@example.com", "firstName": "E2E", "lastName": "Test", "password": "Aa1" + secrets.token_hex(12)}
STORES = ("/var/lib/docker", "/var/lib/containerd")
fail = 0


def check(ok, text):
    global fail
    print(("ok: " if ok else "::error::n8n: ") + text, flush=True)
    fail |= not ok


def run(*args, ok=True, timeout=600, **more):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, **more)
    if ok and r.returncode:
        sys.exit(f"::error::{' '.join(args)[:200]}: exit {r.returncode}\n{r.stdout[-6000:]}\n{r.stderr[-3000:]}")
    return r


def prometheus(mode, query):
    settings = json.loads((WORK / "settings.json").read_text())
    if query != settings["query"]:
        return 400, {"status": "error", "error": "another query"}
    now, out = time.time(), []

    def add(m, value, **labels):
        out.append({"metric": {"m": m, **labels}, "value": [now, str(value)]})

    for name in settings["checks"]:
        hit = mode == "allfailed" or name == "guest-backups"
        result = {"failed": 0, "allfailed": 0, "off": 3}.get(mode, 1) if hit else 1
        last = now - (30 if mode == "old" and hit else 1) * 3600
        for m, value in (("now", result), ("last", last), ("max", 93600), ("worst", max(86700, now - last)), ("seen", 2016)):
            add(m, value, check=name, instance="pve", job="node")
    add("certdays", 2 if mode == "allfailed" else 60)
    add("certmissing", 0)
    return 200, {"status": "success", "data": {"resultType": "vector", "result": out}}


def roadmap(mode):
    day = [time.strftime("%Y-%m-%d", time.gmtime(time.time() + 7 * 3600 + n * 86400)) for n in (-3, 10)]
    items = [f"by {day[1]} | B-901: First thing. More", f"by {day[1]} | B-902: Second thing. More", f"after {day[0]} | B-903: No deadline"]
    items += [f"due {day[0]} | B-900: Late thing. More"] if mode in ("overdue", "allfailed") else []
    return "# Roadmap: made up\n\n" + "".join(f"| {item} | Open | [x](x.md) |\n" for item in items)


def github(mode, path, headers):
    if not headers.get("User-Agent"):
        return 403, {"message": "Request forbidden by administrative rules"}
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 86400))
    if path.startswith("/repos/ixphat/homelab-iac/actions/workflows/security.yml/runs?"):
        run_ = {"id": RUN_ID, "created_at": started, "status": "completed", "conclusion": "success", "head_sha": "0" * 40}
        return 200, {"total_count": 1, "workflow_runs": [run_]}
    if path.startswith(f"/repos/ixphat/homelab-iac/actions/runs/{RUN_ID}/jobs?"):
        ended = "failure" if mode == "allfailed" else "success"
        steps = [{"name": "Overdue roadmap items", "conclusion": ended}]
        jobs = [{"run_id": RUN_ID, "name": n, "conclusion": ended, "steps": steps} for n in ("image-scan", "gitleaks", "policy", "ansible-lint")]
        return 200, {"total_count": len(jobs), "jobs": jobs}
    if path == "/repos/ixphat/homelab-iac/contents/docs/roadmap.md" and "raw" in headers.get("Accept", ""):
        return 200, roadmap(mode)
    return 404, {"message": "Not Found"}


class World(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def body(self):
        if "chunked" not in self.headers.get("Transfer-Encoding", ""):
            return self.rfile.read(int(self.headers.get("Content-Length") or 0))
        data = b""
        while size := int(self.rfile.readline().split(b";")[0], 16):
            data += self.rfile.read(size)
            self.rfile.readline()
        return data

    def answer(self):
        mode = MODE.read_text()
        host = "prometheus" if self.server.server_port == 9090 else self.headers.get("Host", "")
        note = {"host": host, "path": self.path, "method": self.command, "came": time.time()}
        body = self.body()
        if host == "prometheus":
            url = urllib.parse.urlsplit(self.path)
            status, out = (503, "down") if mode == "down" else prometheus(mode, urllib.parse.parse_qs(url.query).get("query", [""])[0])
        elif host == "api.github.com":
            status, out = github(mode, self.path, self.headers)
        elif host == "discord.com":
            head = f"Content-Type: {self.headers.get('Content-Type')}\r\n\r\n".encode()
            message = email.parser.BytesParser(policy=email.policy.default).parsebytes(head + body)
            for part in message.iter_parts() if message.is_multipart() else []:
                text = part.get_payload(decode=True).decode()
                if part.get_param("name", header="Content-Disposition") == "payload_json":
                    note["payload"] = json.loads(text)
                else:
                    note["file"], note["filename"] = text, part.get_filename()
            status, out = (404, {"message": "Unknown Webhook"}) if mode == "nodiscord" else (200, {"id": "1"})
            time.sleep(2)
        else:
            status, out = 200, "OK"
        with LOG.open("a") as log:
            log.write(json.dumps({**note, "status": status, "answered": time.time()}) + "\n")
        data = (out if isinstance(out, str) else json.dumps(out)).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8" if isinstance(out, str) else "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_HEAD = answer


def world():
    plain = http.server.ThreadingHTTPServer(("0.0.0.0", 9090), World)
    secure = http.server.ThreadingHTTPServer(("0.0.0.0", 443), World)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(WORK / "world.pem", WORK / "world.key")
    secure.socket = tls.wrap_socket(secure.socket, server_side=True)
    threading.Thread(target=plain.serve_forever, daemon=True).start()
    secure.serve_forever()


def network():
    run("ip", "netns", "add", "world")
    run("ip", "link", "add", "n8n0", "type", "veth", "peer", "name", "world0", "netns", "world")
    run("ip", "addr", "add", "192.168.1.25/24", "dev", "n8n0")
    run("ip", "link", "set", "n8n0", "up")
    for address in ALL:
        run("ip", "-n", "world", "addr", "add", address, "dev", "world0")
    run("ip", "-n", "world", "link", "set", "lo", "up")
    run("ip", "-n", "world", "link", "set", "world0", "up")
    for ip in OUTSIDE.values():
        run("ip", "route", "add", f"{ip}/32", "dev", "n8n0")


def certificates():
    names = ",".join(f"DNS:{name}" for name in OUTSIDE)
    run("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=e2e", "-addext", f"subjectAltName={names}",
        "-keyout", str(WORK / "world.key"), "-out", str(WORK / "world.pem"))


def firewall():
    """VM 125's rendered rules; only traffic of other users of this CI machine passes by."""
    run("ansible-playbook", "-i", "localhost,", "roles/firewall/tests/render.yml", cwd=ANSIBLE)
    rules = Path("/tmp/nftables-render/n8n.conf").read_text()
    for user in ("alloy", "systemd-timesync"):
        if run("id", user, ok=False).returncode:
            run("useradd", "--system", user)
    run("nft", "-c", "-f", "/tmp/nftables-render/n8n.conf")
    for old, new in (("hook input priority 0; policy drop;", "hook input priority 0; policy accept;"),
                     ("hook output priority 0; policy drop;", f"hook output priority 0; policy drop;\n    meta skuid != {UID} accept")):
        check(rules.count(old) == 1, f"the rules have one '{old}'")
        rules = rules.replace(old, new)
    (WORK / "n8n.conf").write_text(rules)
    run("nft", "-f", str(WORK / "n8n.conf"))


def play(*extra):
    out = run("ansible-playbook", "-i", "localhost,", "roles/n8n/tests/e2e.yml", *extra, cwd=ANSIBLE, timeout=900).stdout
    changed = int(re.search(r"^n8n +: .*changed=(\d+)", out, re.M)[1])
    return out, changed


def n8n(*args, ok=True):
    # ADR-015: the running n8n holds the port of its task runner, so a second process needs another one
    return run("docker", "exec", "-e", "N8N_RUNNERS_BROKER_PORT=5690", "n8n", "n8n", *args, ok=ok)


def seen(host):
    return [r for r in map(json.loads, LOG.read_text().splitlines()) if r["host"] == host]


def execute(mode):
    """The next run that n8n starts by itself, with the stand-ins in this mode."""
    while time.time() - LOG.stat().st_mtime < 9:
        time.sleep(1)
    MODE.write_text(mode)
    LOG.write_text("")
    for _ in range(100):
        time.sleep(1)
        if seen("hc-ping.com") or len(seen("discord.com")) == 3:
            break
    time.sleep(3)
    messages, pings = seen("discord.com"), seen("hc-ping.com")
    if not messages:
        print(f"{mode}: {LOG.read_text()[-3000:]}\n{run('docker', 'logs', '--tail', '30', 'n8n').stdout[-3000:]}", flush=True)
    return messages, pings


def report(mode, counts, states):
    """One run of the workflow: the message, every row of the file, and the ping only after Discord took the message."""
    messages, pings = execute(mode)
    check(len(messages) == 1 and "file" in messages[0], f"{mode}: one message with a file")
    if len(messages) != 1 or "file" not in messages[0]:
        return
    got, embed = messages[0], messages[0]["payload"]["embeds"][0]
    text, lines = embed["description"], embed["description"].split("\n")
    print(f"--- Discord gets\n{embed['title']}\n{text}\n--- {got['filename']}\n{got['file']}\n---", flush=True)
    rows = [line[2:-2].split(" | ") for line in got["file"].split("\n") if re.match(r"\| (failed|no data|off on purpose|passed) \|", line)]
    check(embed["title"].startswith("Weekly control report"), f"{mode}: the title, not marked as a test")
    check(re.fullmatch(r"report-\d{4}-\d\d-\d\d\.md", got["filename"]) is not None, f"{mode}: the file has its name: {got['filename']}")
    check(lines[0] == counts, f"{mode}: the first line is '{counts}': {lines[0]}")
    check([row[0] for row in rows] == states, f"{mode}: the file has {len(states)} rows in the right states")
    check(all(len(row) == 7 and all(row) for row in rows), f"{mode}: no row has an empty field")
    shown = [line for line in lines if re.match(r"(❌|⚠️|⏸️) \*\*", line)]
    hidden = int(next(iter(re.findall(r"… and (\d+) more: ", text)), 0))
    check(len(shown) + hidden == sum(state != "passed" for state in states), f"{mode}: every row that did not pass is shown or counted")
    check(any(line.startswith("✅") and " passed: " in line for line in lines) == ("passed" in states), f"{mode}: one line for what passed")
    due = text.split("\n**Due soon**\n")[-1]
    check("First thing (B-901)" in due and "Second thing (B-902)" in due and "B-903" not in due, f"{mode}: both dates of one day are there, a start date is not")
    linked = [row[5].count("](https://") for row in rows]
    check(linked == [int(state in ("failed", "no data")) for state in states], f"{mode}: one link for each row that failed or has no data")
    check(text.split("\n**Due soon**\n")[0].count("](https://") == sum(line[0] != "⏸" for line in shown), f"{mode}: and in Discord for each one shown")
    check(len(text) <= 4096 and len(text) + len(embed["title"]) <= 6000, f"{mode}: inside Discord's limit ({len(text)} characters)")
    check([p["path"] for p in pings] == [PING] and pings[0]["came"] >= got["answered"], f"{mode}: one ping, after Discord took the message")
    return text


def database(query):
    db = sqlite3.connect(f"file:{DATA}/.n8n/database.sqlite?mode=ro", uri=True, timeout=30)
    try:
        return db.execute(query).fetchall()
    finally:
        db.close()


def inside():
    return [database(query) for query in (
        "SELECT id, name, active, nodes, connections, settings, pinData, versionId = activeVersionId FROM workflow_entity ORDER BY id",
        "SELECT id, name, type FROM credentials_entity ORDER BY id",
        'SELECT id, email FROM "user" ORDER BY id')]


def web(path, data=None, cookie=""):
    request = urllib.request.Request(f"http://192.168.1.25:5678{path}", json.dumps(data).encode() if data else None,
                                     {"Content-Type": "application/json", "Cookie": cookie, "browser-id": "e2e"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return answer.status, json.loads(answer.read() or b"null"), (answer.headers.get("Set-Cookie") or "").split(";")[0]
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()[:300], ""


def login():
    status, _, cookie = web("/rest/login", {"emailOrLdapLoginId": ACCOUNT["email"], "password": ACCOUNT["password"]})
    return cookie if status == 200 else ""


def active():
    status, answer, _ = web(f"/rest/workflows/{WORKFLOW}", cookie=login())
    data = answer.get("data", {}) if status == 200 else {}
    return bool(data.get("activeVersionId")) and data["activeVersionId"] == data.get("versionId")


def restart():
    run("docker", "restart", "n8n")
    for _ in range(60):
        if run("docker", "inspect", "-f", "{{.State.Health.Status}}", "n8n").stdout.strip() == "healthy":
            return
        time.sleep(2)
    sys.exit("::error::n8n: not healthy after a restart")


def memory(when):
    number = run("docker", "inspect", "-f", "{{.Id}}", "n8n").stdout.strip()
    group = Path(f"/sys/fs/cgroup/system.slice/docker-{number}.scope")
    stat = dict(line.split() for line in (group / "memory.stat").read_text().splitlines())
    now, peak = (int((group / name).read_text()) for name in ("memory.current", "memory.peak"))
    print(f"MEASURED memory {when}: {now >> 20} MiB now, {peak >> 20} MiB peak, {int(stat['anon']) >> 20} MiB without file cache", flush=True)


def disk(when, *paths):
    sizes = [f"{path} {int(run('du', '-sxm', path).stdout.split()[0])} MiB" for path in paths if Path(path).exists()]
    print(f"MEASURED disk {when}: {', '.join(sizes)}", flush=True)


def reaches(url):
    r = run("docker", "exec", "n8n", "node", "-e",
            "fetch(process.argv[1],{signal:AbortSignal.timeout(4000)}).then(()=>console.log('yes'),(e)=>console.log(e.cause?.code??e.name))", url, ok=False)
    return r.stdout.strip()


def forbidden_node(kind, parameters):
    flow = {"id": "forbiddenNode001", "name": "forbidden", "active": False, "settings": {}, "connections": {
        "start": {"main": [[{"node": "bad", "type": "main", "index": 0}]]}}, "nodes": [
        {"id": "1", "name": "start", "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.2, "position": [0, 0], "parameters": {}},
        {"id": "2", "name": "bad", "type": kind, "typeVersion": 1, "position": [200, 0], "parameters": parameters}]}
    give(flow, "forbidden.json")
    n8n("import:workflow", "--input=/data/forbidden.json", ok=False)
    status, answer, _ = press("forbiddenNode001", "start")
    time.sleep(3)
    ran = database("SELECT e.status, d.data FROM execution_entity e JOIN execution_data d ON d.executionId = e.id WHERE e.workflowId = 'forbiddenNode001'")
    text = json.dumps(answer) + "".join(data for _, data in ran)
    check("PWNED" not in text and ran == [] and status == 400 and f"Unrecognized node type: {kind}" in text,
          f"n8n cannot run {kind}: {status}, {[state for state, _ in ran]}, {re.findall(r'(?i)unrecognized node[^,]{0,80}|unknown node[^,]{0,80}', text)[:1]}")


def press(workflow, trigger):
    """The button "Execute workflow" of the web page."""
    return web(f"/rest/workflows/{workflow}/run", {"triggerToStartFrom": {"name": trigger}}, login())


def nodes_loaded():
    request = urllib.request.Request("http://192.168.1.25:5678/types/nodes.json", None, {"Cookie": login(), "browser-id": "e2e"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return sorted({node["name"] for node in json.load(answer)})


def give(flow, name):
    path = DATA / name
    path.write_text(json.dumps(flow))
    os.chown(path, UID, UID)


def main():
    if os.geteuid() or os.environ.get("GITHUB_ACTIONS") != "true" or DATA.exists():
        sys.exit("only as root on a throwaway CI machine")
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(mode=0o700)
    MODE.write_text("normal")
    LOG.write_text("")
    run("ansible-playbook", "-i", "localhost,", "roles/n8n/tests/render.yml", cwd=ANSIBLE)
    wanted = json.loads(Path("/tmp/n8n-render/workflow.json").read_text())
    global WORKFLOW
    WORKFLOW = wanted["id"]
    settings = next(n for n in wanted["nodes"] if n["name"] == "Settings")["parameters"]["jsonOutput"]
    (WORK / "settings.json").write_text(settings)
    network()
    certificates()
    firewall()
    there = subprocess.Popen(["ip", "netns", "exec", "world", sys.executable, __file__, "--world"])
    try:
        test(json.loads(settings), wanted)
    finally:
        there.terminate()
        print(run("docker", "logs", "--tail", "40", "n8n", ok=False).stdout[-5000:])


def test(settings, wanted):
    Path("/opt/n8n").mkdir(mode=0o755)
    shutil.copy(WORK / "world.pem", "/opt/n8n/e2e-ca.pem")
    os.chmod("/opt/n8n/e2e-ca.pem", 0o644)
    # ADR-015: Compose reads this next to the role's own file; only the addresses and the trust of the stand-ins differ from VM 125
    Path("/opt/n8n/compose.override.yml").write_text(json.dumps({"services": {"n8n": {
        "environment": {"NODE_EXTRA_CA_CERTS": "/e2e-ca.pem"}, "volumes": ["./e2e-ca.pem:/e2e-ca.pem:ro"],
        "extra_hosts": [f"{name}:{ip}" for name, ip in OUTSIDE.items()]}}}))

    disk("before the image", *STORES)
    out, _ = play()
    disk("with the image", *STORES, "/opt/n8n")
    check("n8n: changed: never brought in" in out, "one run brings the workflow in, without an account")
    check("no account yet" in out, "the run says that the account is still missing")
    status, answer, _ = web("/rest/owner/setup", ACCOUNT)
    check(status == 200, f"the owner account can be made ({status} {answer if status != 200 else ''})")
    check(login() != "" and active(), "it can log in, and sees the workflow active after the role's restart")
    before = inside()
    out, changed = play()
    check(changed == 0 and inside() == before, f"a second run changes nothing (changed={changed})")
    check("1 account without 2FA" in out and "no account yet" not in out, "the run sees the account and that 2FA is missing")
    Path("/opt/n8n/state.json").unlink()
    play()
    check(inside() == before, "a forced second import leaves the same workflow, credential and account, and no copies")
    check(login() != "" and active(), "the account still logs in and the workflow is active")
    drift = run("/usr/local/sbin/n8n-workflow", "check").stdout
    check("drift" not in drift and "n8n: done" in drift, "the health check finds no difference")
    time.sleep(60)
    memory("at rest, a minute after a start")

    loaded, wanted_nodes = nodes_loaded(), {node["type"] for node in wanted["nodes"]}
    check(wanted_nodes <= set(loaded) and {re.sub("(Hitl)?Tool$", "", name) for name in loaded} == wanted_nodes, f"n8n has only the five kinds of node: {loaded}")

    LOG.write_text("")
    status, answer, _ = press(WORKFLOW, wanted["nodes"][0]["name"])
    for _ in range(40):
        if seen("hc-ping.com"):
            break
        time.sleep(1)
    titles = [message["payload"]["embeds"][0]["title"] for message in seen("discord.com")]
    check(len(titles) == 1 and titles[0].startswith("TEST, not the weekly run"), f"a run by hand is marked as a test: {status} {titles or answer}")
    check([ping["path"] for ping in seen("hc-ping.com")] == [PING + "/log"], "and does not count as the weekly one at healthchecks.io")

    # ADR-015 #5: an edit as in the web page: every 30 seconds, so the reports below come from n8n's own schedule
    edited = json.loads(json.dumps(wanted))
    edited["nodes"][0]["parameters"]["rule"]["interval"][0] = {"field": "seconds", "secondsInterval": 30}
    edited["pinData"] = {"CI run": [{"json": {}}]}
    give(edited, "edited.json")
    n8n("import:workflow", "--input=/data/edited.json")
    n8n("publish:workflow", f"--id={WORKFLOW}")
    memory("server and one command at once, as during an Ansible run")
    restart()

    checks, ci = len(settings["checks"]), len(settings["ci"])
    total = checks + 1 + ci
    report("normal", f"❌ 0 failed · ⚠️ 0 no data · ✅ {total} passed", ["passed"] * total)
    row = "**Backups** · CIS 11.2 · NIST PR.DS-11 · ISO 8.13\n"
    text = report("failed", f"❌ 1 failed · ⚠️ 0 no data · ✅ {total - 1} passed", ["failed"] + ["passed"] * (total - 1))
    check(f"\n❌ {row}Last result: failed, " in (text or ""), "a failed check has its row with its numbers")
    text = report("old", f"❌ 0 failed · ⚠️ 1 no data · ✅ {total - 1} passed", ["no data"] + ["passed"] * (total - 1))
    check(f"\n⚠️ {row}No fresh result: " in (text or ""), "a result that is too old is no data")
    text = report("off", f"❌ 0 failed · ⚠️ 0 no data · ⏸️ 1 off on purpose · ✅ {total - 1} passed", ["off on purpose"] + ["passed"] * (total - 1))
    check(f"\n⏸️ {row}Switched off on purpose." in (text or ""), "a check that is off on purpose has its row")
    text = report("overdue", f"❌ 1 failed · ⚠️ 0 no data · ✅ {total - 1} passed", ["failed"] + ["passed"] * (total - 1))
    check("The list in this report: 1 overdue. The Monday check on GitHub: Passed" in (text or "") and "‼️ **Overdue since " in (text or ""),
          "an overdue item fails the due dates, although the Monday check passed")
    text = report("down", f"❌ 0 failed · ⚠️ {checks + 1} no data · ✅ {ci} passed", ["no data"] * (checks + 1) + ["passed"] * ci)
    check("Prometheus did not answer" in (text or "") or "the reasons are in the file" in (text or ""), "without Prometheus the checks say no data")
    report("allfailed", f"❌ {total} failed · ⚠️ 0 no data · ✅ 0 passed", ["failed"] * total)
    memory("after seven reports")

    messages, pings = execute("nodiscord")
    check(len(messages) == 3 and not pings, f"when Discord refuses, n8n tries {len(messages)} times and healthchecks.io gets no ping")

    check(reaches("http://192.168.1.16:9090/") == "yes", "n8n reaches Prometheus")
    for url in ("http://192.168.1.20:9090/", "https://192.168.1.16/", "https://1.1.1.1/", "http://140.82.112.10:9090/"):
        check(reaches(url) == "TimeoutError", f"n8n does not reach {url}: {reaches(url)}")
    check(run("curl", "-s", "-m", "5", "http://192.168.1.20:9090/", ok=False).returncode == 0, "that address does answer another user")

    forbidden_node("n8n-nodes-base.code", {"jsCode": "return [{json:{x:'PWN'+'ED'}}]"})
    forbidden_node("n8n-nodes-base.executeCommand", {"command": "echo PWN''ED"})
    forbidden_node("n8n-nodes-base.ssh", {})
    forbidden_node("n8n-nodes-base.readWriteFile", {})
    forbidden_node("@n8n/n8n-nodes-langchain.agent", {})

    drift = run("/usr/local/sbin/n8n-workflow", "check").stdout
    check("drift: somebody changed the workflow" in drift, "the check sees an edit in the web page")
    check("a workflow that is not in the repo" in drift, "and a workflow that is not in the repo")
    out, _ = play()
    check("n8n: changed: somebody changed the workflow" in out, "the next run says so")
    drift = run("/usr/local/sbin/n8n-workflow", "check").stdout
    check("drift" not in drift, "after it nothing differs, the saved test data is gone too")
    LOG.write_text("")
    time.sleep(75)
    check(not seen("discord.com"), "and puts our own time back: no report in the next minute")

    logs = run("docker", "logs", "n8n")
    base = b"".join(p.read_bytes() for p in (DATA / ".n8n").glob("database.sqlite*"))
    check(base != b"" and b"api/webhooks" not in base and "api/webhooks" not in logs.stdout + logs.stderr, "the webhook is in the database only encrypted, and in no log")
    runs, size = database("SELECT count(*), sum(length(data)) FROM execution_data")[0]
    print(f"MEASURED history: {runs} runs, {(size or 0) >> 10} KiB of data")
    disk("at the end", "/opt/n8n", *STORES)


if __name__ == "__main__":
    if sys.argv[1:] == ["--world"]:
        world()
    main()
    sys.exit(fail)
