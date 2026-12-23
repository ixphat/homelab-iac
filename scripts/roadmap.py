#!/usr/bin/env python3
"""Build docs/roadmap.md: every open item with a date, and the recurring checkups, read from the docs.

  scripts/roadmap.py           write the file (as of today)
  scripts/roadmap.py --as-of D write it as of day D (YYYY-MM-DD), to test the Overdue section
  scripts/roadmap.py --check   fail if the committed file differs (CI); re-renders with the file's own
                               "As of" date, so the check only fails when a source changes

Stdlib only, offline. Sources: open backlog rows (cis-ig1-assessment.md), open risks in the risk-register
summary, "next review" lines at the top of each doc, tabletop/test start dates, open ADRs, and cadence
headings/bullets in the policy docs and runbooks. Every row links to the section it came from.
"""
import datetime as dt
import importlib
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # an untracked __pycache__ makes the CM-01 guard refuse host runs
anchors = importlib.import_module("check-md-links").anchors
ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = DOCS / "roadmap.md"
DATE = r"(\d{4}-\d\d-\d\d)"
# A due date is a date right after one of these words; other dates in a row are history
DUE = re.compile(r"\b(after|by|before|until|expires?|expiring|target|due|review)\s+(?:on\s+|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?\**" + DATE, re.I)
CADENCE = ["daily", "weekly", "monthly", "quarterly", "yearly"]
CAD = r"(daily|weekly|monthly|quarterly|yearly|once a year)"
# An ADR is open while its status says so; "proposed" only as the current status word, not in a history note
ADR_OPEN = r"(?i)^- Status: proposed|not installed|not built|not deployed|behind `|enable after"
GENERATED = {"roadmap.md", "evidence-index.md", "software-inventory.md"}
# What the owner asked to see; missing ones go to "Needs a source" instead of being made up
EXPECT = [
    ("Exceptions R-041–R-042 expiry", r"R-041"),
    ("R-044 exception expiry / B-35 decision", r"R-044"),
    ("Quarterly review", r"risk-register\.md.*review|review.*risk-register"),
    ("Yearly tabletop", r"(?i)tabletop"),
    ("ADR-009 Renovate install", r"ADR-009"),
    ("Daily homelab-check", r"homelab-check"),
    ("Monthly vulnerability check", r"(?i)monthly.*vulnerab|vulnerab.*monthly"),
]


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def plain(text, n=110):
    """One line of markdown as short plain text, safe inside a table cell."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*`~#]", "", text).replace("|", "/").strip(" -:.")
    text = re.sub(r"\s+", " ", text)
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "…"


def src(path, line):
    rel = path.relative_to(DOCS).as_posix()
    section = [a for a, n in anchors(path).items() if n <= line][-1]
    return f"[{rel}]({rel}#{section})"


def first_due(text):
    # F-09: the earliest deadline wins; an "after" (start) date counts only when the row has no deadline
    found = list(DUE.finditer(text))
    deadlines = [m for m in found if m.group(1).lower() != "after"]
    m = min(deadlines or found, key=lambda m: m.group(2), default=None)
    return (m.group(2), m.group(1).lower()) if m else (None, None)


def backlog():
    path = DOCS / "cis-ig1-assessment.md"
    for i, line in enumerate(path.read_text().splitlines(), 1):
        c = cells(line) if line.startswith("| B-") else []
        if len(c) == 4:
            status = re.match(r"\*\*(.+?)\*\*", c[1])
            status = plain(status.group(1), 70) if status else "Open"
            text = c[1].split("Original: ", 1)[-1]  # done/applied rows keep the original wording after this
            date, kind = first_due(" ".join(c[1:]))
            yield date, kind, f"{c[0]}: {plain(text, 90)}", status, src(path, i)


def risks():
    path = DOCS / "risk-register.md"
    undated = 0
    for line in path.read_text().splitlines():
        c = cells(line) if line.startswith("| [R-") else []
        if len(c) != 5 or c[4].startswith("Closed"):
            continue
        rid = re.search(r"R-\d+", c[0]).group(0)
        source = f"[{path.name}]({path.name}#{rid.lower()})"
        m = re.search(r"\b(expires|target|review) " + DATE, c[4])
        if m:
            yield m.group(2), m.group(1), f"{rid}: {plain(c[1], 90)}", c[4], source
        elif re.search(r"(?i)fix", c[4]):
            yield None, None, f"{rid}: {plain(c[1], 90)}", c[4], source
        else:
            undated += 1
    yield "undated", undated, None, None, None


def reviews():
    """'Next review' near the top of a doc; one row per date, one link per doc."""
    by_date = {}
    for path in sorted(DOCS.rglob("*.md")):
        if path.name in GENERATED or "evidence" in path.parts:
            continue
        for i, line in enumerate(path.read_text().splitlines()[:5], 1):
            m = re.search(r"(?i)next review:?\s*\**(?:is\s+)?" + DATE, line) or re.search(r"(?i)\(next " + DATE, line)
            if m:
                by_date.setdefault(m.group(1), []).append((path, i))
    for date, srcs in sorted(by_date.items()):
        names = ", ".join(p.stem for p, _ in srcs)
        yield date, "review", f"Review: {names}", "Scheduled", ", ".join(src(p, i) for p, i in srcs)


def first_runs():
    """'first by <date>' / 'first run due <date>' / 'next <thing> by <date>' in policy docs and incident reports (not the compliance mappings)."""
    for path in sorted(DOCS.rglob("*.md")):
        if path.name in GENERATED or "compliance" in path.parts or "evidence" in path.parts:
            continue
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines, 1):
            m = re.search(r"(?i)\b(first (?:run due|by)|next [\w ]{1,30}? by) \**" + DATE, line)
            if m:
                nxt = m.group(1).lower().startswith("next")
                head = next((plain(h) for h in reversed(lines[:i]) if h.startswith("#")), path.stem)
                label = plain(cells(line)[1]) if line.startswith("|") else head
                yield m.group(2), "next by" if nxt else "first by", label, "Due" if nxt else "Not yet run", src(path, i)


def adrs():
    for path in sorted((DOCS / "decisions").glob("ADR-*.md")):
        lines = path.read_text().splitlines()
        status = next(((i, l) for i, l in enumerate(lines, 1) if l.startswith("- Status")), None)
        if not status or not re.search(ADR_OPEN, status[1]):
            continue
        title = plain(lines[0].split(":", 1)[-1], 80)
        found = [(i, *first_due(l)) for i, l in enumerate(lines, 1) if (l.startswith("#") or l.startswith("- Status")) and first_due(l)[0]]
        i, date, kind = found[0] if found else (status[0], None, None)
        yield date, kind, f"{re.match(r'ADR-\d+', path.stem).group(0)}: {title}", plain(status[1].split(":", 1)[1], 70), src(path, i)


def checkups():
    """Cadence headings, bullets and paragraphs in policy docs and standing runbooks (not dated one-off runbooks or ADRs)."""
    rows = []
    for path in sorted(DOCS.rglob("*.md")):
        if path.name in GENERATED | {"risk-register.md", "cis-ig1-assessment.md"}:
            continue
        if {"evidence", "decisions", "compliance", "incidents", "vuln-triage"} & set(path.parts):
            continue
        if re.search(r"\d{4}-\d\d-\d\d", path.stem):
            continue
        lines = path.read_text().splitlines()
        head, head_listed = path.stem, False
        for i, line in enumerate(lines, 1):
            if line.startswith("#"):
                head, head_listed = plain(line), False
            elif head_listed:
                continue  # the section's heading already names the cadence
            patterns = [
                r"#+ .*\b" + CAD,  # heading: "## 1.2 Unauthorized devices (quarterly)"
                r"- \*\*" + CAD,  # bullet: "- **Monthly, owner, ~30 min**"
                CAD + r"\b",  # paragraph: "Quarterly, with the restore test"
                r"- (?=.*`[\w-]+-check`).*?\b" + CAD,  # timer: "daily check (`homelab-check` on pve)"
                r"- \*\*Review\*\* " + CAD,  # "- **Review** quarterly"
            ]
            if i <= 5:
                patterns.append(r".*\bReview: " + CAD)  # doc header: "Review: quarterly"
            m = next((m for p in patterns if (m := re.match(p, line, re.I))), None)
            if not m:
                continue
            head_listed = line.startswith("#")
            cad = m.group(1).lower().replace("once a year", "yearly")
            label = plain(line) if line.startswith("#") else f"{head}: {plain(line, 90)}"
            rows.append((CADENCE.index(cad), cad, label, src(path, i)))
    return sorted(rows, key=lambda r: (r[0], r[3]))


def render(asof):
    items, undated = [], 0
    for gen in (backlog(), risks(), reviews(), first_runs(), adrs()):
        for row in gen:
            if row[0] == "undated":
                undated = row[1]
            else:
                items.append(row)
    soon = asof + dt.timedelta(days=14)
    sections = {"Overdue": [], "Next 14 days": [], "Later": [], "No date": []}
    for date, kind, item, status, source in items:
        if not date:
            sections["No date"].append((item, status, source))
            continue
        d = dt.date.fromisoformat(date)
        # "after" is a start date, not a deadline: once passed, the item can start, so it is not overdue
        key = "Overdue" if d < asof and kind != "after" else "Next 14 days" if d <= soon else "Later"
        sections[key].append((f"{kind} {date}", item, status, source))
    out = [
        "# Roadmap: open items and checkups",
        "",
        "<!-- Generated by scripts/roadmap.py from the backlog, risk register, ADRs, policy docs and runbooks. Do not edit; CI runs --check. -->",
        "",
        f"As of **{asof}**. Every row links to the section it came from; change the source, then run `scripts/roadmap.py`. "
        "Dates are the due words in the source (expires, target, review, after, by, first by); a row without one is under *No date*. "
        "A passed *after* date means the item can start now, so it stays under *Next 14 days*.",
        "",
    ]
    for name, rows in sections.items():
        out += [f"## {name}", ""]
        if not rows:
            out += ["None.", ""]
            continue
        if name == "No date":
            out += ["| Item | Status | Source |", "|---|---|---|"]
            out += [f"| {i} | {plain(s, 80)} | {so} |" for i, s, so in rows]
        else:
            out += ["| Date | Item | Status | Source |", "|---|---|---|---|"]
            out += [f"| {d} | {i} | {plain(s, 80)} | {so} |" for d, i, s, so in sorted(rows)]
        out.append("")
    out += [f"{undated} more open risks are accepted with no date of their own; they come up in the quarterly review "
            "([risk register summary](risk-register.md#summary)).", ""]
    out += ["## Checkups", "", "| Cadence | Checkup | Source |", "|---|---|---|"]
    out += [f"| {c} | {label} | {so} |" for _, c, label, so in checkups()]
    body = "\n".join(out)
    missing = [name for name, pat in EXPECT if not re.search(pat, body)]
    out += ["", "## Needs a source", ""]
    out += [f"- {m}: no line in the repo found by the rules above" for m in missing] or ["None: every expected item has a source line."]
    return "\n".join(out) + "\n"


def main():
    assert first_due("Opened 2026-11-21, expires on 2027-11-16, after Thu 2026-11-26") == ("2027-11-16", "expires")
    assert first_due("Left: run after 2026-11-26 06:14") == ("2026-11-26", "after")
    assert first_due("Done 2026-11-23 (E-119)") == (None, None)
    assert plain("**a** | [b](c.md) `d`") == "a / b d"
    assert not re.search(ADR_OPEN, "- Status: Accepted 2026-11-24: built. Was Proposed")
    assert re.search(ADR_OPEN, "- Status: proposed (design only)")
    if "--check" in sys.argv:
        m = re.search(r"As of \*\*" + DATE, OUT.read_text()) if OUT.exists() else None
        if not m or OUT.read_text() != render(dt.date.fromisoformat(m.group(1))):
            print("docs/roadmap.md is out of date: run scripts/roadmap.py and commit it", file=sys.stderr)
            return 1
        return 0
    asof = sys.argv[sys.argv.index("--as-of") + 1] if "--as-of" in sys.argv else None
    OUT.write_text(render(dt.date.fromisoformat(asof) if asof else dt.date.today()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
