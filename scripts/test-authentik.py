#!/usr/bin/env python3
"""ADR-033: the real authentik role with real containers, a software passkey, our Grafana and our Loki alert rules.

CI only: it installs into /opt/authentik and changes the firewall of the machine, so it needs a throwaway one and root.
"""
import base64
import hashlib
import http.client
import http.cookies
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
ANSIBLE = REPO / "ansible"
WORK = Path("/tmp/authentik-e2e")
IAM, GRAFANA, VM = "iam.ixphat.xyz", "grafana.ixphat.xyz", "10.99.0.1"
SETUP = "homelab-passkey-setup"
# ADR-033 #5: the exercise is this one step, so both versions stay here after the update
FIRST = "docker.io/authentik/server:2026.11.0@sha256:2621c13c611ef730d1c8bbc807bd4d7e2e786738347352f1c9cc05dcbd005398"
NEXT = "docker.io/authentik/server:2026.11.1@sha256:14657b22a2a406c7f33bf4884c6bef5ae69ac328fd9e8df183adccd9b28f1c9d"
fail, LINKS = 0, []


def say(text):
    """ADR-033: the log is public; no secret, link or login code of this run goes into it."""
    folder = WORK / "secrets"
    for secret in [p.read_text().strip() for p in folder.iterdir()] if folder.is_dir() else []:
        text = text.replace(secret, "<secret>")
    for token in LINKS:
        text = text.replace(token, "<gone>")
    text = re.sub(r"((?:flow_token|code|state|token|key|session)(?:=|%3D)|use-token/)[\w.%~-]+", r"\1<gone>", text)
    print(text, flush=True)


def stop(text):
    say(text)
    sys.exit(1)


def check(ok, text):
    global fail
    say(("ok: " if ok else "::error::authentik: ") + text)
    fail |= not ok


def run(*args, ok=True, stdin=None, timeout=900):
    r = subprocess.run(args, capture_output=True, text=True, input=stdin, timeout=timeout)
    if ok and r.returncode:
        stop(f"::error::{' '.join(args)[:200]}: exit {r.returncode}\n{r.stdout[-6000:]}\n{r.stderr[-3000:]}")
    return r.stdout + (r.stderr if not ok else "")


def sql(query):
    return run("docker", "exec", "authentik-postgres", "psql", "-U", "authentik", "-d", "authentik", "-v", "ON_ERROR_STOP=1", "-Atc", query).strip()


def play(step, image):
    say(f"::group::playbook {step} {image.split('@')[0]}")
    out = run("ansible-playbook", "-i", "localhost,", "roles/authentik/tests/e2e.yml", "-e", f"e2e_step={step}", "-e", f"authentik_image={image}", timeout=1500)
    say(out[-5000:] + "\n::endgroup::")
    return out, int(re.search(r"^authentik +: .*changed=(\d+)", out, re.M)[1])


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class FromNamespace(http.client.HTTPConnection):
    """The connection leaves from another machine of the test network, so it passes DOCKER-USER as a real one does."""

    def __init__(self, host, port, netns, timeout=60):
        super().__init__(host, port, timeout=timeout)
        self.netns = netns

    def connect(self):
        with open("/proc/self/ns/net") as home, open(f"/run/netns/{self.netns}") as there:
            os.setns(there.fileno())
            try:
                super().connect()
            finally:
                os.setns(home.fileno())


class Browser:
    def __init__(self, ip="192.168.1.57"):
        self.ip, self.jar = ip, {}

    def raw(self, method, url, body=None, headers=None):
        parts = urllib.parse.urlsplit(url)
        jar = self.jar.setdefault(parts.hostname, {})
        conn = FromNamespace(VM, 9000 if parts.hostname == IAM else 3000, "caddy")
        head = {"Host": parts.hostname, "X-Forwarded-Proto": "https", "X-Forwarded-Host": parts.hostname, "X-Forwarded-For": self.ip, "Accept": "*/*",
                "Origin": f"https://{parts.hostname}", "Referer": f"https://{parts.hostname}/", "User-Agent": "test", **(headers or {})}
        if jar:
            head["Cookie"] = "; ".join(f"{k}={v}" for k, v in jar.items())
        if "authentik_csrf" in jar:
            head["X-authentik-CSRF"] = jar["authentik_csrf"]
        if body is not None:
            body, head["Content-Type"] = json.dumps(body), "application/json"
        conn.request(method, (parts.path or "/") + (f"?{parts.query}" if parts.query else ""), body, head)
        r = conn.getresponse()
        text = r.read().decode(errors="replace")
        for line in r.headers.get_all("Set-Cookie") or []:
            for name, morsel in http.cookies.SimpleCookie(line).items():
                if morsel["max-age"] == "0" or not morsel.value:
                    jar.pop(name, None)
                else:
                    jar[name] = morsel.value
        conn.close()
        return r.status, r.headers.get("Location"), text

    def api(self, method, path, body=None):
        status, _, text = self.raw(method, f"https://{IAM}/api/v3/{path}", body)
        return status, json.loads(text) if text.startswith(("{", "[")) else text

    def step(self, slug, query, answer=None):
        """One step of a login page; an answer is followed by the next question."""
        url = f"https://{IAM}/api/v3/flows/executor/{slug}/?{urllib.parse.urlencode({'query': query})}"
        status, to, text = self.raw("POST" if answer else "GET", url, answer)
        while status in (301, 302):
            status, to, text = self.raw("GET", urllib.parse.urljoin(url, to))
        page = json.loads(text) if text.startswith("{") else {"text": text[:300]}
        return {"component": f"HTTP {status}", **page}

    def go(self, url, key=None, name=None, wrong=False):
        """Follows links and login pages; gives where it ended and what the page says."""
        for _ in range(25):
            parts = urllib.parse.urlsplit(url)
            page = re.fullmatch(r"/if/flow/([\w-]+)/", parts.path)
            if parts.hostname != IAM or not page:
                status, to, text = self.raw("GET", url)
                if status not in (301, 302, 303, 307):
                    return url, {"status": status, "text": text}
                url = urllib.parse.urljoin(url, to)
                continue
            slug, query = page[1], parts.query
            ask = self.step(slug, query)
            for _ in range(6):
                kind = ask["component"]
                if kind == "ak-stage-identification" and name:
                    ask = self.step(slug, query, {"component": kind, "uid_field": name})
                elif kind == "ak-stage-identification" and key:
                    ask = self.step(slug, query, {"component": kind, "passkey": key.sign(ask["passkey_challenge"], wrong)})
                elif kind == "ak-stage-authenticator-validate" and key and ask["device_challenges"]:
                    ask = self.step(slug, query, {"component": kind, "webauthn": key.sign(ask["device_challenges"][0]["challenge"], wrong)})
                elif kind == "ak-stage-authenticator-webauthn" and key:
                    ask = self.step(slug, query, {"component": kind, "response": key.make(ask["registration"])})
                else:
                    break
                if ask.get("response_errors"):
                    break
            if ask["component"] != "xak-flow-redirect":
                return url, ask
            url = urllib.parse.urljoin(url, ask["to"])
        return url, {"component": "too many steps"}

    def inside(self):
        status, me = self.api("GET", "core/users/me/")
        return me["user"]["username"] if status == 200 else None


def cbor(x):
    def head(kind, n):
        return bytes([kind << 5 | n]) if n < 24 else bytes([kind << 5 | 24, n]) if n < 256 else bytes([kind << 5 | 25]) + n.to_bytes(2, "big")
    if isinstance(x, int):
        return head(0, x) if x >= 0 else head(1, -1 - x)
    if isinstance(x, bytes):
        return head(2, len(x)) + x
    if isinstance(x, str):
        return head(3, len(x)) + x.encode()
    return head(5, len(x)) + b"".join(cbor(k) + cbor(v) for k, v in x.items())


class Passkey:
    """A passkey in software: ES256, kept on the device, person verified."""

    def __init__(self):
        self.id, self.pem, self.user = os.urandom(16), WORK / f"{os.urandom(6).hex()}.pem", b""
        run("openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(self.pem))

    def client(self, kind, challenge):
        return json.dumps({"type": f"webauthn.{kind}", "challenge": challenge, "origin": f"https://{IAM}", "crossOrigin": False}).encode()

    def make(self, options):
        der = subprocess.run(["openssl", "ec", "-in", str(self.pem), "-pubout", "-outform", "DER"], capture_output=True, check=True).stdout
        x, y = der[-64:-32], der[-32:]
        self.user = unb64(options["user"]["id"])
        cose = cbor({1: 2, 3: -7, -1: 1, -2: x, -3: y})
        auth = hashlib.sha256(options["rp"]["id"].encode()).digest() + b"\x45" + bytes(4) + bytes(16) + len(self.id).to_bytes(2, "big") + self.id + cose
        return {"id": b64(self.id), "rawId": b64(self.id), "type": "public-key", "registrationClientExtensions": "{}",
                "response": {"clientDataJSON": b64(self.client("create", options["challenge"])), "attestationObject": b64(cbor({"fmt": "none", "attStmt": {}, "authData": auth}))}}

    def sign(self, options, wrong=False):
        client = self.client("get", options["challenge"])
        auth = hashlib.sha256(options["rpId"].encode()).digest() + b"\x05" + bytes(4)
        signed = auth + hashlib.sha256(client).digest() + (b"x" if wrong else b"")
        proof = subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(self.pem)], input=signed, capture_output=True, check=True).stdout
        return {"id": b64(self.id), "rawId": b64(self.id), "type": "public-key", "assertionClientExtensions": "{}",
                "response": {"clientDataJSON": b64(client), "authenticatorData": b64(auth), "signature": b64(proof), "userHandle": b64(self.user)}}


# ADR-033 #12: every step gets its own tenant in Loki, so its lines are alone

class Alerts:
    def __init__(self, version):
        run("ansible-playbook", "-i", "localhost,", "roles/monitoring/tests/loki-rules.yml", "-e", f"loki_rules_out={WORK}/rules.yml",
            "-e", f"logs_missing_out={WORK}/a.yml", "-e", f"security_update_out={WORK}/b.yml", "-e", f"trap_out={WORK}/c.yml")
        groups = yaml.safe_load((WORK / "rules.yml").read_text())["groups"]
        self.rules = {r["alert"]: r["expr"] for g in groups for r in g["rules"] if r["alert"].startswith("Authentik")}
        run("docker", "run", "-d", "--name", "loki", "--network", "host", f"docker.io/grafana/loki:{version}", "-config.file=/etc/loki/local-config.yaml", "-auth.enabled=true")
        self.since = time.time()

    def ask(self, tenant, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", 3100, timeout=30)
        conn.request(method, path, json.dumps(body) if body else None, {"X-Scope-OrgID": tenant, "Content-Type": "application/json"})
        r = conn.getresponse()
        return r.status, r.read().decode()

    def ready(self):
        for _ in range(60):
            try:
                if self.ask("x", "GET", "/ready")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(2)
        stop("::error::Loki did not start")

    def push(self, tenant, unit, lines):
        """Same labels as Alloy gives them on VM 123."""
        now = time.time_ns()
        values = [[str(now - (len(lines) - i) * 1000), line] for i, line in enumerate(lines)]
        status, text = self.ask(tenant, "POST", "/loki/api/v1/push", {"streams": [{"stream": {"host": "authentik", "identifier": unit}, "values": values}]})
        if status != 204:
            stop(f"::error::Loki push: {status} {text}")

    def after(self, step, unit="authentik-server", lines=None):
        """The alerts that the log lines since the last step give, as {alert: [labels]}."""
        time.sleep(3)
        if lines is None:
            begin, self.since = self.since, time.time()
            lines = run("docker", "logs", "--since", f"{begin:.3f}", unit, ok=False).splitlines()
        tenant = re.sub(r"\W", "-", step)
        lines = [line for line in lines if line.strip()]
        events = []
        for line in lines:
            if '"Created Event"' in line:
                e = json.loads(line)
                events.append(f"{e.get('action')} {e.get('context', {}).get('model', {}).get('model_name', '')}".strip())
        say(f"   events in '{step}': {events}")
        if not lines:
            return {}
        self.push(tenant, unit, lines)
        out = {}
        for name, expr in self.rules.items():
            if name == "AuthentikNightMissing":
                continue
            status, text = self.ask(tenant, "GET", "/loki/api/v1/query?" + urllib.parse.urlencode({"query": expr, "time": str(time.time_ns())}))
            if status != 200:
                stop(f"::error::{name}: {text}")
            if found := [r["metric"] for r in json.loads(text)["data"]["result"]]:
                out[name] = found
        say(f"   alerts: {json.dumps(out)}")
        return out


def network():
    run("ip", "link", "add", "lan0", "type", "bridge")
    run("ip", "addr", "add", f"{VM}/24", "dev", "lan0")
    run("ip", "link", "set", "lan0", "up")
    for name, ip in (("caddy", "10.99.0.2"), ("stranger", "10.99.0.3")):
        run("ip", "netns", "add", name)
        run("ip", "link", "add", f"v-{name}", "type", "veth", "peer", "name", "eth0", "netns", name)
        run("ip", "link", "set", f"v-{name}", "master", "lan0", "up")
        run("ip", "-n", name, "addr", "add", f"{ip}/24", "dev", "eth0")
        run("ip", "-n", name, "link", "set", "eth0", "up")
        run("ip", "-n", name, "route", "add", "default", "via", VM)


def reach(netns, port=9000):
    conn = FromNamespace(VM, port, netns, timeout=5)
    try:
        conn.request("GET", "/-/health/live/", headers={"Host": IAM})
        return conn.getresponse().status
    except OSError as e:
        return type(e).__name__


def grafana_users():
    """Grafana's own list, read with the break-glass admin."""
    conn = http.client.HTTPConnection(VM, 3000, timeout=30)
    password = (WORK / "secrets/grafana").read_text().strip()
    conn.request("GET", "/api/org/users", headers={"Authorization": "Basic " + base64.b64encode(f"admin:{password}".encode()).decode()})
    r = conn.getresponse()
    text = r.read().decode()
    if r.status != 200:
        stop(f"::error::Grafana's admin login: {r.status} {text}")
    return {u["login"]: u["role"] for u in json.loads(text)}


def grafana_new_user(login):
    conn = http.client.HTTPConnection(VM, 3000, timeout=30)
    password = (WORK / "secrets/grafana").read_text().strip()
    conn.request("POST", "/api/admin/users", json.dumps({"login": login, "email": login, "name": login, "password": os.urandom(16).hex()}),
                 {"Authorization": "Basic " + base64.b64encode(f"admin:{password}".encode()).decode(), "Content-Type": "application/json"})
    if conn.getresponse().status != 200:
        stop("::error::Grafana did not make the test user")


def in_grafana(browser):
    status, _, text = browser.raw("GET", f"https://{GRAFANA}/api/user")
    return json.loads(text)["login"] if status == 200 else None


def open_grafana(key, browser=None):
    browser = browser or Browser()
    _, page = browser.go(f"https://{GRAFANA}/login/generic_oauth", key)
    return browser, in_grafana(browser), page


def link_for(admin, pk):
    status, answer = admin.api("POST", f"core/users/{pk}/recovery/", {"token_duration": "minutes=30"})
    if status != 200:
        stop(f"::error::no recovery link: {status} {answer}")
    LINKS.append(re.search(r"flow_token=([^&]+)", answer["link"])[1])
    return answer["link"]


def owner_link():
    link = run("authentik-link").strip()
    LINKS.append(link.rstrip("/").rsplit("/", 1)[1])
    return link


def refused(browser, url, key):
    _, page = browser.go(url, key)
    return page.get("component") == "ak-stage-access-denied"


def until(ready, seconds, pause=2):
    """The seconds it took, or None."""
    begin = time.time()
    while time.time() - begin < seconds:
        if ready():
            return round(time.time() - begin)
        time.sleep(pause)
    return None


def people():
    """What a restore must bring back: people with their state and departments, passkeys, groups."""
    return (sql("""select u.username, u.name, u.is_active, (select string_agg(g.name, ',' order by g.name) from authentik_core_user_groups m
                   join authentik_core_group g on g.group_uuid = m.group_id where m.user_id = u.id) from authentik_core_user u order by 1"""),
            sql("select user_id, credential_id from authentik_stages_authenticator_webauthn_webauthndevice order by 2"),
            sql("select name, is_superuser from authentik_core_group order by 1"))


def start_as_after_a_reboot():
    """ADR-033 #4: Docker starts with an empty firewall; gives how often a stranger got in until Caddy is served."""
    run("systemctl", "stop", "docker.socket", "docker")
    for table in ("filter", "nat"):
        run("iptables", "-t", table, "-F")
        run("iptables", "-t", table, "-X")
    # ADR-033: on VM 123 nftables drops this from the start; what is left is the way that Docker opens
    run("iptables", "-A", "INPUT", "-i", "lan0", "-p", "tcp", "--dport", "9000", "-j", "DROP")
    knock = f"""import socket, sys, time
hits = tries = 0
end = time.time() + 240
while time.time() < end:
    s = socket.socket()
    s.settimeout(0.3)
    hits += s.connect_ex(('{VM}', 9000)) == 0
    tries += 1
    print(hits, tries, flush=True)
    time.sleep(0.05)"""
    out = WORK / "knock"
    with open(out, "w") as f:
        stranger = subprocess.Popen(["ip", "netns", "exec", "stranger", "python3", "-c", knock], stdout=f)
        run("systemctl", "start", "docker")
        served = until(lambda: reach("caddy") == 200, 180)
        time.sleep(3)
        stranger.kill()
        stranger.wait()
    hits, tries = map(int, out.read_text().splitlines()[-1].split())
    return hits, tries, served


def no_way_out():
    code = "import socket,sys; s=socket.socket(); s.settimeout(5); sys.exit(s.connect_ex(('10.99.0.3', 8000)) == 0)"
    listener = subprocess.Popen(["ip", "netns", "exec", "stranger", "python3", "-c", "import socket, time; s = socket.create_server(('', 8000)); time.sleep(300)"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        host = until(lambda: subprocess.run(["python3", "-c", code]).returncode == 1, 30, 1) is not None
        inside = [subprocess.run(["docker", "exec", f"authentik-{c}", "python", "-c", code]).returncode for c in ("server", "worker")]
    finally:
        listener.terminate()
    return host and inside == [0, 0], f"{host} {inside}"


class Metrics:
    """ADR-033: our Prometheus rules on the real systemd job and the real health page, without Alertmanager and Discord."""

    def __init__(self):
        run("apt-get", "update", "-q")
        run("env", "NEEDRESTART_SUSPEND=1", "apt-get", "install", "-y", "-q", "--no-install-recommends", "prometheus-node-exporter")
        tasks = yaml.safe_load((ANSIBLE / "roles/node_exporter/tasks/main.yml").read_text())
        args = next(t["vars"]["node_exporter_args"] for t in tasks if "node_exporter_args" in t.get("vars", {}))
        Path("/etc/default/prometheus-node-exporter").write_text(f'ARGS="{" ".join(args)}"\n')
        run("systemctl", "restart", "prometheus-node-exporter")
        shutil.copy(ANSIBLE / "roles/monitoring/files/rules.yml", WORK / "prom-rules.yml")
        (WORK / "blackbox.yml").write_text(yaml.safe_dump({"modules": {"http_2xx": {"prober": "http", "timeout": "5s", "http": {"preferred_ip_protocol": "ip4", "headers": {"Host": IAM}}}}}))
        site = f"https://{IAM}/-/health/live/"
        (WORK / "prometheus.yml").write_text(yaml.safe_dump({"global": {"scrape_interval": "10s", "evaluation_interval": "10s"}, "rule_files": ["/e2e/prom-rules.yml"], "scrape_configs": [
            {"job_name": "node", "static_configs": [{"targets": ["127.0.0.1:9100"], "labels": {"instance": "authentik"}}]},
            {"job_name": "blackbox", "metrics_path": "/probe", "params": {"module": ["http_2xx"], "target": [f"http://{VM}:9000/-/health/live/"]},
             "static_configs": [{"targets": ["127.0.0.1:9115"], "labels": {"instance": site}}]}]}))
        for name in ("prom-rules.yml", "blackbox.yml", "prometheus.yml"):
            (WORK / name).chmod(0o644)
        run("docker", "run", "-d", "--name", "blackbox", "--network", "host", "-v", f"{WORK}/blackbox.yml:/etc/blackbox_exporter/config.yml:ro", "docker.io/prom/blackbox-exporter:v0.26.0")
        run("docker", "run", "-d", "--name", "prometheus", "--network", "host", "--user", "0", "-v", f"{WORK}:/e2e:ro", "docker.io/prom/prometheus:v2.53.3", "--config.file=/e2e/prometheus.yml")

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", 9090, timeout=10)
        try:
            conn.request("GET", path)
            return json.loads(conn.getresponse().read())["data"]
        except (OSError, ValueError):
            return {}

    def value(self, query):
        found = self.get("/api/v1/query?" + urllib.parse.urlencode({"query": query})).get("result", [])
        return found[0]["value"][1] if found else None

    def fires(self, alert):
        return [a["labels"] for a in self.get("/api/v1/alerts").get("alerts", []) if a["state"] == "firing" and a["labels"]["alertname"] == alert]


def install():
    say("Docker " + run("docker", "version", "-f", "{{.Server.Version}}").strip())
    network()
    WORK.mkdir(mode=0o700, exist_ok=True)
    play("install", FIRST)
    created = run("docker", "inspect", "-f", "{{.Created}}", "authentik-server").strip()
    closed = run("stat", "-c", "%y", "/opt/authentik/state/settings.json").strip()
    utc = lambda text: run("date", "-u", "-d", text, "+%s.%N").strip()
    check(float(utc(created)) > float(utc(closed)), "the web server starts only after the setup page is off")
    check(reach("caddy") == 200 and reach("stranger") == "ConnectionRefusedError", f"port 9000: Caddy {reach('caddy')}, another machine at home {reach('stranger')}")
    ok, text = no_way_out()
    check(ok, f"the containers reach no other machine, the VM itself does: {text}")

    dropin = Path("/etc/systemd/system/docker.service.d/rules-first.conf")
    ours = dropin.read_text()
    dropin.unlink()
    run("systemctl", "daemon-reload")
    hits, tries, served = start_as_after_a_reboot()
    check(hits > 0 and served is not None, f"without our drop-in a stranger does get in after a reboot, so this check can see it: {hits} of {tries}")
    dropin.write_text(ours)
    run("systemctl", "daemon-reload")
    hits, tries, served = start_as_after_a_reboot()
    check(hits == 0 and tries > 20 and served is not None, f"after a reboot port 9000 is never open to a stranger: {hits} of {tries}, Caddy is served after {served} s")
    ok, text = no_way_out()
    check(ok, f"and the containers still reach no other machine: {text}")


def closed_doors():
    browser = Browser()
    url, page = browser.go(f"https://{IAM}/if/flow/initial-setup/")
    check(page.get("component") == "HTTP 404", f"no setup page: {page.get('component')}")
    status, to, _ = Browser().raw("GET", f"https://{IAM}/setup")
    check("initial-setup" not in str(to), f"/setup leads to {status} {to}")
    _, page = Browser().go(f"https://{IAM}/")
    check(page.get("component") == "ak-stage-identification" and not page["password_fields"] and page["passkey_challenge"], f"the first page is our login without a password: {page.get('component')}")
    slugs = set(sql("select slug from authentik_flows_flow").split())
    check(not slugs & {"default-authentication-flow", "default-password-change", "initial-setup"}, f"flows: {sorted(slugs)}")
    check(sql("select count(*) from authentik_stages_password_passwordstage") == "0", "no password stage exists")


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.geteuid():
        sys.exit("only as root on a CI machine: it installs into /opt and changes the firewall")
    install()
    defaults = yaml.safe_load((ANSIBLE / "roles/monitoring/defaults/main.yml").read_text())
    check(yaml.safe_load((ANSIBLE / "roles/authentik/defaults/main.yml").read_text())["authentik_image"] in (FIRST, NEXT), "the pinned version is one this test runs")
    alerts = Alerts(defaults["monitoring_loki_version"])
    run("docker", "run", "-d", "--name", "grafana", "--network", "host", "--env-file", str(WORK / "grafana.env"), f"docker.io/grafana/grafana:{defaults['monitoring_grafana_version']}")
    metrics = Metrics()
    closed_doors()
    alerts.ready()
    alloy = yaml.safe_load((ANSIBLE / "roles/alloy/defaults/main.yml").read_text())["alloy_version"].split("-")[0]
    run("docker", "run", "-d", "--name", "alloy", "--network", "host", "--user", "0", "-v", "/var/log/journal:/var/log/journal:ro", "-v", "/run/log/journal:/run/log/journal:ro",
        "-v", "/etc/machine-id:/etc/machine-id:ro", "-v", f"{WORK}/config.alloy:/etc/alloy/config.alloy:ro", f"docker.io/grafana/alloy:v{alloy}", "run", "--storage.path=/tmp/alloy", "/etc/alloy/config.alloy")

    _, changed = play("again", FIRST)
    check(changed == 0, f"a second run changes nothing: changed={changed}")
    alerts.after("before")

    phat, key1, key2 = Browser(), Passkey(), Passkey()
    link = owner_link()
    phat.go(link)
    check(phat.inside() == "phat", "the one-time login link logs the owner in")
    check(Browser().go(link)[1].get("status") == 404, "a used login link is dead")
    old = owner_link()
    minutes = float(sql("select max(extract(epoch from expires - now())) / 60 from authentik_core_token where intent = 'recovery'"))
    check(9 < minutes < 10.5, f"a login link lives 10 minutes: {minutes:.1f}")
    sql("update authentik_core_token set expires = now() - interval '1 minute' where identifier like '%recovery%' or intent = 'recovery'")
    late = Browser()
    check(late.go(old)[1].get("status") == 404 and late.inside() is None, "an expired login link is dead")
    for key in (key1, key2):
        phat.go(f"https://{IAM}/if/flow/default-authenticator-webauthn-setup/", key)
    check(sql("select count(*) from authentik_stages_authenticator_webauthn_webauthndevice") == "2", "two passkeys for the owner")
    got = alerts.after("owner passkeys")
    check(any(m.get("kind") == "webauthndevice" for m in got.get("AuthentikAccountChanged", [])) and "AuthentikSettingsChanged" not in got, "a new passkey is told as an account change")

    for key in (key1, key2):
        browser = Browser()
        browser.go(f"https://{IAM}/", key)
        check(browser.inside() == "phat", "one passkey step logs in")
    got = alerts.after("owner login")
    check(set(got) == {"AuthentikLogin"} and got["AuthentikLogin"][0].get("who") == "phat" and got["AuthentikLogin"][0].get("client_ip") == "192.168.1.57", "a login gives only the login message, with name and address")

    Browser().go(f"https://{IAM}/", name="nobody-here")
    got = alerts.after("unknown name")
    check(set(got) == {"AuthentikLoginFailed"} and got["AuthentikLoginFailed"][0].get("client_ip") == "192.168.1.57", "a name that does not exist gives the urgent message")
    browser = Browser()
    browser.go(f"https://{IAM}/", key1, wrong=True)
    check(browser.inside() is None, "a wrong proof is refused")
    check("AuthentikLoginFailed" in alerts.after("wrong proof"), "a wrong proof gives the urgent message")
    browser = Browser()
    browser.go(f"https://{IAM}/", Passkey())
    check(browser.inside() is None and "AuthentikLoginFailed" not in alerts.after("unknown passkey"), "an unknown passkey is refused, and writes no line (as the runbook says)")

    for _ in range(60):
        if reach("caddy", 3000) in (200, 302, 404):
            break
        time.sleep(2)
    grafana_new_user("phat")
    grafana_new_user(f"clash@{IAM}")
    g_phat, who, page = open_grafana(key1)
    check(who == f"phat@{IAM}", f"the owner gets a Grafana user of their own: {who} {str(page)[:300] if not who else ''}")
    check(grafana_users().get("phat") == "Viewer" and grafana_users().get(f"phat@{IAM}") == "Editor", f"the old Grafana user is unchanged: {grafana_users()}")
    alerts.after("grafana")

    admin = Browser()
    admin.go(f"https://{IAM}/", key1)
    group = {g["name"]: g["pk"] for g in admin.api("GET", "core/groups/?page_size=100")[1]["results"]}
    alerts.after("admin login")
    staff = {}
    for name, departments in (("anna", ["audit"]), ("ben", ["it"]), ("cleo", ["audit"]), ("nora", []), ("dora", ["audit", "it"]), ("clash", ["audit"])):
        status, user = admin.api("POST", "core/users/", {"username": name, "name": name.title(), "type": "internal", "is_active": True, "path": "users", "groups": [group[f"department-{d}"] for d in departments]})
        if status != 201:
            stop(f"::error::no user {name}: {status} {user}")
        staff[name] = {"pk": user["pk"], "key": Passkey()}
        if name == "anna":
            got = alerts.after("new person")
            check("AuthentikAccountChanged" in got and all(m.get("what") == "Anna" for m in got["AuthentikAccountChanged"]) and "AuthentikSettingsChanged" not in got,
                  "a new person is told by name, not as a settings change")
    link = link_for(admin, staff["anna"]["pk"])
    got = alerts.after("new link")
    check("AuthentikSettingsChanged" not in got, "making a link is no settings change")

    page_url = f"https://{IAM}/if/flow/{SETUP}/"
    thief = Passkey()
    check(refused(Browser(), page_url, thief), "the passkey page refuses without a link")
    check(refused(Browser(), f"{page_url}?flow_token=wrong", thief), "and with a wrong link")
    typed = Browser()
    typed.go(f"https://{IAM}/", name="phat")
    check(refused(typed, page_url, thief), "and after typing the owner's name")
    anna = Browser()
    anna.go(link, staff["anna"]["key"])
    check(anna.inside() == "anna", "a valid link makes the passkey and logs in")
    check(refused(Browser(), link, thief), "a used link is refused")
    link = link_for(admin, staff["anna"]["pk"])
    sql("update authentik_core_token set expires = now() - interval '1 minute' where identifier like '%password-reset'")
    check(refused(Browser(), link, thief), "an expired link is refused")
    say(f"note: a new link while the expired one is still in the database: HTTP {admin.api('POST', f'core/users/{staff['anna']['pk']}/recovery/', {'token_duration': 'minutes=30'})[0]}")
    for name in ("ben", "cleo", "nora", "dora", "clash"):
        Browser().go(link_for(admin, staff[name]["pk"]), staff[name]["key"])

    # ADR-033 #9: a person with a link of their own first types the owner's name, then opens it
    taker, before = Browser(), sql("select count(*) from authentik_stages_authenticator_webauthn_webauthndevice d join authentik_core_user u on u.id = d.user_id where u.username = 'phat'")
    taker.go(f"https://{IAM}/", name="phat")
    _, page = taker.go(link_for(admin, staff["cleo"]["pk"]), thief)
    after = sql("select count(*) from authentik_stages_authenticator_webauthn_webauthndevice d join authentik_core_user u on u.id = d.user_id where u.username = 'phat'")
    check(before == after and taker.inside() != "phat", f"nobody gets a passkey on the owner's account with a link of their own: {page.get('component')}")
    alerts.after("links")

    roles = {}
    for name, want in (("anna", "Viewer"), ("ben", "Editor"), ("cleo", "Viewer"), ("nora", None), ("dora", None), ("clash", None)):
        staff[name]["grafana"], who, page = open_grafana(staff[name]["key"])
        roles[name] = grafana_users().get(f"{name}@{IAM}") if who else None
        check(roles[name] == want, f"{name} in Grafana: {roles[name]}, expected {want}")
    alerts.after("staff in Grafana")

    admin.api("PATCH", f"core/users/{staff['anna']['pk']}/", {"is_active": False})
    admin.api("PATCH", f"core/users/{staff['anna']['pk']}/", {"groups": [group["department-it"]]})
    admin.api("PATCH", f"core/users/{staff['anna']['pk']}/", {"is_active": True})
    got = alerts.after("mover")
    check("AuthentikAccountChanged" in got and "AuthentikSettingsChanged" not in got and len(got["AuthentikAccountChanged"]) <= 2, "a mover is an account change, not a flood")
    done = [admin.api("POST", f"core/groups/{group['department-it']}/{verb}_user/", {"pk": staff["ben"]["pk"]})[0] for verb in ("remove", "add")]
    got = alerts.after("department page")
    check(done == [204, 204] and [m["kind"] for m in got.get("AuthentikAccountChanged", [])] == ["group"] and "AuthentikSettingsChanged" not in got, f"moving someone on the department's page is an account change too: {done}")
    done = [admin.api("POST", f"core/groups/{group['authentik Admins']}/{verb}_user/", {"pk": staff["ben"]["pk"]})[0] for verb in ("add", "remove")]
    check(done == [204, 204] and "AuthentikSettingsChanged" in alerts.after("admins page"), f"a new admin is a settings change: {done}")
    status, _ = admin.api("PATCH", f"core/users/{staff['cleo']['pk']}/", {"is_active": False})
    closed_at = time.time()
    got = alerts.after("leaver")
    check(status == 200 and "AuthentikAccountChanged" in got, "a leaver is told")
    check(anna.inside() is None, "closing an account ends its open session in authentik")
    browser = Browser()
    browser.go(f"https://{IAM}/", staff["cleo"]["key"])
    check(browser.inside() is None and "AuthentikLoginFailed" in alerts.after("closed account"), "a closed account cannot log in, and that is told")
    status, answer = admin.api("POST", f"core/users/{staff['cleo']['pk']}/recovery/", {"token_duration": "minutes=30"})
    if status == 200:
        LINKS.append(re.search(r"flow_token=([^&]+)", answer["link"])[1])
    check(status == 400 or (status == 200 and refused(Browser(), answer["link"], thief)), f"a closed account gets no use out of a new link: HTTP {status}")

    gone = {}
    while len(gone) < 2 and time.time() - closed_at < 420:
        for name in ("anna", "cleo"):
            if name not in gone and in_grafana(staff[name]["grafana"]) is None:
                gone[name] = round((time.time() - closed_at) / 60, 1)
        time.sleep(10)
    check(len(gone) == 2, f"open Grafana sessions end after (minutes): {gone}")
    check(in_grafana(staff["ben"]["grafana"]) == f"ben@{IAM}", "and a colleague's session from the same minute stays open")

    done = [admin.api("PATCH", f"core/groups/{group['department-audit']}/", {"is_superuser": state})[0] for state in (True, False)]
    got = alerts.after("admin rights for a department")
    check(done == [200, 200] and "AuthentikSettingsChanged" in got, f"admin rights for a department are a settings change: {done}")
    status, answer = admin.api("PATCH", f"flows/instances/{SETUP}/", {"title": "changed by hand"})
    check(status == 200 and "AuthentikSettingsChanged" in alerts.after("setting by hand"), f"a setting changed by hand is told: {status}")
    night = run("authentik-nightly")
    check("settings differ from the repo" in night and "night ok" in night, "the nightly check finds it")
    check("AuthentikSettingsChanged" in alerts.after("night", "authentik-nightly", night.splitlines()), "and its line gives the message")
    _, changed = play("again", FIRST)
    check(changed > 0 and sql(f"select title from authentik_flows_flow where slug = '{SETUP}'") == "Set up your passkey", "the next run puts it back")
    night = run("authentik-nightly")
    check("settings ok" in night and "backup ok" in night, "after that the night is quiet")
    check(alerts.after("quiet night", "authentik-nightly", night.splitlines()) == {}, "and gives no message")

    today, saved = time.strftime("%Y-%m-%d"), people()
    out = run("authentik-restore", "test", today)
    check("restore test ok" in out and re.search(r"live: +(people \d+, passkeys \d+),.*\nbackup: \1,", out) is not None, f"restore into a second database: {out}")
    backups = Path("/opt/authentik/backup")
    (backups / "damaged.dump").write_bytes((good := (backups / f"{today}.dump").read_bytes())[:len(good) // 2])
    for attempt in ("first", "second"):
        code = subprocess.run(["authentik-restore", "real", "damaged"], capture_output=True).returncode
        browser = Browser()
        browser.go(f"https://{IAM}/", key2)
        check(code != 0 and people() == saved and browser.inside() == "phat", f"a restore that fails, {attempt} try: exit {code}, the live database is complete and login works")
    admin.api("POST", "core/users/", {"username": "late", "name": "Late", "type": "internal", "is_active": True, "path": "users", "groups": [group["department-it"]]})
    admin.api("PATCH", f"core/users/{staff['ben']['pk']}/", {"groups": [group["department-audit"]]})
    admin.api("POST", "core/groups/", {"name": "late-group"})
    sql("delete from authentik_stages_authenticator_webauthn_webauthndevice")
    changed_people = people()
    run("authentik-restore", "real", today)
    check(all(a != b for a, b in zip(changed_people, saved)) and people() == saved, f"a restore brings back the people, departments, passkeys and groups of the dump: {len(saved[0].splitlines())} people, {len(saved[1].splitlines())} passkeys")
    browser = Browser()
    browser.go(f"https://{IAM}/", key2)
    check(browser.inside() == "phat", "a real restore brings the passkeys back")

    run("docker", "exec", "-d", "authentik-postgres", "psql", "-U", "authentik", "-d", "authentik", "-c", "select pg_sleep(300)")
    code = subprocess.run(["authentik-restore", "real", today], capture_output=True).returncode
    sql("select pg_terminate_backend(pid) from pg_stat_activity where query like 'select pg_sleep%' and pid <> pg_backend_pid()")
    check(code != 0 and until(lambda: reach("caddy") == 200, 180) is not None and people() == saved, f"a restore that fails at the last step starts authentik again: exit {code}")

    _, who, _ = open_grafana(staff["anna"]["key"])
    check(who and grafana_users()[f"anna@{IAM}"] == "Editor", f"the mover has the new role: {grafana_users().get(f'anna@{IAM}')}")
    check(open_grafana(staff["cleo"]["key"])[1] is None, "the leaver stays out")

    out, _ = play("update", NEXT)
    check(run("docker", "inspect", "-f", "{{.Config.Image}}", "authentik-server").strip() == NEXT, "the new version runs")
    own = f"{today}-before-{NEXT.split(':')[1].split('@')[0]}"
    started = [float(run("date", "-d", run("docker", "inspect", "-f", "{{.State.StartedAt}}", f"authentik-{c}").strip(), "+%s.%N")) for c in ("worker", "server")]
    made = (backups / f"{own}.dump").stat().st_mtime if (backups / f"{own}.dump").is_file() else None
    check(made is not None and made < min(started), f"the update made its own dump before the new version started: {min(started) - (made or 0):.0f} s earlier")
    check("restore test ok" in run("authentik-restore", "test", own, ok=False), "and that dump can be read and restored")
    alerts.after("update")
    who = open_grafana(key1)[1]
    check(who == f"phat@{IAM}", "Grafana opens after the update")
    got = alerts.after("login after update")
    check(set(got) == {"AuthentikLogin"}, "the login message is the same after the update")
    _, changed = play("again", NEXT)
    check(changed == 0, f"a run after the update changes nothing: changed={changed}")
    lost = Browser()
    lost.go(owner_link())
    check(lost.inside() == "phat", "the way back without passkeys still works")
    check("AuthentikLogin" in alerts.after("recovery"), "using it is told")

    check(metrics.value('node_systemd_unit_state{name="authentik-backup.service",state="failed"}') == "0" and metrics.value('probe_success{job="blackbox"}') == "1"
          and not metrics.fires("JobFailed") and not metrics.fires("SiteDown"), "Prometheus sees the job and the site, and nothing fires yet")
    good_dump = (backups / f"{today}.dump").read_bytes()
    run("docker", "stop", "authentik-postgres")
    failed = subprocess.run(["systemctl", "start", "authentik-backup.service"], capture_output=True).returncode
    took = until(lambda: any(a.get("name") == "authentik-backup.service" for a in metrics.fires("JobFailed")), 120)
    check(failed and took is not None and metrics.fires("JobFailed")[0]["severity"] == "critical", f"a failed nightly dump gives the urgent JobFailed after {took} s")
    check((backups / f"{today}.dump").read_bytes() == good_dump, "and the good dump of the day is untouched")
    run("docker", "start", "authentik-postgres")
    check(until(lambda: subprocess.run(["systemctl", "start", "authentik-backup.service"], capture_output=True).returncode == 0, 180, 5) is not None
          and until(lambda: not metrics.fires("JobFailed"), 120) is not None, "the next good run ends it")

    until(lambda: reach("caddy") == 200, 180)
    last = open_grafana(key1)[0]
    check(in_grafana(last) == f"phat@{IAM}", "a Grafana session is open")
    run("docker", "stop", "authentik-server")
    stopped, minutes = time.time(), {}
    while len(minutes) < 2 and time.time() - stopped < 480:
        for what, done in (("session", lambda: in_grafana(last) is None), ("alert", lambda: any(IAM in a["instance"] for a in metrics.fires("SiteDown")))):
            if what not in minutes and done():
                minutes[what] = round((time.time() - stopped) / 60, 1)
        time.sleep(10)
    check(minutes.get("session", 99) < 7 and grafana_users(), f"authentik down ends an open Grafana session, minutes: {minutes.get('session')}")
    check("alert" in minutes, f"and gives the urgent SiteDown, minutes: {minutes.get('alert')}")

    journal = run("journalctl", "-o", "cat", "-q", "CONTAINER_NAME=authentik-server")
    written = [t for t in LINKS if t in journal]
    count = lambda text: len(json.loads(alerts.ask("alloy", "GET", "/loki/api/v1/query_range?" + urllib.parse.urlencode(
        {"query": '{host="authentik"} |= `' + text + "`", "limit": 5000, "start": str(time.time_ns() - 3 * 3600 * 10**9)}))[1])["data"]["result"])
    rows = lambda text: sum(len(s["values"]) for s in json.loads(alerts.ask("alloy", "GET", "/loki/api/v1/query_range?" + urllib.parse.urlencode(
        {"query": '{host="authentik", identifier="authentik-server"} |= `REDACTED` |= `' + text + "`", "limit": 5000, "start": str(time.time_ns() - 3 * 3600 * 10**9)}))[1])["data"]["result"])
    leaked = [t for t in LINKS if count(t)]
    check(len(written) > 5 and not leaked, f"one-time links: {len(LINKS)} made, {len(written)} in the journal of the VM, {len(leaked)} in Loki")
    lines = [sum(t in line for t in LINKS) > 0 for line in journal.splitlines()].count(True)
    arrived = until(lambda: rows("use-token/REDACTED") > 0 and rows("use-token/REDACTED") + rows("flow_token") >= 0.9 * lines, 60)
    check(lines > 20 and arrived is not None, f"their lines are in Loki, with the secret part cut out: {lines} in the journal, {rows('use-token/REDACTED') + rows('flow_token')} in Loki")

    log = run("docker", "logs", "authentik-server", ok=False) + run("docker", "logs", "authentik-worker", ok=False)
    secrets = [p.read_text().strip() for p in (WORK / "secrets").iterdir()]
    check(len(secrets) == 4 and not any(s in log for s in secrets), "no secret in the containers' logs")


try:
    os.chdir(ANSIBLE)
    main()
finally:
    if fail or sys.exc_info()[0]:
        for c in ("authentik-server", "authentik-worker", "grafana"):
            say(f"::group::last lines of {c}\n{run('docker', 'logs', '--tail', '60', c, ok=False)[-9000:]}\n::endgroup::")
say(f"authentik test: fail={fail}")
sys.exit(fail)
