#!/usr/bin/env python3
"""Check docs/ against docs/CONTRIBUTING.md (ADR-020): file names, what may sit at the docs root, and the index.

  scripts/check-doc-names.py   exit 1 on any finding

Stdlib only. Reads tracked files only.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*|(?:ADR|INC)-\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*\.md|README\.md|CONTRIBUTING\.md|LICENSE")
DOCS_ROOT = {
    "README.md", "CONTRIBUTING.md",
    "evidence-log.md", "risk-register.md", "cis-ig1-assessment.md",
    "board.md", "roadmap.md", "evidence-index.md", "software-inventory.md",
    "incident-response.md", "log-management.md", "zero-trust-gap-assessment.md", "tailscale-policy.hujson",  # ADR-020: not moved
}


def main():
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "docs"], capture_output=True, text=True, check=True).stdout.split("\0")[:-1]
    errs = []
    for f in files:
        parts = f.split("/")[1:]
        errs += [f"{f}: name '{p}' is not lowercase-hyphen (see docs/CONTRIBUTING.md)" for p in parts if not NAME.fullmatch(p)]
        if len(parts) == 1 and parts[0] not in DOCS_ROOT:
            errs.append(f"{f}: not allowed at the docs root; put it in a folder by purpose (ADR-020)")
    index = (ROOT / "docs/README.md").read_text() if (ROOT / "docs/README.md").exists() else ""
    folders = sorted({f.split("/")[1] for f in files if f.count("/") > 1})
    errs += [f"docs/{d}/: not linked from docs/README.md" for d in folders if f"]({d}/" not in index]
    errs += [f"docs/{p}: not linked from docs/README.md" for p in sorted(DOCS_ROOT - {"README.md"}) if f"docs/{p}" in files and f"]({p}" not in index]
    print("\n".join(errs) or f"doc names: {len(files)} files under docs/ follow the naming and placement rules")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
