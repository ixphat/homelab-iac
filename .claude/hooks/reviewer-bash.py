#!/usr/bin/env python3
"""PreToolUse hook of the reviewer subagent only (B-71): its Bash may run read-only git, the repo's test
scripts and the generators' --check, nothing else. guard-bash.py still runs on every call."""
import json
import re
import shlex
import sys

GIT_OK = {"diff", "log", "show", "status", "rev-parse", "ls-files"}
GIT_BAD = ("--output", "--ext-diff", "--textconv", "--exec", "-c", "--no-index")  # write a file, run a program, read outside the repo
SCRIPT_OK = re.compile(r"scripts/(test-[a-z0-9-]+|context-size-check)\.sh")
GEN_OK = {"software-inventory", "evidence-index", "roadmap", "compliance-sync"}


def allowed(cmd):
    if re.search(r"[;&|<>`$(){}\\\n]", cmd):
        return False
    w = shlex.split(cmd)
    if w[0] == "git":
        return len(w) > 1 and w[1] in GIT_OK and not any(a.startswith(GIT_BAD) for a in w[2:])
    if len(w) == 1:
        return bool(SCRIPT_OK.fullmatch(w[0]))
    return len(w) == 3 and w[0] == "python3" and w[2] == "--check" and w[1] in {f"scripts/{g}.py" for g in GEN_OK}


try:
    ok = allowed(json.load(sys.stdin)["tool_input"]["command"])
except Exception:
    ok = False  # fail closed
if not ok:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": "reviewer (B-71): read-only git, scripts/test-*.sh, "
                                             "scripts/context-size-check.sh or a generator --check only"}}))
