# Seafile: lost phone or stolen login

Do this from another PC, or from a phone at `https://admin.ixphat.xyz`. Not sure whether it is stolen? Do it anyway: you only have to sign in again.

1. **Cut its way in.** Remove the device at <https://login.tailscale.com/admin/machines>.
2. **End every login.** This restarts Authelia, then signs every device out of Seafile. Type `yes` when it asks.

   ```bash
   cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock
     ssh root@192.168.1.18 systemctl restart authelia && a=ok
     ssh -t phat@192.168.1.20 sudo seafile-sign-out && s=ok
     echo "Authelia: ${a:-FAILED}. Seafile: ${s:-FAILED}."'; rbw lock
   ```

3. **Read the last line.** Both `ok` is good. If one failed, run it again. Seafile fails again: if it says `DONE`, only the start failed, see below. If not, close Seafile until it is solved: the same command, with `sudo docker stop seafile` in place of `sudo seafile-sign-out`.
4. **Could the thief unlock the device?** Then its passkey and its other apps count too: [passkeys](../incident-response.md#passkeys-lost), then [the full list](../incident-response.md#lost-or-stolen-admin-pc-expertbook-or-fedora-pc).
5. **Sign in again** on the devices you still have. Look in Seafile for files that were changed or deleted, and take them back from the history, the trash or [a backup](restore-a-backup.md#seafile).

## Seafile does not start afterwards

The script wrote a dump first and printed its path. Open a root shell on VM 120:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.20 sudo -i'; rbw lock
```

There, try `docker start seafile` first. If it does not help, go back to the dump, with its path in the second line:

```bash
docker stop seafile
docker exec -i seafile-mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mariadb -uroot' < /var/backups/seafile-sign-out/<date-time>.sql
docker start seafile
```

This also brings the old logins back, so run `seafile-sign-out` again once Seafile works. When all is well, delete the dump: it holds the old keys.

## Why these steps

- Seafile keeps its own logins, so ending the Authelia session or changing the password does not end them ([R-050](../risk-register.md#r-050)). Authelia comes first, or the thief could sign in to Seafile again.
- `seafile-sign-out` deletes the browser sessions, the keys of apps and libraries, the sync keys and "remember this device". Seafile stops meanwhile, so nothing stays in its memory. Use this script, not the device list in Seafile.
- Not deleted: files, libraries, users, passwords and the admin's one-time code.
- Files already copied to the lost device stay on it.
- After a Seafile update the script may stop with "not the ones this script knows". It then changed nothing; compare its table list with the new version first.
- Tested on a scratch database with the tables of Seafile 13.0.32, not with real devices.

## Seafile itself was hijacked

Not tested yet. Stop it (`sudo docker stop seafile`) and keep `/opt/seafile-data` as evidence. The container knew every Seafile secret, so all of them are lost, not only the admin's password: the `vault_seafile_*` values and Seafile's own key in `seahub_settings.py`.

1. Set new `vault_seafile_*` values and the digest of the new OIDC secret (`vault_authelia_seafile_client_digest`).
2. Move `/opt/seafile-data` and `/opt/seafile-mysql` aside, then run `services` on `authelia,docker`: Seafile starts empty, with new passwords and a new key.
3. Bring back the files from a backup from **before** the first sign, through a [scratch Seafile](restore-a-backup.md#seafile), and upload them again.
