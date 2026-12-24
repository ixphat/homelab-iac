#!/usr/bin/env python3
"""Tests of scripts/grc-import.py against a fake API on localhost, and of the limits in grc/pod.yaml (ADR-032). Usage: scripts/test-grc-import.py"""
import contextlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import threading
import unittest
import warnings
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("grc_import", ROOT / "scripts/grc-import.py")
grc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grc)

TOKEN = "fake-token-for-the-test"
REGISTER = "# Risk register\n\n## Summary\n" """
| ID | Risk | Inherent | Residual | Treatment |
|---|---|---|---|---|
| [R-001](#r-001) | First | 10 | 3 | Accept |
| [R-002](#r-002) | Second | 8 | — | Closed 2026-01-02 (B-10) |
| [R-030](#r-030) | Third | 12 | 6 | Mitigate + accept |
| [R-031](#r-031) | Fourth | 9 | 6 | Accept |
""" "\n## Risks\n" """
### R-001
**First**
- **Score**: inherent L2 × I5 = 10, residual L1 × I3 = 3
- **Treatment**: accept, see [the policy](policies/backup-policy.md)

### R-002
**Second**
- **Score**: inherent L2 × I4 = 8, residual L2 × I4 = 8
""" "\n## Risk acceptance\n" """
I accept.

Signed: Phat (owner), 2026-01-01

### R-030
**Third**
- **Score**: inherent L3 × I4 = 12, residual L1 × I4 = 4
- **Update**: residual now L2 × I3 = 6

### R-031
**Fourth**
- **Score**: inherent L3 × I3 = 9, residual L2 × I3 = 6

### Addendum 2026-01-03 (third, R-030)

I accept it.

Signed: Phat (owner), 2026-01-03, approved in chat

### Addendum 2026-01-04 (fourth, R-031)

Draft.

Signature: pending
"""
STATUS = {"5.1": "Implemented", "5.2": "Partial", "5.3": "Partial (subset coverage)", "5.4": "N/A",
          "5.5": "Not implemented (risk accepted)"}


def soa():
    rows = []
    for theme, last in grc.ANNEX_A.items():
        for n in range(1, last + 1):
            number = f"{theme}.{n}"
            status = STATUS.get(number, "No evidence (no IG1 mapping: CIS maps none)")
            rows.append(f"| {number} Title {number} | {'N' if status == 'N/A' else 'Y'} | Reason {number} | — | {status} | — | — |")
    head = "| Annex A control | Applicable | Justification | CIS | Status | Evidence | Risks |\n|---|---|---|---|---|---|---|\n"
    return "# SoA\n\n## Statement of Applicability\n\n" + head + "\n".join(rows) + "\n\n## Notes\n"


class FakeApi(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def add(self, kind, values):
        row = {"id": f"id-{sum(map(len, self.server.db.values()))}", **values}
        self.server.db.setdefault(kind, []).append(row)
        return row

    def answer(self):
        url = urlsplit(self.path)
        path = unquote(url.path).removeprefix("/api/").strip("/")
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.server.calls.append((self.command, path))
        if self.headers.get("Authorization") != f"Token {TOKEN}":
            return self.reply(401, {"detail": "Invalid token."})
        kind, _, rest = path.partition("/")
        if self.command == "GET":
            query = {key: value[0] for key, value in parse_qs(url.query).items()}
            offset, limit = int(query.pop("offset")), min(int(query.pop("limit")), self.server.page)
            rows = [row for row in self.server.db.get(kind, []) if all(row.get(key) == value for key, value in query.items())]
            shown = [{key: {"value": value, "name": "x"} if re.search("_(proba|impact)$", key) else value
                      for key, value in row.items()} for row in rows[offset:offset + limit]]
            return self.reply(200, {"count": len(rows), "results": shown})
        if path == "stored-libraries/upload":
            return self.reply(200, self.add("risk-matrices", {"urn": re.search(rb"- urn: (\S+)", body)[1].decode()}))
        if path == f"stored-libraries/{grc.ISO_LIBRARY}/import":
            self.add("frameworks", {"urn": grc.ISO_FRAMEWORK})
            return self.reply(200, {"status": "success"})
        values = json.loads(body)
        if self.command == "PATCH":
            row = next(row for row in self.server.db[kind] if row["id"] == rest)
            row.update(values)
            return self.reply(200, row)
        if kind not in ("folders", "risk-assessments", "compliance-assessments", "risk-scenarios") or rest:
            return self.reply(404, {"detail": f"unexpected {path}"})
        row = self.add(kind, values)
        if kind == "compliance-assessments":
            for ref in ["4.1"] + [f"A.{theme}.{n}" for theme, last in grc.ANNEX_A.items() for n in range(1, last + 1)]:
                self.add("requirement-assessments", {"compliance_assessment": row["id"], "requirement": {"ref_id": ref},
                                                     "result": "not_assessed", "observation": None})
        return self.reply(201, row)

    do_GET = do_POST = do_PATCH = answer


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), FakeApi)
        self.server.db, self.server.calls, self.server.page = {}, [], 40
        thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        for name in (grc.REGISTER, grc.SOA, grc.MATRIX_FILE):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / grc.MATRIX_FILE).write_bytes((ROOT / grc.MATRIX_FILE).read_bytes())
        self.token = Path(temp.name) / "token"
        self.token.write_text(TOKEN + "\n")
        self.token.chmod(0o600)
        self.files(REGISTER, soa())
        self.old_blocks("R-001", "R-002")

    def old_blocks(self, *risks):
        patch = mock.patch.dict(grc.OLD_BLOCKS, {"Risk acceptance": list(risks)})
        patch.start()
        self.addCleanup(patch.stop)

    def files(self, register, controls):
        (self.root / grc.REGISTER).write_text(register, encoding="utf-8")
        (self.root / grc.SOA).write_text(controls, encoding="utf-8")

    def run_import(self, *more, url=None):
        self.server.calls.clear()
        out = io.StringIO()
        url = url or f"http://127.0.0.1:{self.server.server_port}/api"
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = grc.main(["--url", url, "--token-file", str(self.token), *more], root=self.root)
        self.assertNotIn(TOKEN, out.getvalue())
        return code, out.getvalue()

    def writes(self):
        return [call for call in self.server.calls if call[0] != "GET"]

    def risk(self, number):
        return next(row for row in self.server.db["risk-scenarios"] if row["ref_id"] == number)

    def control(self, number):
        return next(row for row in self.server.db["requirement-assessments"] if row["requirement"]["ref_id"] == f"A.{number}")

    def test_dry_run_uses_no_network(self):
        code, out = self.run_import("--dry-run")
        self.assertEqual((code, self.server.calls), (0, []))
        self.assertIn("risks: 4", out)
        self.assertIn("controls: 93", out)

    def test_first_import(self):
        code, out = self.run_import()
        self.assertEqual(code, 0, out)
        self.assertIn("risks: 4 created, 0 updated, 0 unchanged", out)
        self.assertIn("in the tool now: 4 risks, 93 controls", out)
        self.assertEqual([self.risk("R-001")[field] for field in ("inherent_proba", "inherent_impact", "current_proba", "current_impact")], [1, 4, 0, 2])
        self.assertEqual((self.risk("R-030")["current_proba"], self.risk("R-030")["current_impact"]), (1, 2))
        self.assertEqual((self.risk("R-002")["treatment"], self.risk("R-002")["current_proba"]), ("cancelled", -1))
        self.assertIn("/docs/policies/backup-policy.md)", self.risk("R-001")["description"])

    def test_signatures_are_text_and_nothing_is_accepted(self):
        self.run_import()
        self.assertIn("Signed: Phat (owner), 2026-01-03, approved in chat", self.risk("R-030")["justification"])
        self.assertEqual((self.risk("R-030")["treatment"], self.risk("R-031")["treatment"]), ("accept", "open"))
        self.assertIn("Signature: pending", self.risk("R-031")["justification"])
        self.assertFalse([path for _, path in self.server.calls if "acceptance" in path])

    def test_adr_number_in_a_heading_signs_no_risk(self):
        self.files(REGISTER.replace("Addendum 2026-01-03 (third, R-030)", "Addendum for ADR-001 (third, R-030)"), soa())
        self.assertEqual(self.run_import()[0], 0)
        self.assertNotIn("ADR-001", self.risk("R-001")["justification"])
        self.assertIn("ADR-001", self.risk("R-030")["justification"])

    def test_only_a_dated_owner_line_counts_without_a_block(self):
        self.old_blocks("R-002")
        for line, treatment, count in (("accept (owner, 2026-01-05)", "accept", 1),
                                       ("accept (owner to sign by 2027-01-01)", "open", 0)):
            with self.subTest(line):
                self.files(REGISTER.replace("accept, see [the policy](policies/backup-policy.md)", line), soa())
                self.assertIn(f"no signed block: {count}", self.run_import("--dry-run")[1])
                self.run_import()
                self.assertEqual(self.risk("R-001")["treatment"], treatment)

    def test_visible_token_prompt_is_refused(self):
        def visible(prompt):
            warnings.warn("echo is on", grc.getpass.GetPassWarning)
            return TOKEN
        with mock.patch.object(grc.getpass, "getpass", visible), self.assertRaisesRegex(grc.Stop, "cannot hide"):
            grc.read_token(None)

    def test_statuses_keep_their_meaning(self):
        self.run_import()
        self.assertEqual([self.control(n)["result"] for n in ("5.1", "5.2", "5.3", "5.4", "5.5", "5.6")],
                         ["compliant", "partially_compliant", "partially_compliant", "not_applicable", "non_compliant", "not_assessed"])
        self.assertIn("Status in the repo: Partial\n", self.control("5.2")["observation"])
        self.assertIn("Status in the repo: Partial (subset coverage)\n", self.control("5.3")["observation"])
        self.assertIn("Status in the repo: No evidence", self.control("5.6")["observation"])

    def test_second_import_writes_nothing(self):
        self.run_import()
        before = json.dumps(self.server.db)
        code, out = self.run_import()
        self.assertEqual((code, self.writes(), json.dumps(self.server.db)), (0, [], before))
        self.assertIn("risks: 0 created, 0 updated, 4 unchanged", out)
        self.assertIn("controls: 0 created, 0 updated, 93 unchanged", out)

    def test_changed_score_updates_one_risk(self):
        self.run_import()
        self.files(REGISTER.replace("| First | 10 | 3 |", "| First | 10 | 5 |").replace("residual L1 × I3 = 3", "residual L1 × I5 = 5"), soa())
        code, out = self.run_import()
        self.assertEqual((code, len(self.writes())), (0, 1), out)
        self.assertIn("updated R-001: description, current_impact", out)
        self.assertEqual(self.risk("R-001")["current_impact"], 4)

    def test_page_edit_is_overwritten_but_other_fields_stay(self):
        self.run_import()
        self.risk("R-001").update(treatment="avoid", strength_of_knowledge=2)
        self.control("5.6").update(result="compliant")
        self.run_import()
        self.assertEqual((self.risk("R-001")["treatment"], self.risk("R-001")["strength_of_knowledge"]), ("accept", 2))
        self.assertEqual(self.control("5.6")["result"], "not_assessed")

    def test_removed_risk_is_named_and_kept(self):
        self.run_import()
        gone = REGISTER.replace("| [R-002](#r-002) | Second | 8 | — | Closed 2026-01-02 (B-10) |\n", "")
        gone = gone.replace("### R-002\n**Second**\n- **Score**: inherent L2 × I4 = 8, residual L2 × I4 = 8\n", "")
        self.files(gone, soa())
        self.old_blocks("R-001")
        code, out = self.run_import()
        self.assertEqual((code, self.writes()), (3, []), out)
        self.assertIn("no longer in the repo: R-002", out)
        self.assertTrue(self.risk("R-002"))

    def test_broken_rows_stop_before_any_request(self):
        table = soa()
        cases = {
            "R-001": (REGISTER.replace("| First | 10 | 3 |", "| First | 10 | 4 |"), table),
            "R-030": (REGISTER.replace("| Third | 12 |", "| Third | 11 |"), table),
            "R-030 has 6": (REGISTER.replace("now L2 × I3 = 6", "now L2 × I3 = 6, then L3 × I2 = 6"), table),
            "R-031": (REGISTER.replace("9 | 6 | Accept |", "9 | 6 | Perhaps |"), table),
            "[R-031](#r-031)": (REGISTER.replace("9 | 6 | Accept |", "9 | 6 |"), table),
            "R-002": (REGISTER.replace("### R-002\n", ""), table),
            "Addendum 2026-01-03": (REGISTER.replace("(third, R-030)", "(third)"), table),
            "5.2": (REGISTER, table.replace("| Partial |", "| Partly |")),
            "8.34 Title": (REGISTER, table.replace("| Reason 8.34 |", "|")),
            "no row for 7.9": (REGISTER, re.sub(r"\| 7\.9 .*\n", "", table)),
            "5.6": (REGISTER, table.replace("| Reason 5.6 |", "|  |")),
        }
        for name, (register, controls) in cases.items():
            with self.subTest(name):
                self.files(register, controls)
                code, out = self.run_import()
                self.assertEqual((code, self.server.calls), (1, []), out)
                self.assertIn("STOP: ", out)
                self.assertIn(name, out)

    def test_double_in_the_tool_stops_before_a_write(self):
        self.run_import()
        self.server.db["risk-scenarios"].append({**self.risk("R-001"), "id": "copy"})
        code, out = self.run_import()
        self.assertEqual((code, self.writes()), (1, []))
        self.assertIn("R-001", out)

    def test_token_stays_here(self):
        code, out = self.run_import(url="http://192.168.1.20:8000/api")
        self.assertIn("the token must not leave this PC", out)
        self.token.chmod(0o644)
        self.assertIn("others can read it", self.run_import()[1])
        self.token = ROOT / "README.md"
        self.assertIn("outside the repo", self.run_import()[1])
        self.assertEqual(self.server.calls, [])

    def test_wrong_token_is_not_shown(self):
        self.token.write_text("wrong-token")
        code, out = self.run_import()
        self.assertEqual(code, 1)
        self.assertIn("token was not accepted", out)
        self.assertNotIn("wrong-token", out)


class FilesTest(unittest.TestCase):
    def test_pod_is_pinned_local_and_limited(self):
        pod = (ROOT / "grc/pod.yaml").read_text()
        images = re.findall(r"image: (\S+)", pod)
        self.assertEqual(len(images), 4)
        for image in images:
            self.assertRegex(image, r"^ghcr\.io/intuitem/ciso-assistant-community/\w+:v[\d.]+@sha256:[0-9a-f]{64}$")
        self.assertEqual(pod.count("imagePullPolicy: IfNotPresent"), 4)
        self.assertEqual(pod.count("hostPort"), pod.count("hostIP: 127.0.0.1"))
        self.assertEqual(sum(map(int, re.findall(r"memory: (\d+)Gi", pod))), 4)
        self.assertIn('{name: DJANGO_DEBUG, value: "False"}', pod)
        self.assertIn("restartPolicy: Never", pod)
        self.assertNotRegex(pod, r"(?i)qdrant|mcp|ENABLE_CHAT")

    def test_matrix_shows_the_product(self):
        text = (ROOT / "grc/risk-matrix.yaml").read_text()
        names = dict(re.findall(r'\{id: (\d+), abbreviation: "\d+", name: "(\d+)"', text))
        grid = [json.loads(row) for row in re.findall(r"^        - (\[.*\])$", text, re.M)]
        self.assertEqual([[int(names[str(cell)]) for cell in row] for row in grid],
                         [[likelihood * impact for impact in range(1, 6)] for likelihood in range(1, 6)])


if __name__ == "__main__":
    unittest.main()
