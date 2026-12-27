#!/usr/bin/env python3
"""PreToolUse guard for Bash and Monitor (R-028). Backs up the deny rules in .claude/settings.json,
which miss `bash -c '...'`, full paths and wrappers, and cannot say "without --check".
Fails closed: unreadable input is denied, and settings set onFailure: block.
Quoted text, heredoc bodies and comments are data, not commands (A-47), except where the shell runs
them: `$(...)`/backticks outside single quotes, unquoted heredocs, and a quoted string in command position.
Scope (F-03): accidental forms only. Deliberate evasion (quote splitting, eval of built strings,
base64, variable indirection, git aliases) is an accepted limit; the barrier is the owner-only key and rbw unlock."""
import json
import os
import re
import subprocess
import sys

BLOCKED = {"ssh", "scp", "sftp", "ssh-agent", "ssh-add", "sudo", "su", "doas", "run0", "pkexec",
           "rbw", "rbw-agent", "restic", "b2", "cryptsetup", "mount", "sshpass", "rsync",
           "ansible", "ansible-console", "ansible-pull",  # ad-hoc Ansible is owner-only (F-04)
           "play"}  # ADR-027 A10: the owner's host-run command, also without --apply
SHELLS = {"bash", "sh", "fish", "zsh", "dash", "busybox"}
# Words that run the next word as a command; their own flags and numbers are skipped too (A-04: keywords)
WRAPPERS = SHELLS | {"env", "exec", "command", "builtin", "nohup", "nice", "time", "timeout", "stdbuf",
                     "xargs", "watch", "flatpak-spawn", "setsid", "script", "unshare", "eval", "source", ".",
                     "ionice", "flock", "systemd-run", "nsenter",
                     "if", "then", "else", "elif", "do", "while", "until", "!",
                     "and", "or", "not", "begin"}  # fish keywords: fish is the Fedora PC's login shell
WRAPPER_ARG = {"timeout": {"-s", "-k", "--signal", "--kill-after"}, "env": {"-u", "-C", "--unset", "--chdir"},
               "xargs": {"-I", "-P", "-d", "-a", "-E", "-L", "-n", "-s"}, "flock": {"-w", "-E", "--timeout"},
               "systemd-run": {"-u", "--unit", "-p", "--property", "-M"},
               "bash": {"--rcfile", "--init-file", "-rcfile", "-init-file"}}  # options that take a value
# ADR-027 A10: a shell's option group (-euo, -oc); bash also takes its long options with one dash (-norc), those are no group
SHELL_GROUP = re.compile(r"[-+](?!(?:norc|rcfile|noprofile|noediting|login|posix|protected|verbose|version|wordexp)$)[A-Za-z]+")
SHELL_TEXT = re.compile(r"[\s;&|<>()]")  # ADR-027 A10: a word with one of these is shell text, also without a space
FIND_EXEC = {"-exec", "-execdir", "-ok", "-okdir"}  # find runs the words after these
NO_RUN = {"--check", "-C", "--syntax-check", "--list-tasks", "--list-hosts", "--list-tags"}
TOFU_OK = {"init", "validate", "fmt", "plan", "version", "providers", "-help", "--help"}  # A-35
GIT_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--exec-path"}
# Secret paths (A-02, E-154; A-35 bare .ssh): ~/.ssh, gh config (token), rbw config/data, *.tfvars
SECRET_PATH = re.compile(r"(^|[\s'\"=/])\.ssh(/|\b)|\.config/gh\b|\.(config|cache|local/share)/rbw\b"
                         r"|/run/user/[^/\s]+/rbw\b|\.tfvars\b")
# R-028: .git/hooks/pre-push is the push gate, only these may name its folder
HOOK_READERS = {"cd", "pushd", "ls", "test", "[", "[[", "cat", "head", "tail", "wc", "stat", "file", "readlink", "realpath",
                "grep", "rg", "diff", "cmp", "sha256sum", "echo", "printf", "git", "gh", "shellcheck", "find"}


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": f"guard-bash (R-028): {reason}. Stop and tell the owner; never work around it."}}))
    sys.exit(0)


def substitutions(s, i, out, end):
    """Text up to `end` with only $(...) and backticks run (double quotes, unquoted heredocs)."""
    text = ""
    while i < len(s) and s[i] != end:
        if s[i] == "\\" and i + 1 < len(s):
            text += s[i + 1]
            i += 2
        elif s.startswith("$(", i):
            i = parse(s, i + 2, out, ")")
        elif s[i] == "`":
            i = parse(s, i + 1, out, "`")
        else:
            text += s[i]
            i += 1
    return text, i + 1


def parse(s, i, out, close=None):
    """Split shell text into segments (lists of words) appended to out; returns the index after `close`."""
    seg, word, drop, heredocs = [], None, False, []

    def end_word():
        nonlocal word, drop
        if word is not None and not drop:
            seg.append(word)
        elif word is not None:
            if drop == ">":
                out.append(["redirect", word])
            drop = False
        word = None

    def end_seg():
        nonlocal seg
        end_word()
        if seg:
            out.append(seg)
        seg = []

    while i < len(s):
        c = s[i]
        if close and c == close:
            end_seg()
            return i + 1
        if c in " \t":
            end_word()
        elif c == "\n":
            end_seg()
            for delim, quoted, tabs in heredocs:  # bodies are data unless the delimiter is unquoted
                while i < len(s):
                    j = s.find("\n", i + 1)
                    line = s[i + 1:j if j >= 0 else len(s)]
                    i = j if j >= 0 else len(s)
                    if (line.lstrip("\t") if tabs else line) == delim:
                        break
                    if not quoted:
                        substitutions(line, 0, out, None)
            heredocs = []
        elif c == "#" and word is None:
            while i + 1 < len(s) and s[i + 1] != "\n":
                i += 1
        elif c == "\\":
            if s[i + 1:i + 2] != "\n":
                word = (word or "") + s[i + 1:i + 2]
            i += 1
        elif c == "'":
            j = s.find("'", i + 1)
            j = len(s) if j < 0 else j
            word = (word or "") + s[i + 1:j]
            i = j
        elif c == '"':
            text, i = substitutions(s, i + 1, out, '"')
            word = (word or "") + text
            continue
        elif s.startswith("$(", i):
            i = parse(s, i + 2, out, ")")
            continue
        elif c == "`":
            i = parse(s, i + 1, out, "`")
            continue
        elif s.startswith("${", i):
            j = s.find("}", i)
            j = len(s) if j < 0 else j
            word = (word or "") + s[i:j + 1]
            i = j
        elif s.startswith(("<(", ">("), i):  # process substitution: an argument; its command is checked
            i = parse(s, i + 2, out, ")")
            word = (word or "") + "/dev/fd/63"
            continue
        elif s.startswith("<<", i) and not s.startswith("<<<", i):
            end_word()
            i += 2
            tabs = s[i:i + 1] == "-"
            i += tabs
            while s[i:i + 1] in (" ", "\t"):
                i += 1
            m = re.match(r"""(['"]?)([^\s'";&|<>()]+)\1""", s[i:])
            if m:
                heredocs.append((m.group(2), bool(m.group(1)), tabs))
                i += m.end()
            continue
        elif c in "<>" or (c == "&" and s[i + 1:i + 2] == ">"):  # redirect: drop it and its target
            if word is not None and word.isdigit():
                word = None
            end_word()
            m = re.match(r"&?(<<<|>>|>\||[<>]&?|&>)-?\d*-?", s[i:])
            here_string = bool(m) and "<<<" in m.group(0)
            i += m.end() if m else 1
            if s[i - 1:i].isdigit() or s[i - 1:i] == "-":  # >&2, <&-
                continue
            while s[i:i + 1] in (" ", "\t"):
                i += 1
            drop = not here_string and (">" if m and ">" in m.group(0) else "<")  # a here-string word stays: `bash <<< "cmd"`
            continue
        elif c in ";&|(){}":
            end_seg()
        else:
            word = (word or "") + c
        i += 1
    end_seg()
    return i


def program(words):
    """First real command word of one segment, after wrappers, keywords, VAR=x and wrapper flags."""
    i, cur, shell, lockfile, cstring = 0, None, False, False, False
    while i < len(words):
        w = words[i]
        b = os.path.basename(w)
        if cur == "command" and w in ("-v", "-V"):  # lookup only, runs nothing
            return "", []
        group = w if cur in SHELLS and SHELL_GROUP.fullmatch(w) else ""
        script = cur == "eval" or (cur in SHELLS and cstring)
        if script and SHELL_TEXT.search(w):  # the command string of bash -c / eval
            break
        if b in WRAPPERS or re.match(r"^[A-Za-z_]\w*=", w):
            cur = b if b in WRAPPERS else cur
            shell |= b in SHELLS
            lockfile = b == "flock"
        elif group:
            cstring |= "c" in group
            i += group.count("o") + group.count("O")  # ADR-027 A10: each takes the next word as its value
        elif cur and w in WRAPPER_ARG.get(cur, ()):
            i += 1
        elif cur and (w.startswith("-") or re.fullmatch(r"\d+[smhd]?", w)):
            pass
        elif lockfile:
            lockfile = False
        else:
            break
        i += 1
    if i >= len(words) and shell or shell and "-s" in words[:i]:
        return "<stdin shell>", []
    return (os.path.basename(words[i]), words[i:]) if i < len(words) else ("", [])


def git_sub(words):
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in GIT_ARG else 1
    return words[i] if i < len(words) else ""


def workflow_note(folder):
    """R-064: names the .github/ files that differ from origin/main, committed or not (commit && push is one command)"""
    def git(*args):
        return subprocess.run(["git", *args, "--", ":/.github"], cwd=folder, capture_output=True, text=True, timeout=3, check=True).stdout
    try:
        out = git("log", "-m", "--format=", "--name-only", "HEAD", "--branches", "--not", "refs/remotes/origin/main") + git("status", "--porcelain")
    except Exception:
        return ". COULD NOT CHECK for changes under .github/"
    files = sorted({line.split()[-1] for line in out.splitlines() if line.strip()})
    return f". WARNING, CHANGES UNDER .github/: {', '.join(files)}" if files else ""


def check(cmd, cwd=None):
    if SECRET_PATH.search(cmd):
        deny("reading ~/.ssh, gh config, rbw files or *.tfvars is not allowed")
    segs, ask, note = [], set(), ""
    cwd = cwd or os.getcwd()
    parse(cmd, 0, segs)
    for words in segs:
        prog, words = program(words)
        if prog == "<stdin shell>":
            deny("a shell reading commands from a pipe or stdin")
        if SHELL_TEXT.search(prog) or (words and SHELL_TEXT.search(words[0])):  # bash -c '...', eval "..."
            parse(words[0], 0, segs)
            continue
        if prog in ("cd", "pushd"):
            cwd = os.path.join(cwd, os.path.expanduser((words[1:] or ["~"])[0]))
        paths = [os.path.normpath(os.path.join(cwd, os.path.expanduser(w))) for w in words[1:]]
        find_deletes = prog == "find" and "-delete" in words
        find_writes = prog == "find" and ("-delete" in words or FIND_EXEC & set(words))
        if any(".git/hooks" in p for p in paths) and (prog not in HOOK_READERS or find_writes) or \
                (prog in ("rm", "mv", "chmod") or find_deletes) and any(
                    p.endswith(("/.git", "/.git/*", "/hooks/pre-push")) for p in paths):
            deny("changing .git/hooks can switch the pre-push gate off")
        if prog == "find":
            segs += [words[i + 1:] for i, w in enumerate(words) if w in FIND_EXEC]
        # bare `ansible` touches no host (keeps `command -v ansible` working)
        if (prog in BLOCKED and not (prog == "ansible" and not words[1:])) or prog.startswith("rbw-"):
            deny(f"`{prog}` is owner-only")
        if prog == "tofu":
            sub = next((w for w in words[1:] if not w.startswith("-") or w in ("-help", "--help")), "")
            if (sub and sub not in TOFU_OK) or {"-destroy", "-auto-approve"} & set(words):
                deny("only tofu init/validate/fmt/plan/version/providers; the owner runs the rest")
        if prog == "git":
            low = [w.lower() for w in words]
            if any(w.startswith("core.sshcommand") for w in low):
                deny("git with core.sshCommand is owner-only")
            if "--no-verify" in low or any(w.startswith("core.hookspath=") for w in low):  # A-03
                deny("git --no-verify or -c core.hooksPath skips the pre-push gate")
            sub = git_sub(words)
            if sub == "config" and "core.hookspath" in low:
                rest = [w for w in low[low.index("core.hookspath") + 1:] if not w.startswith("-")]
                if rest or {"--unset", "--unset-all", "unset"} & set(low):
                    deny("changing core.hooksPath can skip the pre-push gate, the link .git/hooks/pre-push")
            if sub == "credential" or sub.startswith("credential-"):
                deny("git credential prints the gh token; owner-only")
            if sub == "push":
                ask.add("git push")
                folder = cwd
                for a, b in zip(words, words[1:words.index("push") + 1]):
                    if a == "-C":
                        folder = os.path.join(folder, os.path.expanduser(b))
                    elif a.startswith(("--git-dir", "--work-tree")):
                        folder = "/nonexistent"
                note += workflow_note(folder)
        # R-028, E-170: every form asks, not only the settings.json prefix
        if prog == "gh" and (words[1:2] in (["api"], ["release"]) or words[1:3] in (["pr", "merge"], ["repo", "edit"])):
            ask.add(" ".join(words[:3] if words[1] in ("pr", "repo") else words[:2]))
        # gh auth token / status -t / --show-token / git-credential print the repo+workflow token (A-02)
        if prog == "gh" and words[1:2] == ["auth"] and any(
                w in ("token", "git-credential") or w.startswith("--show-token") or re.fullmatch(r"-[A-Za-z]*t[A-Za-z]*", w)
                for w in words[2:]):
            deny("printing the gh token is owner-only")
        if re.fullmatch(r"python[\d.]*", prog) and any(a == "-m" and (b == "ansible" or b.startswith("ansible."))
                                                       for a, b in zip(words, words[1:])):
            deny("python -m ansible is owner-only (ad-hoc Ansible)")
        # CI's render tests: every inventory is `localhost,` (A-33)
        inv = [b for a, b in zip(words, words[1:]) if a in ("-i", "--inventory")] + \
              [w.split("=", 1)[1] for w in words if w.startswith(("-i=", "--inventory="))]
        local_test = inv and set(inv) == {"localhost,"} and any("tests/" in w for w in words)
        if prog == "ansible-playbook" and not (NO_RUN & set(words) or local_test):
            deny("ansible-playbook only with --check --diff; the owner runs the real playbook")
    if ask:  # A-03, R-028: every git push and gh api/release/pr merge/repo edit form
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                 "permissionDecisionReason": f"guard-bash (R-028): {', '.join(sorted(ask))} needs the owner's OK{note}"}}))


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        tool_input = data["tool_input"]
        command = tool_input.get("command", "") if data.get("tool_name") == "Monitor" else tool_input["command"]  # A-05: ws needs none
    except Exception:
        deny("unreadable hook input (fail closed)")
    check(command, data.get("cwd"))
