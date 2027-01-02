# fihnancee

The owner's finance app on VM 120 ([ADR-036](../decisions/ADR-036-fihnancee-on-vm-120.md), [R-084](../risk-register.md#r-084)): `https://fihnancee.ixphat.xyz`. Two containers, `fihnancee-app-1` and `fihnancee-db-1`. Everything is in `/opt/fihnancee`, the backups in `/opt/backups/fihnancee`.

Commands "on VM 120" start from a root shell. In the admin terminal:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.20 sudo -i'; rbw lock
```

## Go back to the version before

**Never roll back the whole VM for this app**: that would also undo newer passwords and files.

1. **On VM 120, find the backup of the update** by its time. The run also named it: `Changed: new version. Backup before it:`

   ```bash
   cd /opt/fihnancee && ls -l /opt/backups/fihnancee; docker image ls localhost/fihnancee
   ```

2. **Name the old image**, with the old commit in place of `OLD`:

   ```bash
   sed -i 's|^FIHNANCEE_IMAGE=.*|FIHNANCEE_IMAGE=localhost/fihnancee:OLD|' .env
   ```

3. **Start it, in one of two ways:**
   - **The database is still the old one**: the run said `the update was taken back`, or the new version has no new file in the app's `db/migrations`. Nothing is lost: `./update.sh`
   - **The database update went through**, also when the run then said `the app does not answer`: the old image needs the backup from step 1, with its name in place of `FILE`. What you entered after the update is lost, so write it down first:

   ```bash
   ./restore.sh /opt/backups/fihnancee/FILE --live; ./fihnancee-backup rights
   ```

4. **Look**: log in and see that the newest entries are there.
5. **Put the repo back before the next run**, or that run installs the new version again: `git revert` the commit of the new version, push, wait for CI, then `play services docker` and the same with `--apply`. Good: "No change.", or "Changed: started with the settings" when the deploy files differ.

With the data this works for 14 days, as long as the backup is on the VM; after that, take it from a PC or B2. If the new version also changed the PostgreSQL image in `compose.yaml`, do step 5 up to CI first, and copy the old `compose.yaml` to the VM before step 3.

The old image must still be on the VM. So delete an image only when the one after it has worked for a while.

## Secrets

Four, each 64 characters of only 0-9 and a-f, all different, as the app's guide asks. Vaultwarden's generator makes them with only numbers switched on. In Vaultwarden and in `vault.yml`:

| Name | For | Lost or changed |
|---|---|---|
| `vault_fihnancee_db_admin_password` | The database's administrator | Counts only on the first start. A run with another value stops |
| `vault_fihnancee_db_app_password` | The app's own data | Made for the first start. Changing it later is not tested |
| `vault_fihnancee_db_auth_password` | The login tables | As above |
| `vault_fihnancee_auth_secret` | Logins, authenticator, backup codes | With another one the authenticator and the backup codes stop working. A run with another value stops |

The paper copy of the vault password opens all four.

**Start again with new secrets, only while nobody has signed up**: on VM 120 `cd /opt/fihnancee && docker compose down -v`, which deletes the database, then a normal run.

## New version

On the PC, in a clean checkout of the app, with the commit in place of `COMMIT`:

```bash
bash -c 'i=localhost/fihnancee:COMMIT && rm -f /tmp/fihnancee-image.tar && podman build -t $i . && podman save -o /tmp/fihnancee-image.tar $i'
```

Send it. The last line is the image ID as Docker on VM 120 shows it, and only that one counts:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock &&
ssh phat@192.168.1.20 < /tmp/fihnancee-image.tar "sudo docker load &&
sudo docker image inspect -f {{.Id}} localhost/fihnancee:COMMIT" && rm /tmp/fihnancee-image.tar'; rbw lock
```

1. In one commit: `fihnancee_commit` and `fihnancee_image_id` in `roles/fihnancee/defaults/main.yml`, and the five files in `roles/fihnancee/files/` from the same commit of the app, unchanged.
2. Only if the PostgreSQL line in `compose.yaml` changed: first `/opt/fihnancee/fihnancee-backup` on VM 120, because `update.sh` starts the new PostgreSQL before its own backup.
3. `play services docker`, then the same with `--apply`. The app is away for some seconds, and `update.sh` makes a backup first.
4. Log in and look. If something is wrong: [go back](#go-back-to-the-version-before).

## Restore

On VM 120, in `/opt/fihnancee`. The first line only checks a backup, the second puts it in place and backs up the data from before:

```bash
./restore.sh /opt/backups/fihnancee/FILE
./restore.sh /opt/backups/fihnancee/FILE --live; ./fihnancee-backup rights
```

From B2, into a temporary folder:

```bash
( set -euo pipefail; set -a; . /etc/offsite-backup.env; set +a
restic --no-cache restore latest --host docker --include /opt/backups/fihnancee --target /root/fihnancee-restore )
ls -l /root/fihnancee-restore/opt/backups/fihnancee
```

Delete `/root/fihnancee-restore` afterwards. On a new VM: the same four secrets and the same address, a normal run, then the restore. Passkeys belong to the address.

## Does it log what I enter?

It must not: container logs go to Loki for 30 days. After the first run and after each new version, enter one made-up expense with the shop `Zebratest` and the amount `7391.42`, then on VM 120:

```bash
for c in app db; do journalctl CONTAINER_NAME=fihnancee-$c-1 --since -1h -o cat > /tmp/fihnancee-log
echo "$c: $(wc -l < /tmp/fihnancee-log) lines, $(grep -cE 'Zebratest|7391[.,]?42' /tmp/fihnancee-log) with my entry"
tail -n 15 /tmp/fihnancee-log; done; rm /tmp/fihnancee-log
```

Good: both have some lines, `0 with my entry`, and the last lines show no names or amounts by eye. Then delete the expense. No lines at all proves nothing: restart the app with `docker restart fihnancee-app-1` and look again.

## No backup

healthchecks.io needs one check with the name `fihnancee-backup`, daily at 02:37, before the first run.

`JobFailed` for `fihnancee-backup`, or a mail from healthchecks.io. On VM 120: `journalctl -u fihnancee-backup -n 20`, fix it, then `systemctl start fihnancee-backup`.
