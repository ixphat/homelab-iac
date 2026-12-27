#!/usr/bin/env python3
"""Build ansible/roles/n8n/files/control-map.json: which NIST CSF and ISO 27001 numbers belong to a CIS safeguard (ADR-015 #2).

  scripts/control-map.py           write the file
  scripts/control-map.py --check   fail if the committed file differs (pre-push and CI)

Stdlib only, offline. Sources: the mapping columns of docs/compliance/; "secondary" links are left out.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ansible/roles/n8n/files/control-map.json"


def rows(name, heading, columns):
    text = (ROOT / "docs/compliance" / name).read_text().split(f"\n## {heading}\n")[1].split("\n## ")[0]
    for line in text.splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(cells) == columns:
            yield cells


def build():
    out = {}

    def link(cis, kind, number):
        out.setdefault(cis, {"nist": [], "iso": []})[kind].append(number)

    for cells in rows("nist-csf-2.0-profile.md", "Current Profile", 8):
        number = re.match(r"\*\*([A-Z]{2}\.[A-Z]{2}-\d\d)\*\*", cells[2])
        for cis, relation in re.findall(r"(\d+\.\d+) \(([^)]*)\)", cells[3]) if number else []:
            if "secondary" not in relation:
                link(cis, "nist", number.group(1))
    for cells in rows("iso27001-soa.md", "Statement of Applicability", 7):
        number = re.match(r"\d+\.\d+", cells[0])
        for cis in re.findall(r"(\d+\.\d+) (?:✅|🟡|❌)", cells[3]) if number and cells[1] == "Y" else []:
            link(cis, "iso", number.group(0))
    return dict(sorted(out.items(), key=lambda item: [int(part) for part in item[0].split(".")]))


def main():
    data = build()
    assert data["11.2"] == {"nist": ["PR.DS-11"], "iso": ["8.13"]}, data.get("11.2")
    text = "{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in data.items()) + "\n}\n"
    if "--check" not in sys.argv[1:]:
        OUT.write_text(text)
    elif not OUT.exists() or OUT.read_text() != text:
        sys.exit("control-map.json differs from docs/compliance/: run scripts/control-map.py")
    print(f"control-map: {len(data)} CIS safeguards with a NIST or ISO number")


if __name__ == "__main__":
    main()
