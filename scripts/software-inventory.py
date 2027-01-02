#!/usr/bin/env python3
"""Build docs/software-inventory.md from the repo itself (CIS 2.1/2.2).

  scripts/software-inventory.py           write the file
  scripts/software-inventory.py --check   fail if the committed file differs (CI)
  scripts/software-inventory.py --images  print the full image refs (CI image scan)
  scripts/software-inventory.py --json    print every row as JSON (Conftest input, policy/)
  scripts/software-inventory.py --eol     print an end-of-life table from endoflife.date (network; always exits 0)

Stdlib only, line-based: it reads the repo's own pins, it does not run Ansible or Jinja.
Only --eol uses the network; the default and --check modes stay offline.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/software-inventory.md"
ANS = ROOT / "ansible"

# B-81: listed by hand; self_check() fails on an apt repo without one of these
THIRD_PARTY = {
    "docker-ce": "download.docker.com", "docker-ce-cli": "download.docker.com",
    "docker-ce-rootless-extras": "download.docker.com",
    "containerd.io": "download.docker.com", "docker-compose-plugin": "download.docker.com",
    "caddy": "Cloudsmith (Caddy)", "tailscale": "pkgs.tailscale.com",
    "grafana": "apt.grafana.com", "loki": "apt.grafana.com", "alloy": "apt.grafana.com",
    "authelia": "apt.authelia.com", "claude-code": "downloads.claude.ai",
}
AUTO_UPDATED = {"claude-code"}  # ADR-027 A9: newest version on purpose, not a finding
REPO_WITHOUT_INSTALL = {"ansible/host.yml"}  # pve repo: upgraded as a whole by the full-upgrade task

# Installs the generic scanners can't see. Each must match once, or the rule is stale and the run fails
# (file, regex, component, version, pin, supported)
RULES = [
    ("ansible/roles/caddy/tasks/main.yml", r"add-package (\S+)",
     "Caddy custom build with {0} (caddyserver.com build service; fallback, only with caddy_pinned_build false)", "latest at run time", "unpinned", "unknown (R-004)"),
    ("ansible/roles/caddy/tasks/update.yml", r"command: caddy upgrade",
     "Caddy custom build, `caddy upgrade` (caddyserver.com; fallback, only with caddy_pinned_build false)", "latest at run time", "unpinned", "unknown (R-004)"),
    ("ansible/host.yml", r"'pve-manager/(\d+)\.'",
     "Proxmox VE (pve-no-subscription repo)", "{0}.x (asserted)", "version", "unknown (host.yml asserts major {0})"),
]
DEBIAN = "yes: Debian 13 security updates (unattended-upgrades)"

rows = []  # dicts: group, component, version, pin, source, where, supported


def rel(p):
    return p.relative_to(ROOT).as_posix()


def add(group, component, version, pin, src, where, supported="unknown"):
    rows.append(dict(group=group, component=component, version=version, pin=pin,
                     source=src, where=where, supported=supported))


def read_vars():
    """Top-level `key: value` from role defaults and group_vars (not the vault)."""
    out = {}
    files = sorted(ANS.glob("roles/*/defaults/main.yml")) + [ANS / "group_vars/all/main.yml"]
    for f in files:
        for n, line in enumerate(f.read_text().splitlines(), 1):
            m = re.match(r"^(\w+):\s+(\S.*?)\s*(?:\s#\s.*)?$", line)
            if m:
                out[m.group(1)] = (m.group(2).strip("'\""), f"{rel(f)}:{n}")
    return out


VARS = read_vars()


def resolve(s):
    for _ in range(3):
        s = re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: VARS.get(m.group(1), (m.group(0),))[0], s)
    return s


CT121 = (ANS / "roles/terminal/defaults/main.yml").read_text()  # ADR-027 #15: takes CI's pins


def ci_pin(m):
    """{{ var }} whose default is a regex_search over the workflow or package.json (ADR-027 #15)."""
    expr = VARS[m.group(1)][0]
    pinned_in = ROOT / ("package.json" if "package.json" in expr else ".github/workflows/security.yml")
    pattern = re.search(r"regex_search\('(.+?)'", expr).group(1).replace("\\\\", "\\")
    return re.search(pattern, pinned_in.read_text()).group(1)


def role_hosts():
    """role -> host groups, from the plays in services.yml and host.yml."""
    apps = re.search(r"docker_apps: \[([^\]]+)\]", (ANS / "inventory.yml").read_text()).group(1)
    out = {}
    for pb in ("services.yml", "host.yml"):
        hosts, in_roles, lines = None, False, (ANS / pb).read_text().splitlines()
        for i, line in enumerate(lines):
            if m := re.match(r"^  hosts: (\S+)", line):
                hosts, in_roles = m.group(1), False
            elif line.startswith("  roles:"):
                in_roles = True
            elif in_roles and (m := re.match(r"^    - (?:role: )?(\w+)\s*(?:#.*)?$", line)):
                out.setdefault(m.group(1), set()).add(hosts)
            elif re.match(r"^  \S", line):
                in_roles = False
            if "include_role:" in line:
                name = re.search(r"name: \"?([^\"\s]+)", lines[i + 1]).group(1)
                names = [a.strip() for a in apps.split(",")] if "item" in lines[i + 1] else [name]
                for r in names:
                    out.setdefault(r, set()).add(hosts)
    return {r: ", ".join(sorted(h)) for r, h in out.items()}


HOSTS = role_hosts()


def where(path):
    m = re.match(r"ansible/roles/(\w+)/", path)
    return HOSTS.get(m.group(1), "not deployed") if m else "pve"


def module_blocks(path, module):
    """(line number, body lines) of each `<module>:` task in a tasks file."""
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines):
        m = re.match(rf"^(\s*)(?:ansible\.builtin\.)?{module}:\s*$", line)
        if not m:
            continue
        ind, body = len(m.group(1)), []
        for nxt in lines[i + 1:]:
            if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= ind:
                break
            body.append(nxt)
        yield i + 1, body


def field(body, key):
    """Value of `key:` in a task body: a string, a list, or None."""
    for j, line in enumerate(body):
        m = re.match(rf"^\s*{key}:\s*(.*?)\s*(?:#.*)?$", line)
        if not m:
            continue
        v = m.group(1)
        if v.startswith("["):
            return [x.strip() for x in v.strip("[]").split(",")]
        if v:
            return v.strip("'\"")
        return [re.sub(r"^\s*-\s*", "", x).strip() for x in body[j + 1:] if re.match(r"^\s*-\s", x)]
    return None


def scan_tasks():
    files = sorted(ANS.glob("roles/*/tasks/*.yml")) + [ANS / "host.yml"]
    for f in files:
        src, w = rel(f), where(rel(f))
        for n, body in module_blocks(f, "apt"):
            names = field(body, "name")
            for pkg in [names] if isinstance(names, str) else names or []:
                name, _, ver = resolve(pkg).partition("=")
                repo = THIRD_PARTY.get(name)
                if ver:
                    add("apt", f"{name} ({repo})", ver, "version", f"{src}:{n}", w)
                elif name in AUTO_UPDATED:
                    add("apt", f"{name} ({repo})", "newest in repo", "auto-updated, signed apt", f"{src}:{n}", w,
                        "yes: every release, daily (unattended-upgrades)")
                elif repo:
                    add("apt", f"{name} ({repo})", "newest in repo", "unpinned", f"{src}:{n}", w)
                else:
                    add("apt", f"{name} (Debian 13 archive)", "Debian 13 stable", "distro", f"{src}:{n}", w, DEBIAN)
        for n, body in module_blocks(f, "pip"):
            name, _, ver = resolve(field(body, "name")).partition("==")
            add("pip", f"{name} (PyPI, deps unpinned)", ver or "newest", "version" if ver else "unpinned", f"{src}:{n}", w)
        for n, body in module_blocks(f, "get_url"):
            url, ck = resolve(field(body, "url")), field(body, "checksum")
            if url == "{{ item.url }}":  # ADR-027 #15: terminal_tools; entries read from CI's URLs are scan_ci rows
                defaults = f.parents[1] / "defaults/main.yml"
                for k, line in enumerate(defaults.read_text().splitlines(), 1):
                    if m := re.match(r"^    url: (https://.+)$", line):
                        add("download", re.sub(r"\{\{\s*(\w+)\s*\}\}", ci_pin, m.group(1)), "-",
                            "checksum" if ck else "unpinned", f"{rel(defaults)}:{k}", w)
                continue
            # ADR-013: the same restic release also runs on the ExpertBook (USB offline copy)
            also = ", ExpertBook (USB offline copy)" if "/restic/restic/" in url else ""
            add("download", url, "-", "checksum" if ck else "unpinned", f"{src}:{n}", w + also)


def scan_images():
    for f in sorted([*ANS.glob("roles/*/templates/*compose*.j2"), *ANS.glob("roles/*/files/*compose*.yaml")]):  # ADR-036 #3: fihnancee's own
        for n, line in enumerate(f.read_text().splitlines(), 1):
            m = re.match(r"^\s*image:\s*(.+?)\s*(?:#.*)?$", line)
            if not m:
                continue
            raw, src = m.group(1).strip('"'), f"{rel(f)}:{n}"
            if v := re.fullmatch(r"\{\{\s*(\w+)\s*\}\}", raw):
                src = VARS[v.group(1)][1]  # the pin lives in defaults
            if raw.startswith("${FIHNANCEE_IMAGE:?"):  # ADR-036 #3: comes from .env
                raw, src = "localhost/fihnancee:{{ fihnancee_commit }}", VARS["fihnancee_commit"][1]
                if any(r["source"] == src for r in rows):
                    continue
            ref = resolve(raw)
            name, tag, digest = parse_ref(ref)
            pin = "digest" if digest else ("unpinned" if tag in ("", "latest") else "tag only")
            ver = f"{tag or 'latest'} @{digest[:19]}" if digest else (tag or "latest")
            add("image", name, ver, pin, src, where(rel(f)))
            if not ref.startswith("localhost/"):  # ADR-035 #2, ADR-036 #3: no registry has it, so CI cannot scan it
                yield ref


def parse_ref(ref):
    """'repo[:tag][@sha256:..]' -> (repo, tag, digest)."""
    ref, _, digest = ref.partition("@")
    name, _, tag = ref.rpartition(":") if ":" in ref.split("/")[-1] else (ref, "", "")
    return name, tag, digest


def scan_built():
    """Binaries built from source: SHA-256 pins in defaults, and the Go modules of caddy/ (ADR-008)."""
    built = {"gatus": ("Gatus binary (scripts/build-gatus.sh)", "gatus"),
             "gatus_go": ("Go toolchain for the Gatus build (go.dev)", "admin PCs"),
             "caddy": ("Caddy binary (scripts/build-caddy.sh)", "caddy"),
             "caddy_go": ("Go toolchain for the Caddy build (go.dev)", "admin PCs, CI")}
    for k, (label, w) in built.items():
        val, src = VARS[k + "_sha256"]
        add("built", label, VARS.get(k + "_version", ("see go.mod",))[0], "checksum" if val else "unpinned", src, w)
    gomod = ROOT / "caddy/go.mod"
    for n, line in enumerate(gomod.read_text().splitlines(), 1):
        if (m := re.match(r"\t(\S+) (v\S+)$", line)):  # direct requires only (no // indirect)
            add("built", f"Go module {m.group(1)}", m.group(2), "checksum (go.sum)", f"{rel(gomod)}:{n}",
                "caddy")


def scan_rules():
    for path, rx, comp, ver, pin, sup in RULES:
        f = ROOT / path
        hits = [(n, m) for n, line in enumerate(f.read_text().splitlines(), 1) if (m := re.search(rx, line))]
        assert hits, f"stale rule: /{rx}/ no longer matches {path}"
        for n, m in hits:
            g = m.groups() or ("",)
            add("other", comp.format(*g), ver.format(*g), pin, f"{path}:{n}", where(path), sup.format(*g))


def scan_tofu():
    lock = ROOT / "terraform/.terraform.lock.hcl"
    text = lock.read_text().splitlines()
    for n, line in enumerate(text, 1):
        if m := re.match(r'provider "([^"]+)"', line):
            ver = next(re.search(r'"(.+)"', x).group(1) for x in text[n:] if "version " in x)
            hashes = sum(1 for x in text[n:] if re.match(r'\s+"(h1|zh):', x))
            add("opentofu", f"provider {m.group(1)}", ver, f"checksum ({hashes} hashes in lock file)",
                f"{rel(lock)}:{n}", "admin PCs, CI")
    vf = ROOT / "terraform/versions.tf"
    for n, line in enumerate(vf.read_text().splitlines(), 1):
        if m := re.search(r'required_version\s*=\s*"(.+)"', line):
            exact = re.fullmatch(r"=\s*\d+\.\d+\.\d+", m.group(1))
            add("opentofu", "OpenTofu CLI on the admin PCs", m.group(1), "version" if exact else "unpinned",
                f"{rel(vf)}:{n}", "admin PCs")
    for f in sorted((ROOT / "terraform").glob("*.tf")):
        lines = f.read_text().splitlines()
        for n, line in enumerate(lines, 1):
            if m := re.search(r'^\s*url\s*=\s*"(\S+)"', line):
                ck = any("checksum " in x for x in lines[n:n + 3])
                add("opentofu", f"image {m.group(1).rsplit('/', 1)[1]}", "-", "checksum" if ck else "unpinned",
                    f"{rel(f)}:{n}", "pve (guest templates)", "yes: Debian 13")


def scan_ci():
    for f in sorted((ROOT / ".github/workflows").glob("*.yml")):
        src, lines = rel(f), f.read_text().splitlines()
        seen = set()
        for n, line in enumerate(lines, 1):
            if m := re.search(r"uses: ([\w./-]+)@(\S+)(?:\s*#\s*(\S+))?", line):
                key = (m.group(1), m.group(2))
                if key not in seen:
                    seen.add(key)
                    sha = re.fullmatch(r"[0-9a-f]{40}", m.group(2))
                    add("ci", f"action {m.group(1)}", m.group(3) or m.group(2),
                        "digest (commit SHA)" if sha else "unpinned", f"{src}:{n}", "CI")
            elif (m := re.search(r"(\w+)[_-]version: \"?([\w.]+)\"?", line)) and m.groups() not in seen:
                seen.add(m.groups())
                add("ci", m.group(1), m.group(2), "version", f"{src}:{n}", "CI")
            elif (m := re.search(r"curl .*?(https://\S+)", line)) and m.group(1) not in seen:
                seen.add(m.group(1))
                ck = any("sha256sum -c" in x for x in lines[n:n + 2])
                ver = re.search(r"/v?(\d[\w.]*)/", m.group(1))
                used = "CI, terminal" if "/".join(m.group(1).split("/")[:4]) + "/" in CT121 else "CI"
                add("ci", m.group(1).rsplit("/", 1)[1], ver.group(1) if ver else "-", "checksum" if ck else "unpinned", f"{src}:{n}", used)
            elif (m := re.search(r"runs-on: (\S+)", line)) and ("runs-on", m.group(1)) not in seen:
                seen.add(("runs-on", m.group(1)))
                add("ci", "GitHub runner image", m.group(1), "version (label; image updated by GitHub)", f"{src}:{n}", "CI")
    for f in sorted((ANS / "roles/terminal/files").glob("*.in")):
        lock = f.with_suffix(".txt")
        for n, line in enumerate(lock.read_text().splitlines(), 1):
            if (m := re.match(r"([\w.-]+)==(\S+)", line)) and re.search(rf"^{re.escape(m.group(1))}==", f.read_text(), re.M):
                add("ci", f"{m.group(1)} (PyPI, deps in {lock.name})", m.group(2), "checksum", f"{rel(lock)}:{n}",
                    "terminal" if f.stem == "graphify" else "CI, terminal")
    pkg = ROOT / "package.json"
    lines = pkg.read_text().splitlines()
    for n, line in enumerate(lines, 1):
        if m := re.search(r'"packageManager": "([\w-]+)@([\w.]+)\+sha512', line):
            add("ci", f"{m.group(1)} (docs site)", m.group(2), "checksum", f"{rel(pkg)}:{n}", "admin PCs, CI")
        elif m := re.search(r'^\s+"([@\w/.-]+)": "(\d[\w.]*)"', line):
            add("ci", f"{m.group(1)} (npm, docs site; deps in pnpm-lock.yaml)", m.group(2), "checksum", f"{rel(pkg)}:{n}", "admin PCs, CI")
    req = ANS / "requirements.yml"
    name = None
    for n, line in enumerate(req.read_text().splitlines(), 1):
        if m := re.search(r"- name: (\S+)", line):
            name = m.group(1).rsplit("/", 1)[-1].removesuffix(".git")
        elif m := re.search(r"^\s+version: (\S+)(?: # v(\S+))?", line):
            sha = re.fullmatch(r"[0-9a-f]{40}", m.group(1))
            add("ci", f"Ansible collection {name}", m.group(2) or m.group(1),
                "digest (commit SHA)" if sha else "unpinned", f"{rel(req)}:{n}", "admin PCs, CI")


EOL_API = "https://endoflife.date/api/v1/products/"  # the only host --eol talks to
EOL_WARN_DAYS = 90


def eol_status(release, today):
    """endoflife.date release -> (flagged, supported?, EOL date). Flagged = past EOL or within 90 days."""
    eol = release.get("eolFrom")
    if release.get("isEol"):
        return True, "**no**: past EOL", eol or "-"
    if not eol:
        return False, "yes (no EOL date announced)", "-"
    days = (date.fromisoformat(eol) - today).days
    if days <= EOL_WARN_DAYS:
        return True, f"**yes, {days} days left**", eol
    return False, "yes", eol


def eol_fetch(product, cycle):
    """Release dict, or an error string. Report-only: never raises."""
    import urllib.parse
    import urllib.request
    url = EOL_API + urllib.parse.quote(product) + "/releases/" + urllib.parse.quote(cycle)
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return json.load(r)["result"]
    except Exception as e:  # any API/network failure reads "unknown", never red
        return f"{type(e).__name__}: {e}"


def eol_report():
    today = date.today()
    items = [(r["component"], r["version"], r["source"]) for r in rows]
    from importlib import metadata
    try:
        items.append(("ansible-core", metadata.version("ansible-core"), "installed with ansible-lint (CI) or on this PC"))
    except metadata.PackageNotFoundError:
        items.append(("ansible-core", "not installed here", "-"))
    rules = [(re.compile(rx), p) for rx, p in json.loads((ROOT / "scripts/eol-map.json").read_text())["map"]]
    found, unmapped = {}, []
    for comp, ver, src in items:
        hit = next(((p, m.group(1)) for rx, p in rules if (m := rx.search(f"{comp} {ver}"))), None)
        if hit:
            found.setdefault(hit, [comp, ver, src, 0])[3] += 1  # one row per product+cycle, first source wins
        else:
            unmapped.append(comp)
    table = []
    for (product, cycle), (comp, ver, src, n) in found.items():
        comp += f" (+{n - 1} more)" if n > 1 else ""
        res = eol_fetch(product, cycle)
        flag, sup, eol = (False, f"unknown ({re.sub(r'[<>|]', '', res)[:60]})", "-") if isinstance(res, str) else eol_status(res, today)
        table.append((flag, f"{product} {cycle}", comp, ver, f"`{src}`", sup, eol))
    table.sort(key=lambda t: not t[0])  # flagged rows first
    flagged = sum(1 for t in table if t[0])
    out = [f"## End-of-life check ({today}, endoflife.date)", "",
           f"Flagged (past EOL or within {EOL_WARN_DAYS} days): **{flagged}**. Report-only.", "",
           "| Product cycle | Component | Version | Source | Supported? | EOL |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(t[1:]) + " |" for t in table]
    out += ["", f"<details><summary>Not on endoflife.date or not mapped: {len(unmapped)} rows (unknown)</summary>", "",
            ", ".join(sorted(set(unmapped))), "", "</details>"]
    return "\n".join(out) + "\n"


def self_check():
    d = date(2026, 11, 21)
    assert eol_status({"isEol": True, "eolFrom": "2026-11-12"}, d) == (True, "**no**: past EOL", "2026-11-12")
    assert eol_status({"isEol": False, "eolFrom": "2027-01-09"}, d)[0] is True  # 49 days left
    assert eol_status({"isEol": False, "eolFrom": "2030-06-30"}, d) == (False, "yes", "2030-06-30")
    assert eol_status({"isEol": False, "eolFrom": None}, d)[0] is False
    assert parse_ref("ghcr.io/a/b:v1@sha256:ab") == ("ghcr.io/a/b", "v1", "sha256:ab")
    assert parse_ref("localhost:5000/x") == ("localhost:5000/x", "", "")
    assert parse_ref("docker.io/x/y:9") == ("docker.io/x/y", "9", "")
    for f in [ANS / "host.yml"] + sorted(ANS.glob("roles/*/tasks/*.yml")):
        t = f.read_text()
        if "dest: /etc/apt/sources.list.d/" in t and rel(f) not in REPO_WITHOUT_INSTALL:
            assert any(re.search(rf"\b{re.escape(p)}\b", t) for p in THIRD_PARTY), \
                f"{rel(f)} adds an apt repo: add its packages to THIRD_PARTY"


GROUPS = [("image", "Container images"), ("apt", "apt packages"), ("pip", "pip packages"),
          ("download", "Downloads (get_url)"), ("built", "Built from source"),
          ("other", "Other installs and updates"), ("opentofu", "OpenTofu"), ("ci", "CI and controller tools")]
FINDING = {"unpinned", "tag only"}
AT_SOURCE = re.compile(r"(action |checkov |ansible-lint )")  # ADR-024: Renovate automerges these, it cannot regenerate this file


def shown_version(r):
    return "see source" if r["group"] == "ci" and AT_SOURCE.match(r["component"]) else r["version"]


def render():
    out = ["# Software inventory", "",
           "<!-- Generated by scripts/software-inventory.py; do not edit. CI fails if it differs from the code. -->", "",
           "CIS 2.1/2.2. Built from the repo's own pins (role defaults, tasks, compose templates, OpenTofu, CI), "
           "so it lists what the code installs, not what a host has drifted to. Out of scope: admin PC software "
           "(see `scripts/pc-evidence.*`), packages that come with the base images, Python deps of CI tools.", "",
           "Pin types: **digest** = content hash of an image or commit; **checksum** = SHA-256/512 of a download "
           "or lock-file hashes; **version** = exact version; **distro** = Debian 13 stable package, version follows "
           "Debian security updates (not a finding); **auto-updated, signed apt** = newest version on purpose, "
           "the host's apt history is the version record (ADR-027 A9, not a finding); "
           "**tag only** = image tag without digest (mutable); "
           "**unpinned** = newest at run time or a version range.", "",
           "GitHub Actions, checkov and ansible-lint read `see source`: Renovate updates them on its own "
           "(ADR-024), so their version is only on the pinned line.", "",
           "Supported: `unknown` unless the repo proves it.", "", "## Summary", "",
           "| Pin type | Count |", "|---|---|"]
    counts = {}
    for r in rows:
        counts[r["pin"]] = counts.get(r["pin"], 0) + 1
    out += [f"| {k} | {v} |" for k, v in sorted(counts.items())]
    out += ["", "## Findings (unpinned or tag only)", ""]
    out += [f"- **{r['pin']}**: {r['component']} ({r['version']}), `{r['source']}`"
            for r in rows if r["pin"] in FINDING or r["pin"].startswith("unpinned")]
    for g, title in GROUPS:
        out += ["", f"## {title}", "", "| Component | Version | Pin | Source | Host/guest | Supported? |",
                "|---|---|---|---|---|---|"]
        out += [f"| {r['component']} | {shown_version(r)} | {r['pin']} | `{r['source']}` | {r['where']} | {r['supported']} |"
                for r in rows if r["group"] == g]
    return "\n".join(out) + "\n"


def main():
    self_check()
    images = list(scan_images())
    scan_tasks()
    scan_built()
    scan_rules()
    scan_tofu()
    scan_ci()
    if "--images" in sys.argv:
        print("\n".join(images))
        return 0
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=1))
        return 0
    if "--eol" in sys.argv:
        print(eol_report(), end="")
        return 0
    text = render()
    if "--check" in sys.argv:
        if OUT.read_text() != text:
            print(f"{rel(OUT)} is out of date: run scripts/software-inventory.py and commit it", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
