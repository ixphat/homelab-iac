# Immich on demand

Turn an Immich instance on for an evening, or change whether it is off by default (B-132). Off means stopped: photos, database and volumes stay.

`immich_on` in [group_vars](../../ansible/group_vars/all/main.yml) is the only place that says whether an instance is on. Homepage, Gatus, Prometheus, the night stop, `homelab-check` and the software drift check read it.

For an instance that is off, `homelab-check` only asks that a dump still exists, and shows "off on purpose" instead of "passed". The software drift check leaves its containers out, running or not.

## Use an instance that is off

On `admin.ixphat.xyz` or an admin PC, for `family` or `camellia`:

```bash
cd ~/homelab-iac && scripts/immich-switch.sh start camellia
```

- It is ready when the command ends. After an update the first start takes longer, because Immich upgrades its database.
- You do not have to stop it. `immich-night-stop` on VM 120 does that at 05:00, after Immich's own dump (02:00), the VM backup (03:00) and the off-site backup (04:30).
- Homepage still says "Off on purpose" while you use it, and nothing watches it: it shows the setting, not the moment.
- A page that says 502 means the instance is off.
- `scripts/immich-switch.sh stop camellia` stops it earlier. What you changed since the last dump is then only in the database itself and in the next VM backup, until the next dump.

## The night stop

It waits up to 30 minutes while the off-site backup runs, a dump is being written, or someone is logged in to VM 120 over SSH, which includes an Ansible run that is working on VM 120. Then it checks the dump. If that fails, or the wait is too long, Immich stays on until the next night, and `syncthing-check` reports the failed unit in Discord at 08:00. The reason is in `journalctl -u immich-night-stop` on VM 120.

It cannot see the VM backup from inside the VM and does not wait for it. That does no harm: vzdump saves the state of the moment it started, and at 05:00 it is normally long done.

An Ansible run leaves an instance that you are using alone, except when it restarts Docker itself (a new Docker version or daemon setting). Then the instance is off until you start it again.

## Is the dump complete?

```bash
cd ~/homelab-iac && scripts/immich-switch.sh check camellia
```

"dump OK" means: under 4 hours old, readable to the end, with PostgreSQL's own end line, and as many photos and videos as the live database. The instance must be running. It does not prove a restore; that is the [restore test](restore-test.md).

## Change the setting

1. Set the instance in `immich_on` to `true` or `false`, commit, push, wait for CI.
2. Run `host` with the limit `pve` first, then on the same day `services` with the limit `docker,monitoring,gatus`. `homelab-check` carries the setting from the moment of its own run, so with the other order it would still expect a new dump.
3. Off: the run does not stop it. The night stop does, at 05:00, after that night's dump passed the check. On: the run starts it.

After an Immich update, start each instance that is off once, on the same day: the update run cannot test it, and its database is only upgraded at that first start. The night stop then checks its dump.

## What still covers an instance that is off

| Copy | family | camellia |
|---|---|---|
| Nightly VM backup, on the data disk | Database | Database |
| Immich's last 14 dumps, on the data disk | Yes | Yes |
| Backblaze B2, Syncthing, USB drive | No (B-133) | Photos and dumps |

Immich deletes old dumps only right after it wrote a new one, so none disappears while it is off (read in v3.4.3's code).

## Way back

Set both to `true` and run as above. To drop the whole feature, revert its commit and run the same two playbooks. Then remove the leftovers on VM 120 by hand: disable `immich-night-stop.timer`, delete its two unit files and the two scripts `immich-night-stop` and `immich-dump-check` in `/usr/local/sbin`.
