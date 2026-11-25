#!/usr/bin/env python3
"""Check that the NIST CSF profile and the ISO 27001 SoA still match the CIS assessment.

  scripts/compliance-sync.py --check   fail on drift (pre-push and CI)

Stdlib only, offline, check-only: it never rewrites the docs (re-derivation is a reviewed human step).
Fails if a CIS status quoted in docs/compliance/*.md differs from the assessment, or if a doc's summary
table does not match the counts of its own table (same roll-up rules as the docs' Method sections).
"""
import importlib.util
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPLIANCE = ROOT / "docs" / "compliance"
QUOTED = re.compile(r"(?<![\d.])(\d{1,2}\.\d{1,2}) (✅|🟡|❌|➖)")

# Reuse evidence-index.py's assessment parser, so both read the CIS table the same way
sys.dont_write_bytecode = True  # importing it must not leave scripts/__pycache__ behind
_spec = importlib.util.spec_from_file_location("evidence_index", ROOT / "scripts" / "evidence-index.py")
ei = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ei)
cells = ei.cells


def rollup(links):
    """links: [(status, relationship)] → the docs' roll-up category."""
    live = [(s, r) for s, r in links if s != "➖"]
    if not live:
        return "na"
    if all(s == "✅" for s, _ in live):
        return "impl" if any(r in ("Equivalent", "Superset") for _, r in links) else "subset"
    if all(s == "❌" for s, _ in live):
        return "notimpl"
    return "partial"


def quoted(path, cis):
    """Every 'X.Y <status>' in the doc, plus NIST appendix rows '| X.Y Title | <status> |'."""
    errors = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        pairs = QUOTED.findall(line)
        m = re.match(r"^\| (\d{1,2}\.\d{1,2}) [A-Z][^|]* \| (✅|🟡|❌|➖) \|", line)
        if m:
            pairs.append(m.groups())
        for sid, st in pairs:
            if sid in cis and cis[sid] != st:
                errors.append(f"{path.name}:{n}: CIS {sid} quoted as {st}, assessment says {cis[sid]}")
    return errors


def nist(path):
    text = path.read_text()
    table = text.split("\n## Current Profile\n")[1].split("\n## ")[0]
    got = Counter()
    for line in table.splitlines():
        c = cells(line) if line.startswith("| ") else []
        if len(c) != 8 or not c[2].startswith("**"):
            continue
        if c[4] == "—":
            kind = "noev"
        else:
            rel = dict(re.findall(r"(\d+\.\d+) \(([A-Za-z]+)", c[3]))
            kind = rollup([(st, rel.get(sid, "")) for sid, st in QUOTED.findall(c[4])])
        got[c[0], kind] += 1
        got[c[0], "all"] += 1
    assert sum(v for (_, k), v in got.items() if k == "all") == 106, "expected 106 Subcategories"
    errors, checked = [], 0
    summary = text.split("\n## Current Profile summary\n")[1].split("\n## ")[0]
    for line in summary.splitlines():
        c = [x.strip("*") for x in cells(line)] if line.startswith("| ") else []
        if len(c) != 9 or not c[1].isdigit():
            continue
        checked += 1
        fns = sorted({f for f, _ in got}) if c[0] == "Total" else [c[0].split(" (")[0]]
        n = lambda k: sum(got[f, k] for f in fns)
        want = [n("all"), n("impl"), n("partial"), n("subset"), n("na"), n("noev")]
        want = [str(x) for x in want] + [f"{want[1]}/{want[0]}", f"{want[1]}/{want[0] - want[5]}"]
        if c[1:] != want:
            errors.append(f"{path.name}: summary row '{c[0]}' is {c[1:]}, its table gives {want}")
    assert checked == 7, f"{path.name}: expected 7 summary rows (6 Functions + Total), read {checked}"
    return errors


ISO_KIND = [("Implemented", "impl"), ("Partial (subset coverage)", "subset"), ("Partial", "partial"),
            ("Not implemented (risk accepted)", "notimpl"), ("No evidence", "noev"), ("N/A", "na")]


def iso(path):
    text = path.read_text()
    table = text.split("\n## Statement of Applicability\n")[1]
    got = Counter()
    for line in table.splitlines():
        c = cells(line) if line.startswith("| ") else []
        if len(c) != 7 or not re.match(r"\d\.\d+ ", c[0]):
            continue
        theme = c[0].split(".")[0]
        kind = "na" if c[1] == "N" else next((k for p, k in ISO_KIND if c[4].startswith(p)), "unknown:" + c[4])
        got[theme, kind] += 1
        got[theme, "all"] += 1
        got[theme, "app"] += c[1] == "Y"
    assert sum(v for (_, k), v in got.items() if k == "all") == 93, "expected 93 Annex A controls"
    errors = [f"{path.name}: unknown status '{k[6:]}'" for (_, k) in got if k.startswith("unknown:")]
    summary, checked = text.split("\n## Summary\n")[1].split("\n## ")[0], 0
    for line in summary.splitlines():
        c = [x.strip("*") for x in cells(line)] if line.startswith("| ") else []
        if len(c) != 9 or not c[1].isdigit():
            continue
        checked += 1
        themes = ["5", "6", "7", "8"] if c[0] == "Total" else [c[0].split()[0]]
        want = [str(sum(got[t, k] for t in themes)) for k in ("all", "app", "impl", "partial", "subset", "notimpl", "noev", "na")]
        if c[1:] != want:
            errors.append(f"{path.name}: summary row '{c[0]}' is {c[1:]}, its table gives {want}")
    assert checked == 5, f"{path.name}: expected 5 summary rows (4 themes + Total), read {checked}"
    return errors


def main():
    rows = ei.parse()[0]
    cis = {r["id"]: r["status"] for r in rows}
    assert len(cis) == 56, f"expected 56 safeguards, got {len(cis)}"
    assert rollup([("✅", "Subset"), ("➖", "")]) == "subset" and rollup([("✅", "Equivalent")]) == "impl"
    assert rollup([("✅", "Subset"), ("🟡", "Subset")]) == "partial" and rollup([("➖", "")]) == "na"
    nist_doc, iso_doc = COMPLIANCE / "nist-csf-2.0-profile.md", COMPLIANCE / "iso27001-soa.md"
    errors = quoted(nist_doc, cis) + quoted(iso_doc, cis) + nist(nist_doc) + iso(iso_doc)
    for e in errors:
        print(e, file=sys.stderr)
    if errors:
        print("compliance docs drifted from the CIS assessment: re-derive them (reviewed step), then commit", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
