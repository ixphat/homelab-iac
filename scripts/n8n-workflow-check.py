#!/usr/bin/env python3
"""Refuse an n8n workflow that could do more than the weekly report needs (ADR-015 #4).

  scripts/n8n-workflow-check.py [FILE...]   default: every workflow in ansible/roles/n8n/files/

A node type outside n8n_nodes (roles/n8n/defaults), a node type that runs code or commands even if somebody
adds it to that list, a credential, saved test data, another address or method: each one fails.
Stdlib only, offline.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLE = ROOT / "ansible/roles/n8n"
CODE = re.compile(r"code|function|execute|command|ssh|script|python|git$|langchain|workflow|file(trigger|s)|readwrite|webhook|ftp", re.I)
URLS = (
    re.compile(r"http://192\.168\.1\.16:9090/api/v1/query"),
    re.compile(r"=?https://api\.github\.com/repos/ixphat/homelab-iac/[^{}]*(\{\{ Number\([^{}]*\) \}\})?[^{}]*"),
    re.compile(r"PING"),
)
NODE_KEYS = {"id", "name", "type", "typeVersion", "position", "parameters", "retryOnFail", "maxTries", "waitBetweenTries", "onError"}
TOP_KEYS = {"id", "name", "active", "pinData", "settings", "nodes", "connections"}
HTTP_KEYS = {"url", "sendQuery", "queryParameters", "sendHeaders", "headerParameters", "options"}
HTTP_OPTIONS = {"timeout", "response"}
DISCORD_KEYS = {"authentication", "operation", "content", "options", "embeds", "files"}


def allowed_nodes():
    text = (ROLE / "defaults/main.yml").read_text()
    block = re.search(r"^n8n_nodes:\n((?:  - \S+\n)+)", text, re.M)
    return re.findall(r"  - (\S+)", block.group(1)) if block else []


def problems(workflow, allowed):
    found = [f"{t} runs code or commands and must not be on the list" for t in allowed if CODE.search(t)]
    if extra := set(workflow) - TOP_KEYS:
        found.append(f"unexpected part of the workflow: {', '.join(sorted(extra))}")
    if workflow.get("active"):
        found.append("active must be false: the run publishes it")
    if workflow.get("pinData"):
        found.append("holds saved test data")
    nodes = workflow.get("nodes") or []
    if not nodes:
        found.append("no nodes")
    for node in nodes:
        name, kind, params = node.get("name"), str(node.get("type")), node.get("parameters") or {}
        if CODE.search(kind):
            found.append(f"{name}: {kind} runs code or commands")
        elif kind not in allowed:
            found.append(f"{name}: {kind} is not on the list of allowed nodes")
        if node.get("credentials"):
            found.append(f"{name}: holds a credential")
        if extra := set(node) - NODE_KEYS - {"credentials"}:
            found.append(f"{name}: unexpected setting {', '.join(sorted(extra))}")
        if kind.endswith(".httpRequest"):
            if not any(url.fullmatch(str(params.get("url"))) for url in URLS):
                found.append(f"{name}: address not allowed")
            if extra := set(params) - HTTP_KEYS | set(params.get("options") or {}) - HTTP_OPTIONS:
                found.append(f"{name}: may only read that address, not use {', '.join(sorted(extra))}")
        if kind.endswith(".discord"):
            if (params.get("authentication"), params.get("operation")) != ("webhook", "sendLegacy") or set(params) - DISCORD_KEYS:
                found.append(f"{name}: may only send to the webhook")
    if re.search(r"discord(app)?\.com/api/webhooks/|hc-ping\.com/", json.dumps(workflow)):
        found.append("holds a secret address")
    return found


def main():
    files = [Path(a) for a in sys.argv[1:]] or sorted((ROLE / "files").glob("*.json"))
    files = [f for f in files if f.name != "control-map.json"]
    allowed, bad = allowed_nodes(), 0
    if not files or not allowed:
        sys.exit("n8n workflow check: no workflow or no list of allowed nodes found")
    for file in files:
        for problem in problems(json.loads(file.read_text()), allowed):
            print(f"{file.name}: {problem}", file=sys.stderr)
            bad += 1
    if bad:
        sys.exit(1)
    print(f"n8n workflow check: {len(files)} workflow(s), only {len(allowed)} kinds of node, no credential")


if __name__ == "__main__":
    main()
