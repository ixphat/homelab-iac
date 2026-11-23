#!/usr/bin/python3
# Read-only Syncthing status on VM 120 for evidence (E-100, E-103): GETs only; API key and device IDs never printed.
# Run (from repo root): ssh phat@192.168.1.20 'sudo python3 -' < scripts/syncthing-status.py
import json, urllib.request
import xml.etree.ElementTree as ET

key = ET.parse("/opt/syncthing/data/config/config.xml").findtext("gui/apikey")


def get(path):
    req = urllib.request.Request("http://127.0.0.1:8384" + path, headers={"X-API-Key": key})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def path_of(addr):  # where a connection comes from, without printing the IP
    if addr.startswith("192.168.1.13:"):
        return "tailnet via CT 113"
    return "LAN" if addr.startswith("192.168.1.") else ("none" if not addr else "other")


me = get("/rest/system/status")["myID"]
conns = get("/rest/system/connections")["connections"]
names = {d["deviceID"]: d["name"] for d in get("/rest/config/devices")}
for id_, name in names.items():
    if id_ != me:
        c = conns.get(id_, {})
        print(f"device {name}: connected={c.get('connected', False)} path={path_of(c.get('address', ''))}")
for f in get("/rest/config/folders"):
    devs = [names[d["deviceID"]] for d in f["devices"] if d["deviceID"] != me]
    print(f"folder {f['id']}: type={f['type']} paused={f['paused']} shared_with={devs}")
    for d in f["devices"]:
        if d["deviceID"] != me:
            c = get(f"/rest/db/completion?device={d['deviceID']}&folder={f['id']}")
            print(f"  {names[d['deviceID']]}: {c['completion']:.1f}% remoteState={c['remoteState']} needItems={c['needItems']}")
