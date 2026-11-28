#!/usr/bin/env python3
"""PreToolUse guard for Bash (R-028). Backs up the deny rules in .claude/settings.json,
which miss `bash -c '...'`, full paths and wrappers, and cannot say "without --check".
Fails closed: unreadable input is denied, and settings set onFailure: block."""
import json
import os
import re
import sys

BLOCKED = {"ssh", "scp", "sftp", "ssh-agent", "ssh-add", "sudo", "su", "doas", "rbw", "rbw-agent",
           "restic", "b2", "cryptsetup", "mount"}
# Words that run the next word as a command; their own flags and numbers are skipped too
WRAPPERS = {"env", "exec", "command", "builtin", "nohup", "nice", "time", "timeout", "stdbuf",
            "xargs", "bash", "sh", "fish", "zsh", "dash", "watch", "flatpak-spawn"}
NO_RUN = {"--check", "-C", "--syntax-check", "--list-tasks", "--list-hosts", "--list-tags"}


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": f"guard-bash (R-028): {reason}. Stop and tell the owner; never work around it."}}))
    sys.exit(0)


def program(seg):
    """First real command word of one shell segment, after wrappers, VAR=x and wrapper flags."""
    words = seg.replace('"', " ").replace("'", " ").split()
    i, after_wrapper = 0, False
    while i < len(words):
        w = words[i]
        if w in WRAPPERS or re.match(r"^[A-Za-z_]\w*=", w):
            after_wrapper = True
        elif not (after_wrapper and (w.startswith("-") or re.fullmatch(r"\d+[smhd]?", w))):
            break
        i += 1
    return (os.path.basename(words[i]), words[i:]) if i < len(words) else ("", [])


def check(cmd):
    if re.search(r"/\.ssh\b|(^|[\s'\"=])\.ssh/", cmd):
        deny("reading ~/.ssh is not allowed")
    for seg in re.split(r"\$\(|[;&|()`\n{}]", cmd):
        prog, words = program(seg)
        if prog in BLOCKED or prog.startswith("rbw-"):
            deny(f"`{prog}` is owner-only")
        if prog == "tofu" and {"apply", "destroy", "-destroy"} & set(words):
            deny("tofu apply/destroy is run by the owner only")
        local_test = "localhost," in words and any("tests/" in w for w in words)  # CI's render tests
        if prog == "ansible-playbook" and not (NO_RUN & set(words) or local_test):
            deny("ansible-playbook only with --check --diff; the owner runs the real playbook")


if __name__ == "__main__":
    try:
        command = json.load(sys.stdin)["tool_input"]["command"]
    except Exception:
        deny("unreadable hook input (fail closed)")
    check(command)
