# authentik (trial)

VM 123, `iam.ixphat.xyz`, login for Grafana only ([ADR-033](../decisions/ADR-033-authentik-trial.md), [R-080](../risk-register.md#r-080)). The trial ends on the date in B-135: without a decision, [everything is deleted](#delete-everything).

Settings are code (`roles/authentik/templates/homelab.yaml.j2`, `iam_access` in `group_vars`). Only people are made, moved and closed in the web page.

A login at authentik lasts 12 hours, one through `authentik-link` 24 hours. In a browser window that still has it, Grafana opens without asking for a passkey. To test a login, close every private window first.

Commands "on VM 123" start from a root shell. On `admin.ixphat.xyz` or an admin PC:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.23 sudo -i'; rbw lock
```

## A person joins, moves or leaves

The admin page is `https://iam.ixphat.xyz/if/admin/`, under Directory, Users.

- **Joins**: make the user (internal, active, no password), put them in **one** group `department-…`, and create a recovery link. The person opens it once and makes a passkey. A person in no department, or in two, has no role anywhere.
- **Moves**: in this order: **deactivate, change the department, activate**. Closing ends every session. Without it, a Grafana that is already open can keep the old role.
- **Leaves**: deactivate. The session in authentik ends at once, an open Grafana within about 5 minutes. Do not delete the account: the history points to it.

Which department may do what is the table `iam_access` in `ansible/group_vars/all/main.yml`. A new app or role is one more entry there, a commit, and `play services authentik`.

**One-time links are logins.** Open one in a new private window, at once, and never paste it into a chat. Grafana shows its address with the secret part cut out, but the log on the machine itself keeps it. A link that was opened is dead, also when no passkey was made: then create a new one. If creating it fails with a server error, the person's old link has expired but is not cleaned up yet: wait 5 minutes and try again.

## Both passkeys are lost

This needs no working login and no other admin, only the way to VM 123. On VM 123:

```bash
authentik-link
```

It prints a link that logs `phat` in once, within 10 minutes. Open it in a new private window, add a passkey in the settings of your account, delete the lost ones there, and add the second one. Test both before you close the window.

A person of the staff who lost a passkey gets a new recovery link in the admin page. Delete the old passkey there too.

## authentik is down

Grafana logs its users out within about 5 minutes, because it cannot renew their login. No other app uses authentik.

1. The way in: `play services monitoring --apply -e monitoring_grafana_password_login=true`, then the local `admin` (password in Vaultwarden, R-023). The next normal run shuts it again.
2. For longer: [back to Authelia](#back-to-authelia).
3. On VM 123: `docker ps -a`, then `docker logs --tail 50 authentik-server`, the same for `authentik-worker` and `authentik-postgres`. `docker compose -f /opt/authentik/compose.yml up -d` starts what is missing.
4. Docker itself does not run: `systemctl status docker; journalctl -u docker -n 30`. It refuses to start when the port rules in `/etc/docker-user.rules` do not load.
5. Database broken: [restore](#restore).

## Back to Authelia

One run on `admin.ixphat.xyz`:

```bash
cd ~/homelab-iac && play services monitoring --apply -e monitoring_grafana_idp=authelia
```

You log in as your old Grafana user again. The switch does not end sessions that are already open: if a stranger may be in, run `docker stop authentik-server` on VM 123 first and wait 10 minutes. It holds until the next normal run. To make it stay, commit `monitoring_grafana_idp: authelia`.

## A login or change that was not you

1. A stranger is in, or you are not sure: stop the web server first. Nobody can log in then, and Grafana ends its sessions. On VM 123: `docker stop authentik-server`.
2. Read what happened, in Grafana's logs or on VM 123: `docker logs --since 24h authentik-server | grep 'Created Event'`.
3. Start it again with `docker start authentik-server`. Then, in the admin page: close the account, delete passkeys you do not know, and delete the open sessions of `phat`.
4. In Grafana, look for a user you do not know and delete it.
5. It was your own account: get a new link with [authentik-link](#both-passkeys-are-lost), delete **all** passkeys, make two new ones.
6. Settings changed too: [the next run puts them back](#the-settings-changed).

What a failed login shows:

- A name that does not exist, a closed account, and a passkey whose proof is wrong: one message in Urgent.
- **A passkey that authentik does not know, and a page that was opened and left: no line in the log, so no message.** No message does not mean that nobody tried.
- The logs hold what was typed in the name field.

## The settings changed

Somebody changed more than a person: a flow, an app, a group, a system setting. An Ansible run or an update does not cause it.

1. See what differs, on VM 123: `authentik-settings check`. It prints names, never values.
2. It was you: put the change into the repo, or drop it.
3. Not you: [do this first](#a-login-or-change-that-was-not-you).
4. `play services authentik`, then with `--apply`: our own settings are as in the repo again. The run lists what somebody changed. Something **added** by hand is not removed: delete it in the admin page and run again.

## No fresh backup

The job `authentik-nightly` runs at 02:45: it dumps the database and compares the settings. If it fails, Discord says "The authentik backup failed" the same night, also when only the comparison failed. On VM 123:

```bash
systemctl status authentik-backup; journalctl -u authentik-backup -n 30; ls -l /opt/authentik/backup
```

A second run on the same day replaces that day's dump. Try again with `systemctl start authentik-backup`, outside the [no-touch windows](../policies/backup-policy.md#no-touch-windows).

## Restore

The newest 14 dumps are on VM 123, one per night and one per update, and in the nightly backup of the whole VM. Both are on the same server: if it is lost, the staff, the passkeys and the history are lost (accepted for the trial, ADR-033). On VM 123, with a name from `/opt/authentik/backup`, without `.dump`:

```bash
authentik-restore test 2026-12-31
```

`test` fills a second database, counts people, passkeys and history in both, and removes it again. `real` in the place of `test` fills a new database first, then swaps it with the live one and keeps the old one as `before_restore`. If the backup is damaged, nothing changes. After `real`:

1. `play services authentik --apply`: the settings are then as in the repo.
2. **Everything about people is as on the day of the backup.** Close again who left since then, and check the passkeys and the departments.

A dump opens only with the same `vault_authentik_secret_key`.

## Update

Renovate says when there is a new version. Never skip a major version (2026.11 to 2027.2).

1. Read the release notes. In `scripts/test-authentik.py`, set `FIRST` to the version that runs now and `NEXT` to the new one, or CI stays red. Merge both with the new version and digest, CI green.
2. `play update authentik`, then with `--apply`. The run makes a snapshot and a dump named `<date>-before-<version>`, and stops the web server while the database changes. `play services authentik` with a new version makes the dump too, but no snapshot.
3. Log in to Grafana once.

After a new version of **Grafana**, start the big test by hand: `gh workflow run authentik.yml`. It does not start by itself for that.

A second try on the same day keeps the first dump, so a half-changed database never replaces it. If people changed in between, rename the first one before you try again. Never run `docker compose down` before an update: without the old container the run cannot see that the version changes, and makes no dump.

An older version cannot open the new database. The way back is the old version in the repo **and** a `real` restore of the dump from before.

## Delete everything

1. Commit `monitoring_grafana_idp: authelia`, then `play services monitoring --apply`. Log in to Grafana once.
2. Remove: `iam` in `caddy_sites`; `authentik` in the inventory, `services.yml` and `software-drift.yml`; `iam_access`, `authentik_apps` and 123 in `tofu_vm_ids`; `roles/authentik`; every line `grep -ri authentik ansible scripts renovate.json .github` still finds; `terraform/authentik.tf`; the rows in the inventory and overview docs. `.github/` is its own commit. One push, CI green.
3. `play services caddy,adguard,authelia,monitoring,gatus,docker --apply` (Authelia's settings read the site list), then `play host pve --skip-tags upgrade --apply`. From a PC: `scripts/play services terminal --apply`.
4. `tofu plan` shows one VM to destroy, 123, and nothing else. Apply, commit and push the state.
5. Remove the three vault values and their items in Vaultwarden, and both passkeys for `iam.ixphat.xyz`.
6. Delete the backups of guest 123 in Proxmox (`backup-hdd`): they are not pruned once the guest is gone.
7. Delete the Grafana users that end in `@iam.ixphat.xyz`, in one run with the break-glass login.
8. Close B-135 and R-080, set ADR-033 to rejected and ADR-010 back to accepted, evidence entry.
