#!/usr/bin/env python3
"""Write the repo tree block of README.md from scripts/repo-tree.map (E-167).

  scripts/gen-repo-tree.py [--check] [--root DIR]   write the block; --check fails if README.md differs (CI)

Stdlib only. Descriptions come only from the map; a missing path or an unlisted top-level entry fails.
"""
import subprocess
import sys
from pathlib import Path

START, END = "<!-- tree:start -->", "<!-- tree:end -->"


def render(root):
    lines = [l for l in (root / "scripts/repo-tree.map").read_text().splitlines() if l and not l.startswith("#")]
    if any(" | " not in l for l in lines):
        sys.exit("map row without ' | ': " + next(l for l in lines if " | " not in l))
    rows = [l.split(" | ", 1) for l in lines]
    tracked = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")
    top = {t.split("/")[0] for t in tracked if t and not t.startswith(".") or t.startswith((".github/", ".claude/"))}
    errs = [f"map path not tracked: {p}" for p, _ in rows if not any(t == p.rstrip("/") or t.startswith(p.rstrip("/") + "/") for t in tracked)]
    errs += [f"top-level entry not in map: {t}" for t in sorted(top) if t not in {p.split("/")[0] for p, _ in rows}]
    if errs:
        sys.exit("\n".join(errs))
    width = max(len("  " * p.rstrip("/").count("/") + p.rstrip("/").rsplit("/", 1)[-1] + ("/" if p.endswith("/") else "")) for p, _ in rows) + 2
    lines = []
    for p, d in rows:
        name = "  " * p.rstrip("/").count("/") + p.rstrip("/").rsplit("/", 1)[-1] + ("/" if p.endswith("/") else "")
        lines.append(f"{name:<{width}}{d}")
    return "\n".join(["```text", *lines, "```"])


def main(argv):
    root = Path(argv[argv.index("--root") + 1]) if "--root" in argv else Path(__file__).resolve().parent.parent
    readme = root / "README.md"
    text = readme.read_text()
    head, sep, rest = text.partition(START)
    _, sep2, tail = rest.partition(END)
    if not (sep and sep2):
        sys.exit(f"README.md lacks {START} / {END}")
    new = f"{head}{START}\n{render(root)}\n{END}{tail}"
    if "--check" in argv:
        if new != text:
            sys.exit("README.md tree block is stale: run scripts/gen-repo-tree.py")
        print("README.md tree block is current")
    else:
        readme.write_text(new)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
