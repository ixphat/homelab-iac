#!/usr/bin/env python3
"""B-57: docs/tailscale-policy.hujson must parse and keep its policy tests.

HuJSON = JSON + // and /* */ comments + trailing commas. Read-only, no token, no API.
Usage: tailscale-policy-check.py [--json] [file]
--json: print the parsed policy as JSON instead of the summary (homelab-check C1 compares it to the live policy)
"""
import ipaddress
import json
import re
import sys


def hujson_to_json(text):
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':  # copy a string as-is, escapes included
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                raise ValueError("unclosed /* comment")
            i = end + 2
        else:
            out.append(c)
            i += 1
    # shortcut: a string holding ",}" or ",]" would be changed too; none in the policy, use a HuJSON lib if one appears
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def no_duplicate_keys(pairs):
    # A-29: json keeps the last of two equal keys without a word
    keys = [k for k, _ in pairs]
    dups = sorted({k for k in keys if keys.count(k) > 1})
    if dups:
        raise ValueError(f"duplicate key {', '.join(dups)}")
    return dict(pairs)


def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    path = args[0] if args else "docs/tailscale-policy.hujson"
    try:
        policy = json.loads(hujson_to_json(open(path, encoding="utf-8").read()), object_pairs_hook=no_duplicate_keys)
    except ValueError as e:
        sys.exit(f"{path}: not valid HuJSON: {e}")
    for name, ip in policy.get("hosts", {}).items():
        try:
            ipaddress.ip_network(ip)
        except ValueError:
            sys.exit(f"{path}: host {name} is not an IP or CIDR: {ip}")
    for g in policy.get("grants", []):
        wide = {"*", "autogroup:member"} & set(g.get("src", []))
        if wide:  # A-29
            sys.exit(f"{path}: a grant has src {', '.join(sorted(wide))} (every device); name the sources")
    tests = policy.get("tests")
    if not isinstance(tests, list) or not tests:
        sys.exit(f"{path}: no \"tests\" block (the console runs it on save)")
    if not any(t.get("src") == "iphone" and any(d.endswith(":22") for d in t.get("deny", [])) for t in tests):
        sys.exit(f"{path}: no test denies the phone port 22 (B-57)")
    # every host alias that is a grant source needs at least one accept test
    srcs = {h for g in policy.get("grants", []) for h in g.get("src", []) if h in policy.get("hosts", {})}
    for h in sorted(srcs):
        if not any(t.get("src") == h and t.get("accept") for t in tests):
            sys.exit(f"{path}: grant source {h} has no accept test")
    if "--json" in sys.argv:
        print(json.dumps(policy, sort_keys=True))
    else:
        print(f"{path}: valid, {len(policy.get('grants', []))} grants, {len(tests)} tests")


if __name__ == "__main__":
    main()
