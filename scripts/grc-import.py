#!/usr/bin/env python3
"""One-way copy of the risk register and the ISO 27001 SoA into CISO Assistant (ADR-032, B-131).

Usage: scripts/grc-import.py --dry-run      read both files, print counts, no network
       scripts/grc-import.py [--token-file FILE]
The token comes from a hidden prompt, or from a file outside this repo that only you can read.

Risks match on their R-number, controls on their Annex A number, so a second run updates and never doubles.
The repo wins: an edit in the web page to a field listed in RISK_FIELDS or CONTROL_FIELDS is overwritten.
Nothing is deleted and no risk acceptance is created: signatures are copied as text.
Exit codes: 0 done, 1 stopped (the message names the row), 3 done, but the tool still holds a risk that left the repo.
"""
import argparse
import getpass
import json
import re
import sys
import urllib.error
import urllib.request
import warnings
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlencode, urljoin, urlsplit

ROOT = Path(__file__).resolve().parent.parent
BLOB = "https://github.com/ixphat/homelab-iac/blob/main/docs/"
REGISTER, SOA = "docs/risk-register.md", "docs/compliance/iso27001-soa.md"
MATRIX_FILE = "grc/risk-matrix.yaml"
MATRIX_URN = "urn:homelab:risk:matrix:homelab-5x5"
ISO_LIBRARY = "urn:intuitem:risk:library:iso27001-2022"
ISO_FRAMEWORK = "urn:intuitem:risk:framework:iso27001-2022"
ANNEX_A = {5: 37, 6: 8, 7: 14, 8: 34}
RISK_FIELDS = ("name", "description", "treatment", "justification",
               "inherent_proba", "inherent_impact", "current_proba", "current_impact")
CONTROL_FIELDS = ("result", "observation")
ENTRY_ONLY = "No separate signature;"
RESULTS = {
    "Implemented": "compliant",
    "Partial": "partially_compliant",
    "Partial (subset coverage)": "partially_compliant",
    "Not implemented (risk accepted)": "non_compliant",
    "N/A": "not_applicable",
}
# Signed blocks whose heading names no risk; their text is final, so the list is too (ADR-032 #6)
OLD_BLOCKS = {
    "Risk acceptance": [f"R-{n:03d}" for n in range(1, 27)],
    "Addendum 2026-11-15": ["R-027", "R-028", "R-029"],
    "Addendum 2026-11-16": ["R-030"],
    "Addendum 2026-11-17 (router swap)": ["R-026", "R-032", "R-033", "R-034"],
    "Addendum 2026-11-17 (second admin PC)": ["R-028"],
}


class Stop(Exception):
    pass


def section(text, title, source):
    match = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not match:
        raise Stop(f"{source}: section '## {title}' not found")
    return match[1]


def table(text, columns, source):
    lines = [line for line in text.splitlines() if line.startswith("|")]
    for line in lines[2:]:
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) != columns or not line.rstrip().endswith("|"):
            raise Stop(f"{source}: row '{line[:60]}' has {len(cells)} cells, expected {columns}")
        yield cells


def absolute_links(text, page):
    return re.sub(r"\]\((?!https?://)([^)\s]+)\)", lambda m: f"]({urljoin(BLOB + page, m[1])})", text)


def blocks(text):
    """Every block after '## Risks': entries (R-number -> text) and signed blocks (heading -> text)."""
    start = re.search(r"^## Risks\n", text, re.M)
    if not start:
        raise Stop(f"{REGISTER}: section '## Risks' not found")
    entries, signed = {}, {}
    for part in re.split(r"^##+ ", text[start.end():], flags=re.M)[1:]:
        heading, body = part.split("\n", 1)
        heading = heading.strip()
        kind = entries if re.fullmatch(r"R-\d{3}", heading) else signed if re.match(r"Risk acceptance$|Addendum ", heading) else None
        if kind is None or heading in kind:
            raise Stop(f"{REGISTER}: heading '{heading}' is not a new risk or addendum")
        kind[heading] = body.strip()
    return entries, signed


def signatures(signed):
    """R-number -> [(signed, text)], oldest first."""
    found = {}
    for heading, body in signed.items():
        line = re.findall(r"^(Signed|Signature): (.+)$", body, re.M)
        if not line:
            raise Stop(f"{REGISTER}: '{heading}' has no signature line")
        ids = [f"R-{n:03d}" for first, last in re.findall(r"\bR-(\d{3})(?:–R-(\d{3}))?", heading)
               for n in range(int(first), int(last or first) + 1)] or OLD_BLOCKS.get(heading)
        if not ids:
            raise Stop(f"{REGISTER}: heading '{heading}' names no risk")
        for risk in ids:
            found.setdefault(risk, []).append((line[-1][0] == "Signed", f"{line[-1][0]}: {line[-1][1]} ({heading})"))
    return found


def current_pair(risk, entry, score):
    """L and I behind the summary's residual score: the only pair from the Score line on that gives this score."""
    line = re.search(r"residual L([1-5]) × I([1-5]) = (\d+)", entry)
    if not line:
        raise Stop(f"{REGISTER}: {risk} has no 'residual L × I = n' on its Score line")
    pairs = {(int(a), int(b)) for a, b in re.findall(r"L([1-5]) × I([1-5])", entry[line.start():]) if int(a) * int(b) == score}
    if len(pairs) != 1:
        raise Stop(f"{REGISTER}: {risk} has {score} in the summary, but its entry has {len(pairs)} L × I pairs for that (Score line: {line[0]})")
    return pairs.pop()


def treatment_of(risk, treatment, signed):
    if treatment.startswith("Closed "):
        return "cancelled"
    if re.search(r"\baccept", treatment, re.I):
        return "accept" if signed else "open"
    if treatment.startswith("Mitigat"):
        return "mitigate"
    if treatment.startswith("Proposed "):
        return "open"
    raise Stop(f"{REGISTER}: {risk} has an unknown treatment '{treatment}'")


def read_risks(root):
    text = (root / REGISTER).read_text(encoding="utf-8")
    entries, signed = blocks(text)
    signed_by = signatures(signed)
    risks = {}
    for cells in table(section(text, "Summary", REGISTER), 5, REGISTER):
        link, name, inherent, residual, treatment = cells
        number = re.fullmatch(r"\[(R-\d{3})\]\(#r-\d{3}\)", link)
        if not number or number[1] in risks:
            raise Stop(f"{REGISTER}: summary row '{link} | {name[:40]}' has no new R-number")
        risk = number[1]
        entry = entries.get(risk)
        if entry is None:
            raise Stop(f"{REGISTER}: {risk} is in the summary, but has no entry")
        first = re.search(r"inherent L([1-5]) × I([1-5]) = (\d+)", entry)
        if not first or not int(first[1]) * int(first[2]) == int(first[3]) or first[3] != inherent:
            raise Stop(f"{REGISTER}: {risk} has {inherent} as inherent score in the summary, but its entry differs")
        closed = treatment.startswith("Closed ")
        if closed != (residual == "—") or not (closed or residual.isdigit()):
            raise Stop(f"{REGISTER}: {risk} has residual '{residual}' with treatment '{treatment}'")
        now = (0, 0) if closed else current_pair(risk, entry, int(residual))
        signs = signed_by.pop(risk, [])
        own = re.search(r"^- \*\*Treatment\*\*: .*\(owner(?:,| decision in chat) \d{4}-\d{2}-\d{2}\b.*$", entry, re.M)
        if not signs and own:
            signs = [(True, f"{ENTRY_ONLY} the entry says: {own[0][2:]}")]
        lines = [line for _, line in reversed(signs)] or ["No signature in the register."]
        justification = "\n\n".join([f"Treatment in the register: {treatment}", *lines])
        page = f"{BLOB}risk-register.md#{risk.lower()}"
        risks[risk] = {
            "name": name,
            "description": f"Source: [{risk} in the risk register]({page})\n\n" + absolute_links(entry, "risk-register.md"),
            "treatment": treatment_of(risk, treatment, bool(signs) and all(ok for ok, _ in signs)),
            "justification": absolute_links(justification, "risk-register.md"),
            "inherent_proba": int(first[1]) - 1,
            "inherent_impact": int(first[2]) - 1,
            "current_proba": now[0] - 1,
            "current_impact": now[1] - 1,
        }
        for field, limit in (("name", 200), ("justification", 2000)):
            if not 0 < len(risks[risk][field]) <= limit:
                raise Stop(f"{REGISTER}: {risk} has a {field} of {len(risks[risk][field])} characters, the tool takes 1 to {limit}")
    for left, where in ((entries.keys() - risks.keys(), "has an entry, but no summary row"),
                        (signed_by.keys(), "is named in a signature, but not in the summary")):
        if left:
            raise Stop(f"{REGISTER}: {min(left)} {where}")
    return risks


def read_controls(root):
    text = (root / SOA).read_text(encoding="utf-8")
    expected = [f"{theme}.{n}" for theme, last in ANNEX_A.items() for n in range(1, last + 1)]
    controls = {}
    for cells in table(section(text, "Statement of Applicability", SOA), 7, SOA):
        control, applicable, reason, safeguards, status, evidence, linked = cells
        number = control.split(" ", 1)[0]
        if number not in expected or number in controls:
            raise Stop(f"{SOA}: row '{control[:60]}' has no new Annex A number")
        result = "not_assessed" if status.startswith("No evidence") else RESULTS.get(status)
        if not result:
            raise Stop(f"{SOA}: {number} has an unknown status '{status}'")
        if not reason or applicable not in ("Y", "N") or (applicable == "N") != (result == "not_applicable"):
            raise Stop(f"{SOA}: {number} has applicable '{applicable}' with status '{status}' and reason '{reason[:40]}'")
        observation = "\n\n".join([
            reason, f"Status in the repo: {status}", f"CIS IG1 safeguards: {safeguards}",
            f"Evidence: {evidence}", f"Risks: {linked}", f"Source: [Statement of Applicability]({BLOB}compliance/iso27001-soa.md)"])
        controls[number] = {"result": result, "observation": absolute_links(observation, "compliance/iso27001-soa.md")}
    missing = [number for number in expected if number not in controls]
    if missing:
        raise Stop(f"{SOA}: no row for {', '.join(missing)}")
    return controls


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Api:
    def __init__(self, base, token):
        self.base, self.token = base.rstrip("/"), token
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)

    def call(self, method, path, body=None, headers=None, row=""):
        data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
        request = urllib.request.Request(f"{self.base}/{path}", data=data, method=method, headers={
            "Authorization": f"Token {self.token}", "Content-Type": "application/json", **(headers or {})})
        where = f"{row}: " if row else ""
        try:
            with self.opener.open(request, timeout=300) as answer:
                return json.loads(answer.read() or b"null")
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                raise Stop(f"{where}the token was not accepted for {method} {path} ({error.code})") from None
            raise Stop(f"{where}{method} {path} answered {error.code}: {error.read(300).decode(errors='replace')}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise Stop(f"{where}{method} {path} failed: {error}") from None

    def list(self, path, **filters):
        rows = []
        while True:
            page = self.call("GET", f"{path}/?{urlencode({**filters, 'limit': 500, 'offset': len(rows)})}")
            rows += page["results"]
            if len(rows) >= page["count"] or not page["results"]:
                return rows

    def one(self, path, field, value, create=None, **filters):
        found = [row for row in self.list(path, **filters) if row.get(field) == value]
        if len(found) > 1:
            raise Stop(f"{path}: {len(found)} objects with {field} '{value}'; delete the extra ones in the web page")
        if found or create is None:
            return found[0]["id"] if found else None
        return self.call("POST", f"{path}/", {field: value, **create})["id"]


def plain(value):
    return value["value"] if isinstance(value, dict) else value or ""


def index(rows, number_of, what):
    found = {}
    for row in rows:
        number = number_of(row)
        if number in found:
            raise Stop(f"{number}: the tool holds this {what} twice; delete one in the web page")
        if number:
            found[number] = row
    return found


def write(api, path, wanted, existing, fields, create=None):
    done = Counter()
    for number, values in wanted.items():
        row = existing.get(number)
        if row is None:
            if create is None:
                raise Stop(f"{number}: not in the tool's framework")
            api.call("POST", f"{path}/", {"ref_id": number, **create, **values}, row=number)
            done["created"] += 1
            continue
        changed = {field: values[field] for field in fields if plain(row.get(field)) != values[field]}
        if changed:
            api.call("PATCH", f"{path}/{row['id']}/", changed, row=number)
            print(f"  updated {number}: {', '.join(changed)}")
        done["updated" if changed else "unchanged"] += 1
    return ", ".join(f"{done[word]} {word}" for word in ("created", "updated", "unchanged"))


def import_all(api, root, risks, controls):
    folder = api.one("folders", "name", "Homelab", create={})
    if not api.one("risk-matrices", "urn", MATRIX_URN):
        api.call("POST", "stored-libraries/upload/", (root / MATRIX_FILE).read_bytes(), {
            "Content-Type": "application/octet-stream", "Content-Disposition": "attachment; filename=risk-matrix.yaml"})
    if not api.one("frameworks", "urn", ISO_FRAMEWORK):
        api.call("POST", f"stored-libraries/{quote(ISO_LIBRARY)}/import/", {})
    matrix = api.one("risk-matrices", "urn", MATRIX_URN)
    framework = api.one("frameworks", "urn", ISO_FRAMEWORK)
    if not matrix or not framework:
        raise Stop("the risk matrix or the ISO 27001 framework did not load; see Libraries in the web page")
    register = api.one("risk-assessments", "ref_id", "HOMELAB-RISKS", {
        "name": "Homelab risk register", "folder": folder, "risk_matrix": matrix}, folder=folder)
    audit = api.one("compliance-assessments", "ref_id", "HOMELAB-SOA", {
        "name": "Homelab ISO 27001 SoA", "folder": folder, "framework": framework,
        "selected_implementation_groups": ["SoA"]}, folder=folder)

    def scenarios():
        return index(api.list("risk-scenarios", risk_assessment=register),
                     lambda row: row["ref_id"] if re.fullmatch(r"R-\d{3}", row.get("ref_id") or "") else None, "risk")

    def requirements():
        return index(api.list("requirement-assessments", compliance_assessment=audit),
                     lambda row: (re.fullmatch(r"A\.(\d\.\d+)", row["requirement"].get("ref_id") or "") or [None, None])[1], "control")

    in_tool, in_audit = scenarios(), requirements()
    print("risks:", write(api, "risk-scenarios", risks, in_tool, RISK_FIELDS, {"risk_assessment": register}))
    print("controls:", write(api, "requirement-assessments", controls, in_audit, CONTROL_FIELDS))
    after = scenarios()
    if not risks.keys() <= after.keys():
        raise Stop(f"{min(risks.keys() - after.keys())}: written, but not found afterwards")
    print(f"in the tool now: {len(after)} risks, {len(requirements())} controls")
    return sorted(after.keys() - risks.keys())


def read_token(path):
    if not path:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                token = getpass.getpass("API token (hidden): ")
            except getpass.GetPassWarning:
                raise Stop("this terminal cannot hide the token; use --token-file") from None
    else:
        file = Path(path).expanduser().resolve()
        if file.is_relative_to(ROOT):
            raise Stop("the token file must be outside the repo")
        if not file.is_file() or file.stat().st_mode & 0o077:
            raise Stop("the token file is missing, or others can read it (chmod 600)")
        token = file.read_text(encoding="utf-8")
    if not re.fullmatch(r"\S+", token.strip()):
        raise Stop("the token is empty or has a space in it")
    return token.strip()


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="print counts, no network")
    parser.add_argument("--token-file", help="file outside the repo, mode 600")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api", help="API on this PC")
    args = parser.parse_args(argv)
    try:
        risks, controls = read_risks(root), read_controls(root)
        if args.dry_run:
            unsigned = sum("No signature in the register." in risk["justification"] for risk in risks.values())
            print(f"risks: {len(risks)}", dict(Counter(risk["treatment"] for risk in risks.values())), f"without signature: {unsigned}")
            entry_only = sum(risk["treatment"] == "accept" and ENTRY_ONLY in risk["justification"] for risk in risks.values())
            print(f"accepted by the owner's dated line in the entry, no signed block: {entry_only}")
            print(f"controls: {len(controls)}", dict(Counter(control["result"] for control in controls.values())))
            return 0
        if urlsplit(args.url).scheme != "http" or urlsplit(args.url).hostname not in ("127.0.0.1", "localhost"):
            raise Stop("only http://127.0.0.1 or http://localhost: the token must not leave this PC")
        gone = import_all(Api(args.url, read_token(args.token_file)), root, risks, controls)
    except (Stop, OSError) as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 1
    if gone:
        print(f"In the tool, but no longer in the repo: {', '.join(gone)}. Delete them in the web page.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
