#!/usr/bin/env python3
"""Comment ratchet (E-172): no file may gain a comment that carries no record ID or tool directive.

Counts, per tracked file, the comments that carry no record or control ID (IDS) and are not exactly one
tool directive in its tool's syntax (DIRECTIVE: shebang, shellcheck, noqa, checkov:skip=CKV..., renovate:,
gitleaks:allow, "Managed by Ansible" header, Renovate "# vX.Y.Z"), and compares them with
scripts/comment-ratchet.baseline ("count<TAB>path"). Fails when a file's count is above its baseline
or a file missing from it has any; then prints those comments. A count below its baseline only warns.
A framework reference counts only with a control number (CIS 7.3, NIST PR.AA-01, ISO A.8.9,
ITGC-CM-01). A directive followed by any other text is an ordinary comment.
Always fails, whatever the baseline: a "shortcut:" comment without a B-nn ID, and a B-, E-, R-, ADR- or
INC- ID with no row or file in docs/ (RECORDS); an ID held for later (ADR-015) gets its record before code cites it.

--update lowers the baseline to the current counts and drops files at 0; it never raises a line or
adds a file; only a missing baseline file is created from the current counts. Raising a line is a
hand edit of the baseline, justified in that commit's message.

Comments: '#' or '//' at line start or after a blank, outside quotes; Jinja {#...#} in *.j2 and ansible/**/*.yml;
/* */ (also Go template {{/* */}}) in BLOCK files, and only that in CSS (a '#' there is a colour); each non-empty line of a multi-line comment counts.
Limits: heredocs and multi-line strings are not tracked; a '#' line inside one counts.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

BASELINE = "scripts/comment-ratchet.baseline"
EXCLUDE = re.compile(
    r"^docs/|\.md$|(^|/)LICENSE|dashboards-upstream/|software-baseline/|^scripts/comment-ratchet\.baseline$"
    r"|\.terraform\.lock\.hcl$|^ansible/roles/terminal/files/(ansible|checkov|graphify)\.txt$|\.(png|ico|pem|crt|json|tfstate|sum|mod)$"
)
SLASH = re.compile(r"(\.alloy(\.j2)?|\.go|/20auto-upgrades|/52homelab-security)$")
BLOCK = re.compile(r"\.(css|js|go|alloy|tmpl|tf|hcl)(\.j2)?$")
JINJA_FILE = re.compile(r"\.j2$|^ansible/.*\.yml$")
IDS = re.compile(
    r"\b(?:ADR|INC|CM|HL|[EBRAF])-\d+|\bCIS \d+\.\d+|\bNIST(?: CSF(?: 2\.0)?)? [A-Z]{2}\.[A-Z]{2}-\d+"
    r"|\bISO(?: 27001(?::2022)?)? A\.\d+(?:\.\d+)*|\bITGC-[A-Z]{2}-\d+"
)
DIRECTIVE = re.compile(
    r"#!/[\w/.-]+(?: [\w.-]+)?"
    r"|(?:#|//)? *(?:shellcheck (?:(?:disable|enable)=SC\d{4}(?:,SC\d{4})*|(?:source|shell)=\S+)"
    r"|noqa(?:: (?:[A-Z]+\d+(?:, ?[A-Z]+\d+)*|[a-z]+(?:-[a-z]+)*(?:\[[a-z-]+\])?))?"
    r"|checkov:skip=CKV2?_[A-Z]+_\d+|renovate: datasource=[\w-]+ depName=\S+(?: (?:packageName|versioning|extractVersion|registryUrl)=\S+)*|gitleaks:allow"
    r"|v\d+(?:\.\d+)*|Managed by Ansible(?: \(roles/\w+\))?\.?)"
)
JINJA = re.compile(r"(?<![{$])\{#")
SHORTCUT = re.compile(r"shortcut:", re.I)
BACKLOG = re.compile(r"\bB-\d+")
REF = re.compile(r"(?<![\w-])(?<![^.]\.)(ADR|INC|[BER])-(\d+)\b")
RECORDS = (
    ("B", "docs/cis-ig1-assessment.md", r"^\| *(?:~~)?B-(\d+)(?:~~)? *\|"),
    ("E", "docs/evidence-log.md", r"^\| *E-(\d+) *\|"),
    ("R", "docs/risk-register.md", r"^### R-(\d+)$"),
    ("ADR", "docs/decisions", r"^ADR-(\d+)-"),
    ("INC", "docs/incidents", r"^INC-(\d+)-"),
)


def comments(path, text):
    """Yield (line number, comment text) for every comment in one file."""
    tok = "//" if SLASH.search("/" + path) else None if path.endswith(".css") else "#"
    jinja = JINJA_FILE.search(path)
    block = BLOCK.search(path)
    full_only = path.endswith(".cases")  # E-172: inline '#' in a .cases command is data
    in_jinja = in_block = False
    for n, line in enumerate(text.split("\n"), 1):
        if jinja:
            if in_jinja:
                in_jinja = "#}" not in line
                body = line.split("#}")[0].strip()
                if body:
                    yield n, body
                continue
            for m in re.finditer(r"(?<![{$])\{#(.*?)#\}", line):
                yield n, m.group(1).strip()
            line = re.sub(r"(?<![{$])\{#.*?#\}", "", line)
            m = JINJA.search(line)
            if m:
                in_jinja = True
                if line[m.end():].strip():
                    yield n, line[m.end():].strip()
                continue
        if full_only:
            if line.lstrip().startswith("#"):
                yield n, line.strip()
            continue
        if in_block:
            in_block = "*/" not in line
            body, _, line = line.partition("*/")
            if body.strip(" *-"):
                yield n, body.strip(" *-")
            if in_block:
                continue
        quote = None
        escaped = False
        i = 0
        while i < len(line):
            c = line[i]
            if quote:
                if escaped:
                    escaped = False
                elif c == "\\" and quote == '"':
                    escaped = True
                elif c == quote:
                    quote = None
            elif c in "\"'" and not (c == "'" and i and line[i - 1].isalnum()):
                quote = c
            elif block and line.startswith("/*", i):
                end = line.find("*/", i + 2)
                body = line[i + 2:end if end >= 0 else None].strip(" *-")
                if body:
                    yield n, body
                if end < 0:
                    in_block = True
                    break
                i = end + 1
            elif tok and line.startswith(tok, i) and (i == 0 or line[i - 1] in " \t"):
                yield n, line[i:].strip()
                break
            i += 1


def known(root):
    ids = set()
    for kind, rel, pat in RECORDS:
        p = Path(root, rel)
        text = "\n".join(f.name for f in p.iterdir()) if p.is_dir() else p.read_text() if p.is_file() else ""
        ids |= {(kind, int(m)) for m in re.findall(pat, text, re.M)}
    return ids


def disallowed(root):
    files = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")
    ids = known(root)
    found, hard = {}, []
    for path in filter(None, files):
        p = Path(root, path)
        if EXCLUDE.search(path) or not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        found_here = list(comments(path, text))
        for n, t in found_here:
            if SHORTCUT.search(t) and not BACKLOG.search(t):
                hard.append((path, n, f"shortcut: comment without its B-nn backlog row: {t}"))
            hard += [(path, n, f"{k}-{v} has no row or file in docs/: {t}") for k, v in REF.findall(t) if (k, int(v)) not in ids]
        bad = [(n, t) for n, t in found_here if not IDS.search(t) and not DIRECTIVE.fullmatch(t)]
        if bad:
            found[path] = bad
    return found, hard


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="lower the baseline to the current counts (never raises)")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="repo root (default: this repo)")
    args = ap.parse_args()
    bl_path = Path(args.root, BASELINE)
    base = {}
    if bl_path.exists():
        for row in bl_path.read_text().splitlines():
            count, path = row.split("\t")
            base[path] = int(count)
    found, hard = disallowed(args.root)
    if args.update:
        # E-172: only a missing baseline starts from the current counts
        new = {p: len(b) for p, b in found.items()} if not bl_path.exists() else {
            p: min(len(found.get(p, [])), c) for p, c in base.items()}
        bl_path.write_text("".join(f"{c}\t{p}\n" for p, c in sorted(new.items()) if c))
        base = {p: c for p, c in new.items() if c}
    fail = 0
    for path, n, msg in hard:
        fail = 1
        print(f"::error::comment-ratchet: {path}:{n}: {msg}")
    for path in sorted(set(found) | set(base)):
        have, want = len(found.get(path, [])), base.get(path, 0)
        if have > want:
            fail = 1
            print(f"::error::comment-ratchet: {path} has {have} comments without an ID, baseline {want}")
            for n, t in found[path]:
                print(f"  {path}:{n}: {t}")
        elif have < want:
            print(f"::warning::comment-ratchet: {path} has {have}, baseline {want}: run --update")
    print(f"comment-ratchet: {sum(map(len, found.values()))} comments without an ID in {len(found)} files; fail={fail}")
    return fail


if __name__ == "__main__":
    sys.exit(main())
