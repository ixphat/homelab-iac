# Polka

The owner's Discord bot on VM 124 ([ADR-035](../decisions/ADR-035-polka-install-backup-watch.md), [R-083](../risk-register.md#r-083)). Three containers: `polka` (the bot and its page), `polka-db` (PostgreSQL), `polka-tunnel` (Cloudflare Tunnel). No port is open, and none may be: the tunnel is the only way in.

Commands "on VM 124" start from a root shell. In the admin terminal:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.24 sudo -i'; rbw lock
```

**Never two bots with one token.** Each would act on the same event. Stop the old one first, then start here.

## First start

In this order:

1. **Bucket**: in Backblaze, make a private bucket for Polka, encryption on. Lifecycle: delete hidden files after 7 days.
2. **Key**: on a PC, the B2 key script with `create polka`. It makes a key for that bucket only, without the right to delete files. VM 120's key stays as it is.
3. **Pings**: in healthchecks.io, three checks: `polka-backup` (daily 02:20), `polka-offsite-backup` (daily 04:30), `polka-offsite-check` (Sunday 10:00). Each has an address of its own.
4. **Values**: put all of [the list](#values-in-the-vault) into `vault.yml`.
5. **Files**: `play services polka --apply` with `polka_start` off. It starts nothing.
6. **Repository**: once, on VM 124, before any timer is on. The backup never makes a repository by itself, so a wrong address cannot start a new one:

   ```bash
   systemd-run --pipe --wait -p User=offsite-backup -p EnvironmentFile=/etc/offsite-backup.env \
     -p CacheDirectory=offsite-backup -E RESTIC_CACHE_DIR=/var/cache/offsite-backup \
     /usr/local/bin/restic init
   ```

7. **Image**: [load it](#new-image) and read its ID.
8. **Start**: put `polka_commit` and `polka_image_id` into `roles/polka/defaults/main.yml` and `polka_start: true` into `group_vars/all/main.yml`. Commit and push. Then `play services polka` as a check run, the same with `--apply`, and both again for `monitoring`.
9. **Test**: `systemctl start polka-backup && systemctl start offsite-backup` on VM 124, then `scripts/polka-isolation-proof.sh live` from the admin terminal.

Then do one [restore](#restore) as a check, before real data is in it.

## Values in the vault

All start with `vault_polka_`. A run names what is missing or has the wrong form; it never shows a value.

| Name | What it is |
|---|---|
| `domain` | The name of the page, without `https://`. Never one under `ixphat.xyz` |
| `discord_token`, `discord_client_secret` | From the Discord application |
| `test_guild_id`, `owner_id` | Discord IDs of the server and of the owner; `owner_id` may be missing |
| `turnstile_site_key`, `turnstile_secret_key` | From Cloudflare Turnstile |
| `tunnel_token` | From the Cloudflare Tunnel |
| `postgres_password` | 32 to 64 letters and digits, no other characters |
| `offsite_repository` | `s3:https://s3.<region>.backblazeb2.com/<bucket>` |
| `offsite_key_id`, `offsite_key` | The two lines that the key script shows once |
| `offsite_password` | 24 characters or more: letters, digits and `-`. Without it the off-site copy is lost, so it also goes on paper |
| `ping_backup`, `ping_offsite_backup`, `ping_offsite_check` | The three addresses `https://hc-ping.com/…` |

## New image

The tag is the git commit, never `latest` or `test`. In a clean checkout of Polka on the PC:

```bash
bash -c 'tag=localhost/polka:$(git rev-parse --short HEAD) && podman build -t "$tag" . && podman save -o /tmp/polka-image.tar "$tag"'
```

Send it, still on the PC:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh phat@192.168.1.24 sudo docker load < /tmp/polka-image.tar && rm /tmp/polka-image.tar'; rbw lock
```

Then read the ID on VM 124. Podman on the PC can show another one, and only this one counts:

```bash
docker image inspect -f '{{.Id}}' localhost/polka:<commit>
```

1. Make a dump first: `systemctl start polka-backup`.
2. Put `polka_commit` and `polka_image_id` into `roles/polka/defaults/main.yml`, both in one commit.
3. `play services polka`, then the same with `--apply`.

To go back: put both old values back and run again. If the new version changed the database, also restore the dump from before.

## Polka is down

The page did not say `ok` for 5 minutes, or a container does not run or is not healthy. On VM 124:

1. `docker ps -a` shows the three containers, `docker logs --tail 50 polka` why the bot stopped. Often a value in `/opt/polka/.env` is wrong.
2. `cd /opt/polka && docker compose up -d` starts what is missing. Nothing runs at all: [Docker is down](alert-help.md#docker-is-down-on-polkas-machine).
3. All three are healthy, but the page is down: look at the tunnel, `docker logs --tail 50 polka-tunnel`, and at the domain in Cloudflare.

Did you stop it on purpose? Set a silence in Alertmanager, or the alerts come back.

## Stop all actions

You need both steps: the first works at once whatever the files say, but the next run would start the bot again; the second holds against every run.

1. On VM 124, at once. The bot is off, and its page too:

   ```bash
   docker stop polka
   ```

2. Then the lasting stop. The bot comes back, but takes no action:

   ```bash
   cd /opt/polka && sed -i 's/^EMERGENCY_STOP=.*/EMERGENCY_STOP=true/' .env && docker compose up -d polka
   ```

From then on `services polka` stops with a message, so that no run can lift it. `update polka` still updates the VM and leaves the bot alone. To keep the stop and run anyway, set `polka_emergency_stop: true` in `roles/polka/defaults/main.yml` and commit.

To end it, both places: the variable back to `false`, and on VM 124

```bash
cd /opt/polka && sed -i 's/^EMERGENCY_STOP=.*/EMERGENCY_STOP=/' .env && docker compose up -d polka
```

## Change the database password

PostgreSQL reads the password in `.env` only when its volume is empty. So the database comes first. On VM 124, it asks for the new password twice:

```bash
docker exec -it polka-db psql -U polka -c '\password'
```

Then put the same one into the vault and run `play services polka --apply` at once: until then the bot cannot make a new connection. A run with a password that does not fit changes nothing and says so. The same when the database does not run: start it with `docker compose up -d db` in `/opt/polka`.

Do not test a password inside the container without an address: the image trusts local connections and accepts any password there.

## Restore

`restore.sh FILE` only checks: it loads the dump into a second database, shows what is in it and deletes that one again.

**`restore.sh FILE --live` always starts the bot at the end**, also after an error. Make sure that no other bot uses the same token.

On a running VM:

```bash
/opt/polka/restore.sh /opt/backups/polka/latest/polka.dump --live
```

The last lines say which database is live. The one from before is kept under another name. Delete it with the command that is printed, when all is well: it holds members' data.

### On a rebuilt VM

`--live` stops before the switch when the container `polka` does not exist. So make the containers first, without starting them:

1. Build VM 124 from code, and run `play services polka --apply -e polka_start=false`. The files are there, nothing runs.
2. [Load the image](#new-image) with the commit that the repo names.
3. Get the last dump from B2, on VM 124:

   ```bash
   systemd-run --pipe --wait -p User=offsite-backup -p EnvironmentFile=/etc/offsite-backup.env \
     -p StateDirectory=offsite-backup -p CacheDirectory=offsite-backup -E RESTIC_CACHE_DIR=/var/cache/offsite-backup \
     /usr/local/bin/restic restore latest --host polka --target /var/lib/offsite-backup/restore
   ```

4. Make all containers, start only the database, and wait until it is `healthy`:

   ```bash
   cd /opt/polka && docker compose up --no-start && docker compose start db && docker compose ps
   ```

5. Restore. This starts the bot:

   ```bash
   /opt/polka/restore.sh /var/lib/offsite-backup/restore/opt/backups/polka/latest/polka.dump --live
   ```

6. Delete the folder `/var/lib/offsite-backup/restore`, then `play services polka --apply` as usual. It starts the tunnel and the timers.

## Data that must go

Old data is gone after about 28 days: 14 daily copies, the prune on Sunday, 7 days of hidden files in B2. Three things do not follow that rule, so delete them by hand:

- the database that a restore kept under another name;
- a dump that you copied to another folder;
- a snapshot of VM 124 from before an update, if it was kept: it holds the token and the database.

## Token leaked

Stop the bot (`docker stop polka`), make a new token in the Discord developer page, put it into the vault, run `play services polka --apply`. The old token is dead as soon as the new one exists. The steps for a machine that was taken over are in [incident response](../incident-response.md#compromised-or-corrupted-guest--restore).
