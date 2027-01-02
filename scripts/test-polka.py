#!/usr/bin/env python3
"""ADR-035: the real roles of VM 124 with real Docker and the real PostgreSQL image; stand-ins for the bot and the tunnel, made-up values.

CI only: it installs into /opt/polka, adds units and removes volumes, so it needs a throwaway machine and root.
"""
import json
import os
import re
import secrets
import string
import subprocess
import sys
import time
from pathlib import Path

import yaml

ANSIBLE = Path(__file__).resolve().parent.parent / "ansible"
WORK, POLKA, BACKUPS = Path("/tmp/polka-e2e"), Path("/opt/polka"), Path("/opt/backups/polka")
ENV = POLKA / ".env"
COMMIT = "0123abc"
TIMERS = ["polka-backup.timer", "polka-check.timer", "offsite-backup.timer", "offsite-check.timer"]
DOMAIN = "polka.example"
fail = 0


def check(ok, text):
    global fail
    print(("ok: " if ok else "::error::polka: ") + text, flush=True)
    fail |= not ok


def run(*args, ok=True, **more):
    r = subprocess.run(args, capture_output=True, text=True, timeout=900, **more)
    if ok and r.returncode:
        sys.exit(f"::error::{' '.join(args)[:200]}: exit {r.returncode}\n{r.stdout[-6000:]}\n{r.stderr[-3000:]}")
    return r


def letters(n):
    return "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(n))


def ping():
    return f"https://hc-ping.com/{secrets.token_hex(4)}-0000-4000-8000-{secrets.token_hex(6)}"


VALUES = {
    "vault_polka_domain": DOMAIN,
    "vault_polka_discord_token": letters(70),
    "vault_polka_discord_client_secret": letters(32),
    "vault_polka_test_guild_id": "1" + "".join(secrets.choice(string.digits) for _ in range(17)),
    "vault_polka_turnstile_site_key": "0x" + letters(22),
    "vault_polka_turnstile_secret_key": "0x" + letters(33),
    "vault_polka_tunnel_token": "eyJ" + letters(150),
    "vault_polka_postgres_password": letters(40),
    "vault_polka_offsite_repository": "s3:https://s3.us-west-004.backblazeb2.com/e2e-" + letters(12),
    "vault_polka_offsite_key_id": letters(25),
    "vault_polka_offsite_key": letters(31),
    "vault_polka_offsite_password": letters(30),
    "vault_polka_ping_backup": ping(),
    "vault_polka_ping_offsite_backup": ping(),
    "vault_polka_ping_offsite_check": ping(),
}


def play(values, *extra):
    """One run; whatever happens, no value of the vault may show up in its output."""
    (WORK / "values.json").write_text(json.dumps(values))
    r = run("ansible-playbook", "-i", str(WORK / "inventory.yml"), "roles/polka/tests/e2e.yml", "--diff", "-e", f"@{WORK}/values.json",
            "-e", f"polka_tunnel_image={TUNNEL}", *extra, cwd=ANSIBLE, ok=False, env={**os.environ, "ANSIBLE_NOCOLOR": "1"})
    out = r.stdout + r.stderr
    shown = [name for name, value in values.items() if name != "vault_polka_domain" and value and value in out]
    check(not shown, f"the output shows no value: {shown}" if shown else "the output shows no value")
    changed = re.search(r"^polka +: .*changed=(\d+)", out, re.M)
    return r.returncode == 0, int(changed[1]) if changed else -1, re.sub(r"\s+", " ", out.replace("\\n", " "))


def good(what, result):
    check(result[0], what)
    if not result[0]:
        print(result[2][-5000:], flush=True)
    return result


def refused(what, result, text):
    check(not result[0] and text in result[2], what)
    if result[0] or text not in result[2]:
        print(result[2][-5000:], flush=True)


def named(out):
    return sorted(name for names in re.findall(r"wrong form in vault\.yml: ([^.]*)\.", out)[:1] for name in names.split(", "))


def containers():
    return sorted(run("docker", "ps", "-q", "--no-trunc").stdout.split())


def sql(query, *options, base="polka", ok=True):
    return run("docker", "exec", *options, "polka-db", "psql", "-U", "polka", "-d", base, "-w", "-qAtc", query, ok=ok)


def over(host, password):
    """ADR-035 #4: does this password open the database over this address of its container?"""
    script = f'psql -h "{host}" -U polka -d polka -w -qAtc "select 1"'
    return run("docker", "exec", "-e", f"PGPASSWORD={password}", "polka-db", "sh", "-c", script, ok=False).returncode == 0


def healthy():
    return run("/usr/local/sbin/polka-check", ok=False, env={**os.environ, "POLKA_CHECK_WAIT": "5"}).returncode == 0


def compose(*args):
    return run("docker", "compose", *args, cwd=POLKA)


def in_bot(name):
    env = json.loads(run("docker", "inspect", "-f", "{{json .Config.Env}}", "polka").stdout)
    return next((e.partition("=")[2] for e in env if e.startswith(name + "=")), None)


def stand_ins():
    """ADR-035: same base as the database, so CI pulls one image; node is what the health check of the bot calls."""
    (WORK / "image").mkdir()
    base = yaml.safe_load((ANSIBLE / "roles/polka/defaults/main.yml").read_text())["polka_db_image"]
    (WORK / "image/Dockerfile").write_text(
        f"FROM {base}\nRUN printf '#!/bin/sh\\nexit 0\\n' > /usr/local/bin/node && chmod 755 /usr/local/bin/node\n"
        "RUN printf '#!/bin/sh\\nexec sleep infinity\\n' > /wait && chmod 755 /wait\nUSER 1000\nENTRYPOINT [\"/wait\"]\n")
    run("docker", "build", "-q", "-t", f"localhost/polka:{COMMIT}", "-t", TUNNEL, str(WORK / "image"))
    return run("docker", "image", "inspect", "-f", "{{.Id}}", f"localhost/polka:{COMMIT}").stdout.strip()


TUNNEL = "localhost/tunnel-stand-in:1"


def values_and_switch(image_id):
    names = [v["name"] for v in yaml.safe_load((ANSIBLE / "roles/polka/defaults/main.yml").read_text())["polka_values"]]
    must = [name for name in names if name != "vault_polka_owner_id"]
    check(sorted(must) == sorted(VALUES), "this test knows every value that the role asks for")

    print("--- values (ADR-035 #3)")
    ok, _, out = play({})
    check(not ok and named(out) == sorted(must), "without a vault the run stops and its message names every missing value")
    ok, _, out = play({**VALUES, "vault_polka_discord_token": ""})
    check(not ok and named(out) == ["vault_polka_discord_token"], "an empty token stops the run and is the only name")
    ok, _, out = play({**VALUES, "vault_polka_domain": "polka.ixphat.xyz"})
    check(not ok and named(out) == ["vault_polka_domain"], "a domain under the homelab's own is refused")
    check(not POLKA.exists() and not Path("/etc/offsite-backup.env").exists(), "none of these runs made a file")

    print("--- the switch (ADR-035 #1, #2)")
    good("the first check run passes on a VM with Docker and without Polka", play(VALUES, "--check"))
    check(not POLKA.exists(), "and makes nothing")
    good("a run with polka_start off passes", play(VALUES))
    check(ENV.stat().st_mode & 0o777 == 0o600 and (POLKA / "compose.yaml").exists() and Path("/usr/local/sbin/offsite-backup").exists(), "the files are there, .env only for root")
    check("=\n" not in re.sub(r"(EMERGENCY_STOP|OWNERS)=\n", "", ENV.read_text()), "no setting in .env is empty, except the two that may be")
    offsite = Path("/usr/local/sbin/offsite-backup").read_text()
    check("/opt/backups/polka/latest\n" in offsite and "--keep-daily 14\n" in offsite and "mountpoint" not in offsite, "the off-site script takes only latest/ and keeps 14 days")
    check(run("shellcheck", "-S", "warning", "/usr/local/sbin/offsite-backup", ok=False).returncode == 0, "and shellcheck finds nothing in it")
    check(not containers() and not run("docker", "ps", "-aq").stdout, "no container was made")
    check(all(run("systemctl", "is-enabled", t, ok=False).returncode and run("systemctl", "is-active", t, ok=False).returncode for t in TIMERS), "no timer is on")
    refused("a start without commit and ID is refused", play(VALUES, "-e", "polka_start=true"), "Set polka_commit and polka_image_id")
    other = "sha256:" + "0" * 64
    refused("a start with another image ID is refused", play(VALUES, *start(other)), "the repo says " + other)
    check(not containers(), "no container runs after both")

    good("a start with commit and ID passes", play(VALUES, *start(image_id)))
    check(healthy(), "the container check says healthy")
    check(all(run("systemctl", "is-active", t, ok=False).returncode == 0 for t in TIMERS), "the four timers are on")
    check(run("id", "-u", "offsite-backup").stdout.strip() == "10124", "the off-site user has the number that the firewall lets out")
    check(good("the same run again passes", play(VALUES, *start(image_id)))[1] == 0, "and changes nothing")
    check(in_bot("DISCORD_TOKEN") == VALUES["vault_polka_discord_token"] and in_bot("TUNNEL_TOKEN") is None, "the bot has its token and not the tunnel's")
    check(not run("docker", "ps", "--format", "{{.Ports}}").stdout.replace("5432/tcp", "").strip(), "no port is open on the VM")
    before = containers()
    good("a run with polka_start off again passes", play(VALUES, *start(image_id), "-e", "polka_start=false"))
    check(containers() == before and healthy(), "and leaves the running bot alone")


def start(image_id):
    return "-e", "polka_start=true", "-e", f"polka_commit={COMMIT}", "-e", f"polka_image_id={image_id}"


def password(image_id):
    print("--- the database password (ADR-035 #4)")
    old, new = VALUES["vault_polka_postgres_password"], letters(40)
    check(over("127.0.0.1", "wrong"), "inside the container 127.0.0.1 takes any password, so a test there proves nothing")
    check(not over("$(hostname -i)", "wrong") and over("$(hostname -i)", old), "its network address refuses a wrong one and takes the right one")
    changed, kept = {**VALUES, "vault_polka_postgres_password": new}, ENV.read_bytes()
    refused("a new password that the database does not know stops the run", play(changed, *start(image_id)), "does not accept the password")
    run("docker", "stop", "polka-db")
    refused("so does a new password while the database is stopped", play(changed, *start(image_id)), "the database does not run")
    check(ENV.read_bytes() == kept, ".env is unchanged after both")
    run("docker", "start", "polka-db")
    wait_db()
    sql(f"alter user polka password '{new}'")
    good("after the change in the database the run passes", play(changed, *start(image_id)))
    check(healthy() and over("$(hostname -i)", new) and not over("$(hostname -i)", old), "Polka runs with the new password, the old one is refused")
    VALUES["vault_polka_postgres_password"] = new


def wait_db():
    for _ in range(60):
        if run("docker", "inspect", "-f", "{{.State.Health.Status}}", "polka-db").stdout.strip() == "healthy":
            return
        time.sleep(1)
    sys.exit("::error::the database did not get healthy")


def emergency(image_id):
    print("--- the emergency stop (ADR-035 #9)")
    text, compose_file = ENV.read_text(), (POLKA / "compose.yaml").read_bytes()
    new = "-e", "polka_commit=fedcba9"
    refused("a commit whose image is not on the VM is refused", play(VALUES, *start(image_id), *new), "on the VM is missing")
    refused("also with polka_start off, because the bot exists", play(VALUES, *start(image_id), *new, "-e", "polka_start=false"), "on the VM is missing")
    check((POLKA / "compose.yaml").read_bytes() == compose_file, "compose.yaml still names the image that runs")
    refused("polka_emergency_stop with polka_start off says that the bot is not stopped",
            play(VALUES, *start(image_id), "-e", "polka_start=false", "-e", "polka_emergency_stop=true"), "THE BOT IS NOT STOPPED")
    ENV.write_text(text.replace("EMERGENCY_STOP=\n", "EMERGENCY_STOP=true\n"))
    compose("up", "-d", "polka")
    check(in_bot("EMERGENCY_STOP") == "true", "after those runs the command of the runbook still stops the bot")
    by_hand = ENV.read_bytes()
    refused("a run does not lift a stop that was typed on the VM", play(VALUES, *start(image_id)), "EMERGENCY_STOP is on")
    refused("neither does one with polka_start off", play(VALUES), "EMERGENCY_STOP is on")
    good("an update passes and leaves Polka alone", play(VALUES, *start(image_id), "-e", "e2e_update=true"))
    check(by_hand != text.encode() and ENV.read_bytes() == by_hand, "the stop is still in .env")
    good("with polka_emergency_stop on the run passes", play(VALUES, *start(image_id), "-e", "polka_emergency_stop=true"))
    check(in_bot("EMERGENCY_STOP") == "true", "and the bot has the stop")
    ENV.write_text(text)
    good("after the edit on the VM a normal run passes", play(VALUES, *start(image_id)))
    check(in_bot("EMERGENCY_STOP") == "" and healthy(), "and the bot has no stop any more")


def backup():
    print("--- backup and container check (ADR-035 #5, #7)")
    for table in ("guilds", "setup_runs", "member_checks", "actions"):
        sql(f"create table {table} (id int); insert into {table} values (1), (2)")
    run("systemctl", "start", "polka-backup.service")
    latest = BACKUPS / "latest/polka.dump"
    check(latest.stat().st_size > 0 and latest.stat().st_mode & 0o777 == 0o600, "the dump is in latest/, only for root")
    daily = next(BACKUPS.glob("20*/polka.dump"))
    check(daily.stat().st_mode & 0o777 == 0o600, "so is the one of the day")
    kept, stamp = latest.read_bytes(), latest.stat().st_mtime_ns
    run("docker", "stop", "polka-db", "polka-tunnel")
    check(run("systemctl", "start", "polka-backup.service", ok=False).returncode != 0, "without a database the backup fails")
    check(latest.read_bytes() == kept and latest.stat().st_mtime_ns == stamp, "and leaves the old dump in latest/")
    run("docker", "start", "polka-db")
    wait_db()
    check(not healthy(), "the container check fails while the tunnel is stopped")
    run("docker", "start", "polka-tunnel")
    check(healthy(), "and passes again after its start")


def rebuilt(image_id):
    print("--- restore on a rebuilt VM (ADR-035 #5)")
    dump = str(BACKUPS / "latest/polka.dump")
    compose("down", "-v")
    good("the files come back with polka_start off", play(VALUES, *start(image_id), "-e", "polka_start=false"))
    compose("up", "-d", "db")
    wait_db()
    r = run(str(POLKA / "restore.sh"), dump, "--live", ok=False)
    # ADR-035 #5: this is why the runbook makes the containers first
    check(r.returncode != 0 and "LIVE NOW: the previous database, unchanged" in r.stderr, "without the container of the bot the restore stops before the switch")
    check(sql("select count(*) from pg_tables where schemaname = 'public'").stdout.strip() == "0", "and the live database is still the empty one")
    compose("down")
    compose("up", "--no-start")
    compose("start", "db")
    wait_db()
    check(run("docker", "inspect", "-f", "{{.State.Status}}", "polka").stdout.strip() == "created", "the bot is made but not started")
    r = run(str(POLKA / "restore.sh"), dump, "--live", ok=False)
    check(r.returncode == 0 and "LIVE NOW: the restored dump" in r.stdout, "in the order of the runbook the restore works")
    check(sql("select count(*) from guilds").stdout.strip() == "2", "the data is back")
    check(run("docker", "inspect", "-f", "{{.State.Running}}", "polka").stdout.strip() == "true", "--live has started the bot")
    good("the normal run after it passes", play(VALUES, *start(image_id)))
    check(healthy() and sql("select count(*) from guilds").stdout.strip() == "2", "Polka runs on the restored data")


def main():
    if os.geteuid() or os.environ.get("GITHUB_ACTIONS") != "true":
        sys.exit("only on a throwaway CI machine, as root")
    WORK.mkdir(mode=0o700)
    vm = yaml.safe_load((ANSIBLE / "inventory.yml").read_text())["all"]["children"]["vms"]["hosts"]["polka"]
    vm |= {"ansible_connection": "local", "ansible_become": False}
    (WORK / "inventory.yml").write_text(yaml.safe_dump({"all": {"hosts": {"polka": vm}}}))
    # ADR-035 #5: GitHub's machine has a default ACL on /opt that makes umask do nothing; a fresh Debian has none
    if "system.posix_acl_default" in os.listxattr("/opt"):
        os.removexattr("/opt", "system.posix_acl_default")
    with open("/etc/hosts", "a") as hosts:  # ADR-035 #7: no made-up ping leaves this machine
        hosts.write("127.0.0.1 hc-ping.com\n")
    for c in containers():
        run("docker", "rm", "-f", c)
    image_id = stand_ins()
    values_and_switch(image_id)
    password(image_id)
    emergency(image_id)
    backup()
    rebuilt(image_id)
    sys.exit(bool(fail))


if __name__ == "__main__":
    main()
