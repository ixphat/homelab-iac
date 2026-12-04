#!/usr/bin/env python3
"""Grafana dashboards as code (E-169): community JSON is pinned by sha256 and patched only as the manifest says.
  scripts/dashboards.py --check   offline (CI, pre-push): hashes, patches, uids, datasource uids, no IPs or hostnames
  scripts/dashboards.py --fetch   network, by hand: re-download each pinned revision, compare, rebuild the deployed copy
Prints OK/MISMATCH only, never a digest."""
import hashlib, json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLE = ROOT / "ansible/roles/monitoring"
DASH = ROLE / "files/dashboards"
UP = ROLE / "files/dashboards-upstream"
FOLDERS = {"Overview", "Hosts", "Sites", "Logs", "Monitoring"}
BUILTIN = {"-- Grafana --", "-- Mixed --", "-- Dashboard --", "grafana"}
sha = lambda b: hashlib.sha256(b).hexdigest()
errors = []


def err(msg):
    errors.append(msg)
    print(f"MISMATCH {msg}")


def build(entry, original):
    """Original bytes + the manifest's exact replacements (each must hit its asserted count)."""
    out = original
    for p in entry["patches"]:
        n = out.count(p["old"].encode())
        if n != p["count"]:
            err(f"{entry['gnetId']}: patch {p['old'][:30]!r} hits {n}x, manifest says {p['count']}")
        out = out.replace(p["old"].encode(), p["new"].encode())
    return out


def provisioned_uids():
    text = (ROLE / "tasks/main.yml").read_text()
    return set(re.findall(r"\n +uid: (\S+)", text))


def datasource_refs(node, found):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "datasource" and v is not None:
                found.append(v["uid"] if isinstance(v, dict) and "uid" in v else v)
            datasource_refs(v, found)
    elif isinstance(node, list):
        for v in node:
            datasource_refs(v, found)


def check():
    manifest = json.loads((UP / "manifest.json").read_text())
    deployed = {}
    for e in manifest["dashboards"]:
        orig = (UP / e["original"]).read_bytes()
        if sha(orig) != e["source_sha256"]:
            err(f"{e['gnetId']}: stored original differs from the manifest hash")
        built = build(e, orig)
        if built != (DASH / e["file"]).read_bytes():
            err(f"{e['gnetId']}: {e['file']} is not the original plus the manifest patches")
        deployed[e["file"]] = e
        if not e.get("license") or e.get("publish_check") not in ("pending", "confirmed"):
            err(f"{e['gnetId']}: manifest needs license and publish_check")
    uids, ds_ok = {}, provisioned_uids()
    for f in sorted(DASH.rglob("*")):
        if f.is_dir():
            continue
        rel = f.relative_to(DASH).as_posix()
        if f.suffix != ".json" or f.parent == DASH or f.parent.name not in FOLDERS:
            err(f"{rel}: dashboards live only as <folder>/<name>.json, folders {sorted(FOLDERS)}")
            continue
        try:
            raw = f.read_bytes()
            d = json.loads(raw)
        except ValueError as ex:
            err(f"{rel}: not JSON ({ex})")
            continue
        if d.get("uid") in uids:
            err(f"{rel}: uid {d.get('uid')} also in {uids[d['uid']]}")
        uids[d.get("uid")] = rel
        if d.get("id") is not None:
            err(f"{rel}: id must be null")
        own_vars = {v["name"] for v in d.get("templating", {}).get("list", []) if v.get("type") == "datasource"}
        refs = []
        datasource_refs(d, refs)
        for r in refs:
            m = re.fullmatch(r"\$\{?(\w+)\}?", r) if isinstance(r, str) else None
            if not (r in ds_ok or r in BUILTIN or (m and m.group(1) in own_vars)):
                err(f"{rel}: datasource {r!r} is not provisioned")
        text = raw.decode()
        if re.search(r"\d+\.\d+\.\d+\.\d+|ixphat", text):
            err(f"{rel}: contains an IP address or the domain")
        if rel not in deployed and not d.get("description"):
            err(f"{rel}: own dashboards carry a description")
    for rel in deployed:
        if not (DASH / rel).is_file():
            err(f"{rel}: in the manifest, not on disk")
    if not any(u == "homelab-overview" for u in uids):
        err("home dashboard uid homelab-overview is missing")
    print(f"dashboards: {len(uids)} files, {len(manifest['dashboards'])} pinned, {'FAIL' if errors else 'OK'}")
    return 1 if errors else 0


def fetch():
    manifest = json.loads((UP / "manifest.json").read_text())
    for e in manifest["dashboards"]:
        url = f"https://grafana.com/api/dashboards/{e['gnetId']}/revisions/{e['revision']}/download"
        with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 (fixed https URL)
            got = r.read()
        if sha(got) != e["source_sha256"]:
            err(f"{e['gnetId']}: download differs from the manifest hash (upstream changed rev {e['revision']}?)")
            continue
        before = len(errors)
        built = build(e, got)
        if len(errors) > before:
            continue
        (UP / e["original"]).write_bytes(got)
        (DASH / e["file"]).write_bytes(built)
        print(f"OK {e['gnetId']} rev {e['revision']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit({"--check": check, "--fetch": fetch}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__) or 2)())
