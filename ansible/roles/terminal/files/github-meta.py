#!/usr/bin/env python3
"""GitHub's git, web and api ranges into nft sets github4/github6 in one transaction, or as JSON with --print (ADR-027 #13)."""
import ipaddress
import json
import subprocess
import sys
import urllib.request

with urllib.request.urlopen("https://api.github.com/meta", timeout=20) as r:
    meta = json.load(r)
nets = [ipaddress.ip_network(n) for k in ("git", "web", "api") for n in meta[k]]
sets = {name: [str(n) for n in ipaddress.collapse_addresses(x for x in nets if x.version == v)]
        for name, v in (("github4", 4), ("github6", 6))}
if len(sets["github4"]) < 5 or not sets["github6"]:
    sys.exit("github-meta: too few ranges, sets kept")
if sys.argv[1:] == ["--print"]:
    print(json.dumps(sets))
    sys.exit(0)
cmds = "".join(f"flush set inet homelab {s}\nadd element inet homelab {s} {{ {', '.join(e)} }}\n"
               for s, e in sets.items())
subprocess.run(["nft", "-f", "-"], input=cmds, text=True, check=True)
