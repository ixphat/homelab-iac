# fihnancee

The owner's finance app on VM 120 ([ADR-036](../decisions/ADR-036-fihnancee-on-vm-120.md), [R-084](../risk-register.md#r-084)): `https://fihnancee.ixphat.xyz`. Two containers, `fihnancee-app-1` and `fihnancee-db-1`. Everything is in `/opt/fihnancee`, the backups in `/opt/backups/fihnancee`.

Commands "on VM 120" start from a root shell. In the admin terminal:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.20 sudo -i'; rbw lock
```

## Go back to the version before

**Never roll back the whole VM for this app**: that would also undo newer passwords and files.

1. **On VM 120, find the backup of the update** by its time. The run also named it, after `Backup before it:`, `Backup:` or `Backup from before:`. No backup from that time, within 14 days, means the run stopped before it: way A

   ```bash
   cd /opt/fihnancee && ls -l /opt/backups/fihnancee; docker image ls localhost/fihnancee
   ```

2. **Name the old image**, with the old commit in place of `OLD`:

   ```bash
   sed -i 's|^FIHNANCEE_IMAGE=.*|FIHNANCEE_IMAGE=localhost/fihnancee:OLD|' .env
   ```

3. **Start it, in one of three ways:**
   - **A. The database is still the old one**: the run said `the update was taken back`, it stopped earlier (`nothing was updated`, `The app was not touched`, `Nothing was changed`), or the new version has no new file in the app's `db/migrations`. Nothing is lost: `./update.sh`
   - **B. The database update went through, but it only added something the old version leaves alone**, also when the run said `the app does not answer`. So far only from `e7d6673` back to `e632149`: migration 0007 only adds the table `prefs` (colours and language). Nothing is lost. Never `./update.sh` here, it refuses the old image because the database is newer:

   ```bash
   docker compose up -d --wait --no-deps app
   ```

   - **C. The database update went through, and B does not fit or does not help**: the old image needs the backup from step 1, with its name in place of `FILE`. What you entered after the update is lost, so write it down first:

   ```bash
   ./restore.sh /opt/backups/fihnancee/FILE --live; ./fihnancee-backup rights
   ```

4. **Look**: log in and see that the newest entries are there.
5. **The repo still names the new version**, so the next run installs it again:
   - **After A or C**, put the repo back first: `git revert` the commit of the new version, push, wait for CI, then `play services docker` and the same with `--apply`. Good: "No change.", or "Changed: started with the settings" when the deploy files differ.
   - **After B**, no revert: `update.sh` would refuse the old image and the run would stop. Do no real `services` run that includes `docker` until the repo names a repaired version. To restore a backup from after the update, first put the new image back into `.env`.

With the data this works for 14 days, as long as the backup is on the VM; after that, take it from a PC or B2. For A and C: if the new version also changed the PostgreSQL image in `compose.yaml`, do step 5 up to CI first, and copy the old `compose.yaml` to the VM before step 3.

The old image must still be on the VM. So delete an image only when the one after it has worked for a while. `e632149` stays.

## Secrets

Four, each 64 characters of only 0-9 and a-f, all different. Since `e7d6673` the app also takes other letters, but `e632149`, the way back, does not. Vaultwarden's generator makes them with only numbers switched on. In Vaultwarden and in `vault.yml`:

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

Before you send it, try it in [a throwaway copy on the PC](#does-it-log-what-i-enter). Then send it. The last line is the image ID as Docker on VM 120 shows it, and only that one counts:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock &&
ssh phat@192.168.1.20 < /tmp/fihnancee-image.tar "sudo docker load &&
sudo docker image inspect -f {{.Id}} localhost/fihnancee:COMMIT" && rm /tmp/fihnancee-image.tar'; rbw lock
```

1. In one commit: `fihnancee_commit` and `fihnancee_image_id` in `roles/fihnancee/defaults/main.yml`, and the five files in `roles/fihnancee/files/` from the same commit of the app, unchanged.
2. `play services docker`, then the same with `--apply`. The app is away for some seconds, and `update.sh` makes a backup first, also before a new PostgreSQL starts.
3. Log in and look at the last log lines. If something is wrong: [go back](#go-back-to-the-version-before).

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

It must not: container logs go to Loki for 30 days. The app on the server holds real data, so no made-up entry goes in there.

**Before a new version goes to the server**, in a throwaway copy on the PC that built the image. In the checkout of the app, with the commit in place of `COMMIT`:

```bash
bash -c 'set -eu; umask 077; mkdir ~/fihnancee-try
git archive COMMIT deploy | tar -x -C ~/fihnancee-try --strip-components=1; cd ~/fihnancee-try
{ echo COMPOSE_PROJECT_NAME=fihnancee-try; echo FIHNANCEE_IMAGE=localhost/fihnancee:COMMIT
echo ORIGIN=http://localhost:18085; echo PUBLISH=127.0.0.1:18085
for s in DB_ADMIN_PASSWORD DB_APP_PASSWORD DB_AUTH_PASSWORD AUTH_SECRET; do echo "$s=$(openssl rand -hex 32)"; done; } > .env
DOCKER=podman ./update.sh'
```

Good: "Changed: installed." Open `http://localhost:18085`, sign up with made-up data and enter one expense with the shop `Zebratest` and the amount `7391.42`. Then:

```bash
bash -c 'for c in app db; do podman logs fihnancee-try-$c-1 > /tmp/fihnancee-log 2>&1
echo "$c: $(wc -l < /tmp/fihnancee-log) lines, $(grep -cE "Zebratest|7391[.,]?42" /tmp/fihnancee-log) with my entry"
tail -n 15 /tmp/fihnancee-log; done; rm /tmp/fihnancee-log'
```

Good: both have some lines, `0 with my entry`, and the last lines show no names or amounts by eye. Then delete the copy and its data. If the first command stopped before `update.sh`, only delete the folder `~/fihnancee-try`:

```bash
bash -c 'cd ~/fihnancee-try && podman compose down -v && rm -r ~/fihnancee-try'
```

**After an update**, on VM 120. This counts the lines by kind and never prints their text:

```bash
for c in app db; do echo "$c:"; journalctl CONTAINER_NAME=fihnancee-$c-1 --since -1h -o cat |
sed -E 's/^(fihnancee is running|Stop it with|\[login\]|\[api\]).*/\1/; t; s/^[-0-9:. ]+ [A-Z]+ \[[0-9]+\] ([A-Z]+):.*/\1/; t; s/.*/other/' | sort | uniq -c; done
```

Good: the app has `fihnancee is running` and `Stop it with`, the database `LOG`. A few `[login]`, `[api]` or `ERROR` come from refused input. `DETAIL`, `STATEMENT` or `other` can hold what you entered: look at those lines yourself and paste them nowhere. No lines at all: use a longer time than `-1h`.

## No backup

healthchecks.io needs one check with the name `fihnancee-backup`, daily at 02:37, before the first run.

`JobFailed` for `fihnancee-backup`, or a mail from healthchecks.io. On VM 120: `journalctl -u fihnancee-backup -n 20`, fix it, then `systemctl start fihnancee-backup`.
