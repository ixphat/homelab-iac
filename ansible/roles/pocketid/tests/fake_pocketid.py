#!/usr/bin/env python3
"""ADR-030: answers like Pocket ID 3.4.0's source for /healthz and /api/signup/setup, on 127.0.0.1 only.

usage: fake_pocketid.py <port> <case> <rendered pocketid.env> <file for the log of calls>
cases: fresh (starts slowly, no user yet), open (setup never closes), other (no such path here)
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT, CASE, ENV, LOG = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
SETTINGS = dict(line.split("=", 1) for line in open(ENV).read().splitlines() if "=" in line and line[0] != "#")
USERNAME = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9_.@-]*[a-zA-Z0-9])?$")
state = {"users": 0, "starting": 1 if CASE == "fresh" else 0}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, code="", body=None, cookie=False):
        problem = {"status": status, "code": code} if code else body
        data = json.dumps(problem).encode() if problem is not None else b""
        self.send_response(status)
        if data:
            self.send_header("Content-Type", "application/problem+json" if code else "application/json")
        if status != 204:
            self.send_header("Content-Length", str(len(data)))
        if cookie:
            self.send_header("Set-Cookie", "__Host-session_token=fake; Path=/; Secure; HttpOnly")
        self.end_headers()
        self.wfile.write(data)
        with open(LOG, "a") as log:
            log.write(f"{self.command} {self.path} {status}\n")

    def do_GET(self):
        if state["starting"]:
            state["starting"] -= 1
            return self.reply(503, "starting")
        if self.path == "/healthz":
            return self.reply(204)
        if self.path == "/api/signup/setup" and CASE != "other":
            return self.reply(404, "setup_not_available") if state["users"] and CASE != "open" else self.reply(204)
        return self.reply(404, "not_found")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path != "/api/signup/setup":
            return self.reply(404, "not_found")
        if state["users"]:
            return self.reply(409, "setup_already_completed")
        if self.headers.get("Origin") or self.headers.get("Sec-Fetch-Site"):
            return self.reply(403, "cross_origin_request_forbidden")
        if not USERNAME.match(body.get("username", "")) or max(len(body.get(k, "")) for k in ("firstName", "lastName")) > 50:
            return self.reply(400, "validation_failed")
        if SETTINGS.get("REQUIRE_USER_EMAIL", "true") != "false" and "email" not in body:
            return self.reply(400, "missing_field")
        state["users"] += 1
        return self.reply(200, body={"username": body["username"], "isAdmin": True}, cookie=True)

    def log_message(self, *args):
        pass


HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
