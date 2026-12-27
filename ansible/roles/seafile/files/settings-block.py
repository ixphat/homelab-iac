# ADR-023: runs in the seafile container; puts the block from stdin into seahub_settings.py and prints "changed" if it differs
import os
import sys

path = "/shared/seafile/conf/seahub_settings.py"
begin, end = (f"# {word} ANSIBLE MANAGED BLOCK (roles/seafile)\n" for word in ("BEGIN", "END"))
block = begin + sys.stdin.read().rstrip("\n") + "\n" + end

with open(path) as f:
    old = f.read()
if begin in old:
    before, rest = old.split(begin, 1)
    new = before + block + rest.split(end, 1)[1]
else:
    new = old.rstrip("\n") + "\n" + block

if new != old or os.stat(path).st_mode & 0o777 != 0o600:
    print("changed")
    if sys.argv[1] == "write":
        fd = os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(fd, 0o600)
        with open(fd, "w") as f:
            f.write(new)
        os.replace(path + ".new", path)
