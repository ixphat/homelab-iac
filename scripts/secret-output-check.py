#!/usr/bin/env python3
"""ADR-027 A10: every task that uses a vault_* value, directly, through a role variable or through a template, has
no_log: true, or diff: false on a file module. Needs PyYAML: scripts/test-play.sh runs it with Ansible's own Python.
A failing validate command can still quote a file; the values it could quote are format-checked first (roles/caddy, roles/adguard).
Not seen: a secret that a command makes or reads on a host, register chains, inventory host vars, roles/*/vars, roles: parameters,
include loops, a template of another role (reviewer checklist).
Usage: secret-output-check.py <repo root>"""
import json
import re
import sys
from pathlib import Path

import yaml

FILE_MODULES = {"copy", "template", "lineinfile", "blockinfile"}
# ADR-027 A10, read by hand 2026-12-23: these render only paths under /etc/authelia/secrets, never a value
PATHS_ONLY = {("authelia", "Service drop-in (own config, secrets, extra sandbox)"), ("authelia", "Authelia config")}
NO_OUTPUT = re.compile(r"(include|import)_(role|tasks|playbook)$")


class Loader(yaml.SafeLoader):
    pass


Loader.add_multi_constructor("!", lambda loader, suffix, node: loader.construct_scalar(node))


def load(path):
    return yaml.load(path.read_text(), Loader)


def tasks(items, no_log=False):
    for t in items or []:
        hidden = t.get("no_log", no_log) is True
        blocks = [t[k] for k in ("block", "rescue", "always") if k in t]
        for b in blocks:
            yield from tasks(b, hidden)
        if not blocks:
            yield t, hidden


def set_vars(node):
    """Every (name, value) set by vars: on a play, block, task or include, or by set_fact."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("vars", "ansible.builtin.set_fact") and isinstance(v, dict):
                yield from v.items()
            yield from set_vars(v)
    elif isinstance(node, list):
        for v in node:
            yield from set_vars(v)


def main(root):
    ansible, found, seen = Path(root) / "ansible", [], 0
    files = [(f, None) for f in ansible.glob("*.yml") if f.name not in ("inventory.yml", "requirements.yml")]
    files += [(f, f.parents[1]) for d in ("tasks", "handlers") for f in ansible.glob(f"roles/*/{d}/*.yml")]
    pairs = [kv for f in [ansible / "group_vars/all/main.yml", *ansible.glob("roles/*/defaults/main.yml")] for kv in (load(f) or {}).items()]
    pairs += [kv for f, _ in files for kv in set_vars(load(f))]
    variables = {}
    for k, v in pairs:
        variables[k] = variables.get(k, "") + json.dumps(v, default=str)
    secret = {"vault_\\w+"}
    while more := {k for k, v in variables.items() if k not in secret and re.search(rf"\b({'|'.join(secret)})\b", v)}:
        secret |= more
    uses = re.compile(rf"\b({'|'.join(sorted(secret))})\b")

    for f, role in files:
        names = set()
        for tpl in (role / "templates").rglob("*") if role else ():
            if tpl.is_file() and uses.search(re.sub(r"\{#.*?#\}", "", tpl.read_text(errors="replace"), flags=re.S)):
                names |= {tpl.name, tpl.name.removesuffix(".j2")}
        doc = load(f) or []
        todo = doc if role else [t for p in doc for k in ("pre_tasks", "tasks", "post_tasks", "handlers") for t in p.get(k) or []]
        for t, hidden in tasks(todo):
            loops = json.dumps([v for k, v in t.items() if k == "loop" or k.startswith("with_")], default=str)
            text = json.dumps({k: v for k, v in t.items() if k != "name"}, default=str)
            srcs = json.dumps([[v.get("src") for v in t.values() if isinstance(v, dict)], loops], default=str)
            srcs += " ".join(re.findall(r"""template\\?['"], *\\?['"]([^'"\\]+)""", text))
            by_template = any(re.search(rf"(?<![\w.-]){re.escape(n)}(?![\w-]|\.\w)", srcs) for n in names)
            if any(NO_OUTPUT.search(k) for k in t) or not (uses.search(text) or by_template):
                continue
            if role and (role.name, t.get("name")) in PATHS_ONLY:
                continue
            seen += 1
            in_loop = uses.search(loops)
            file_task = any(k.rsplit(".", 1)[-1] in FILE_MODULES for k in t)
            if not (hidden or t.get("diff") is False and file_task and not in_loop):
                found.append(f"{f.relative_to(root)}: {t.get('name')}")
    for line in found:
        print(f"::error::secret-output: {line}: uses a vault value, needs no_log: true (or diff: false on a file task)")
    print(f"secret-output: {seen} tasks use a vault value, {len(found)} without protection")
    return bool(found) or not seen


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
