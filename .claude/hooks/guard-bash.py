#!/usr/bin/env python3
"""PreToolUse guard for Bash (R-028). Backs up the deny rules in .claude/settings.json,
which miss `bash -c '...'`, full paths and wrappers, and cannot say "without --check".
Fails closed: unreadable input is denied, and settings set onFailure: block.
Scope (F-03): accidental forms only. Deliberate evasion (quote splitting, eval of built strings,
base64, variable indirection) is an accepted limit; the barrier is the owner-only key and rbw unlock."""
import json
import os
import re
import sys

BLOCKED = {"ssh", "scp", "sftp", "ssh-agent", "ssh-add", "sudo", "su", "doas", "rbw", "rbw-agent",
           "restic", "b2", "cryptsetup", "mount", "sshpass", "rsync",
           "ansible", "ansible-console", "ansible-pull"}  # ad-hoc Ansible is owner-only (F-04)
# Words that run the next word as a command; their own flags and numbers are skipped too
WRAPPERS = {"env", "exec", "command", "builtin", "nohup", "nice", "time", "timeout", "stdbuf",
            "xargs", "bash", "sh", "fish", "zsh", "dash", "watch", "flatpak-spawn",
            "setsid", "script", "busybox", "unshare", "eval", "source", "."}
FIND_EXEC = {"-exec", "-execdir", "-ok", "-okdir"}  # find runs the words after these
NO_RUN = {"--check", "-C", "--syntax-check", "--list-tasks", "--list-hosts", "--list-tags"}
# Secret paths (A-02, E-154): ~/.ssh, gh config (token), rbw config/data, *.tfvars
SECRET_PATH = re.compile(r"/\.ssh\b|(^|[\s'\"=])\.ssh/|\.config/gh\b|\.(config|cache|local/share)/rbw\b"
                         r"|/run/user/[^/\s]+/rbw\b|\.tfvars\b")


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
        if os.path.basename(w) in WRAPPERS or re.match(r"^[A-Za-z_]\w*=", w):
            after_wrapper = True
        elif not (after_wrapper and (w.startswith("-") or re.fullmatch(r"\d+[smhd]?", w))):
            break
        i += 1
    return (os.path.basename(words[i]), words[i:]) if i < len(words) else ("", [])


def check(cmd):
    if SECRET_PATH.search(cmd):
        deny("reading ~/.ssh, gh config, rbw files or *.tfvars is not allowed")
    segs = re.split(r"\$\(|[;&|()`\n{}]", cmd)
    for seg in segs:
        prog, words = program(seg)
        if prog == "find":
            segs += [" ".join(words[i + 1:]) for i, w in enumerate(words) if w in FIND_EXEC]
        # bare `ansible` and `ansible --version` touch no host (keeps `command -v ansible` and grep splits working)
        if (prog in BLOCKED and not (prog == "ansible" and words[1:] in ([], ["--version"]))) or prog.startswith("rbw-"):
            deny(f"`{prog}` is owner-only")
        if prog == "tofu" and {"apply", "destroy", "-destroy"} & set(words):
            deny("tofu apply/destroy is run by the owner only")
        if prog == "git" and any(w.lower().startswith("core.sshcommand") for w in words):
            deny("git with core.sshCommand is owner-only")
        # gh auth token / status -t / --show-token / git-credential and `git credential` print the repo+workflow token (A-02)
        if prog == "gh" and words[1:2] == ["auth"] and any(
                w in ("token", "git-credential") or w.startswith("--show-token") or re.fullmatch(r"-[A-Za-z]*t[A-Za-z]*", w)
                for w in words[2:]):
            deny("printing the gh token is owner-only")
        if prog == "git" and len(words) > 1 and (words[1] == "credential" or words[1].startswith("credential-")):
            deny("git credential prints the gh token; owner-only")
        if re.fullmatch(r"python[\d.]*", prog) and any(a == "-m" and (b == "ansible" or b.startswith("ansible."))
                                                       for a, b in zip(words, words[1:])):
            deny("python -m ansible is owner-only (ad-hoc Ansible)")
        local_test = "localhost," in words and any("tests/" in w for w in words)  # CI's render tests
        if prog == "ansible-playbook" and not (NO_RUN & set(words) or local_test):
            deny("ansible-playbook only with --check --diff; the owner runs the real playbook")


if __name__ == "__main__":
    try:
        command = json.load(sys.stdin)["tool_input"]["command"]
    except Exception:
        deny("unreadable hook input (fail closed)")
    check(command)
