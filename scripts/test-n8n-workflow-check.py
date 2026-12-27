#!/usr/bin/env python3
"""Fixture tests for n8n-workflow-check.py: the real workflow passes, each forbidden change fails (ADR-015 #4)."""
import copy
import importlib
import json
import sys

sys.dont_write_bytecode = True  # an untracked __pycache__ makes the CM-01 guard refuse host runs
check = importlib.import_module("n8n-workflow-check")
ALLOWED = check.allowed_nodes()
REAL = json.loads((check.ROLE / "files/control-report.json").read_text())


def node(kind, **more):
    return {"name": "Planted", "type": kind, "typeVersion": 1, "position": [0, 0], "parameters": {}, **more}


def planted(change):
    workflow = copy.deepcopy(REAL)
    change(workflow)
    return check.problems(workflow, ALLOWED)


def http(**params):
    return lambda w: w["nodes"].append(node("n8n-nodes-base.httpRequest", parameters={"url": "http://192.168.1.16:9090/api/v1/query", **params}))


CASES = {
    **{f"node {kind}": (lambda w, kind=kind: w["nodes"].append(node(kind))) for kind in (
        "n8n-nodes-base.code", "n8n-nodes-base.function", "n8n-nodes-base.functionItem", "n8n-nodes-base.executeCommand",
        "n8n-nodes-base.ssh", "n8n-nodes-base.executeWorkflow", "n8n-nodes-base.git", "n8n-nodes-base.readWriteFile",
        "n8n-nodes-base.localFileTrigger", "n8n-nodes-base.webhook", "n8n-nodes-base.ftp", "@n8n/n8n-nodes-langchain.code",
        "@n8n/n8n-nodes-langchain.agent", "n8n-nodes-base.emailReadImap", "n8n-nodes-community.anything")},
    "credential": lambda w: w["nodes"][8].update(credentials={"discordWebhookApi": {"id": "1", "name": "x"}}),
    "other address": http(url="https://example.com/"),
    "address that only starts well": http(url="http://192.168.1.16:9090/api/v1/query.example.com/"),
    "other repo": http(url="https://api.github.com/repos/other/repo/contents/x"),
    "whole address from data": http(url="={{ $json.url }}"),
    "POST": http(method="POST"),
    "body": http(sendBody=True),
    "login": http(authentication="predefinedCredentialType"),
    "proxy": http(options={"proxy": "http://192.168.1.99:3128"}),
    "next address from the answer": http(options={"pagination": {"pagination": {"paginationMode": "responseContainsNextURL", "nextURL": "={{ $json.x }}"}}}),
    "any certificate": http(options={"allowUnauthorizedCerts": True}),
    "Discord with a bot token": lambda w: w["nodes"][8]["parameters"].update(authentication="botToken"),
    "Discord deletes": lambda w: w["nodes"][8]["parameters"].update(operation="deleteMessage"),
    "saved test data": lambda w: w.update(pinData={"Checks": []}),
    "active": lambda w: w.update(active=True),
    "secret address": lambda w: w["nodes"][8]["parameters"].update(content="https://discord.com/api/webhooks/1/x"),
    "no nodes": lambda w: w.update(nodes=[]),
}


def main():
    failed = []
    if found := check.problems(REAL, ALLOWED):
        failed.append(f"the real workflow is refused: {found}")
    if not check.problems(REAL, [*ALLOWED, "n8n-nodes-base.code"]):
        failed.append("the Code node on the list of allowed nodes is accepted")
    failed += [f"accepted: {name}" for name, change in CASES.items() if not planted(change)]
    if failed:
        sys.exit("\n".join(failed))
    print(f"n8n workflow check test: the real workflow passes, {len(CASES) + 1} forbidden changes fail")


if __name__ == "__main__":
    main()
