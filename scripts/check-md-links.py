#!/usr/bin/env python3
"""Offline check of relative links and #anchors in every tracked .md file (E-167).

  scripts/check-md-links.py [files...]   default: all tracked .md; exit 1 on any broken link

Stdlib only. External URLs are skipped. Anchors follow GitHub slugs; #L<n> must be a line of the target.
"""
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)|^\[[^\]]+\]:\s*(\S+)", re.M)


def strip_fences(text):
    return re.sub(r"^\s*(```|~~~).*?^\s*\1.*?$", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.M | re.S)


def strip_code(text):
    return re.sub(r"`[^`\n]*`", "", strip_fences(text))


def rel(p):
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


def slug(h):
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h.strip().lower())
    h = re.sub(r"[`*]", "", h)
    return re.sub(r"[^\w\- ]", "", h).replace(" ", "-")


def anchors(path, cache={}):
    """Heading anchors of a .md file, each with its line number, in file order; scripts/roadmap.py uses it too."""
    if path not in cache:
        seen, out = {}, {}
        for i, line in enumerate(strip_fences(path.read_text(errors="ignore")).splitlines(), 1):
            m = re.match(r"#{1,6}\s+(.*?)\s*#*$", line)
            if m:
                s = slug(m.group(1))
                n = seen.get(s, 0)
                seen[s] = n + 1
                out[s if n == 0 else f"{s}-{n}"] = i
        cache[path] = out
    return cache[path]


def check(md):
    errs = []
    text = md.read_text(errors="ignore")
    stripped = strip_code(text)
    for m in LINK.finditer(stripped):
        target = m.group(1) or m.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
            continue
        line = stripped.count("\n", 0, m.start()) + 1
        file_part, _, frag = target.partition("#")
        file_part = unquote(file_part.split("?")[0])
        dest = md if not file_part else (ROOT / file_part.lstrip("/") if file_part.startswith("/") else md.parent / file_part).resolve()
        if not dest.exists():
            errs.append(f"{rel(md)}:{line}: missing file {target}")
        elif frag and dest.is_file():
            frag = unquote(frag)
            if re.fullmatch(r"L\d+(-L\d+)?", frag):
                if int(re.match(r"L(\d+)", frag).group(1)) > len(dest.read_text(errors="ignore").splitlines()):
                    errs.append(f"{rel(md)}:{line}: line anchor past end of file {target}")
            elif dest.suffix == ".md" and frag.lower() not in anchors(dest):
                errs.append(f"{rel(md)}:{line}: missing anchor {target}")
    return errs


def main(argv):
    files = [Path(a).resolve() for a in argv] or [
        ROOT / f for f in subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "*.md"], capture_output=True, text=True, check=True).stdout.split("\0")[:-1]
    ]
    errs = [e for f in files for e in check(f)]
    print("\n".join(errs) or f"{len(files)} markdown files: all internal links resolve")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
