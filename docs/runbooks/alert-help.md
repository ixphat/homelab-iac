# Alert help

The commands behind the links in the Discord alerts (B-134). An alert says only what is wrong; this page says what to type. Alerts with a page of their own link there: [disks](disk-alert.md), [trap ports](../incident-response.md#trap-port-touched), [Immich](immich-on-demand.md), [certificates](self-signed-certs.md).

A root shell on a guest: Proxmox, pick the machine, Console. On pve: node `pve`, Shell. A playbook run: [run a playbook](run-a-playbook.md).

## Almost all sites are down

Every site goes through Caddy on CT 115.

1. In Proxmox, is CT 115 running? If not, start it.
2. On CT 115: `systemctl status caddy`, then `journalctl -u caddy -n 50`.
3. Caddy runs, but no site opens: DNS, see the next section.

## DNS is broken

AdGuard Home on CT 119 answers local names wrongly or not at all.

1. In Proxmox, is CT 119 running? If not, start it.
2. On CT 119: `systemctl restart adguardhome`, then `journalctl -u adguardhome -n 50`.
3. Still broken: `scripts/play services adguard --apply` writes its config again.
4. Keep Tailscale on. The way into pve is `https://pve.tail35e118.ts.net`; when your devices cannot resolve that name either, use pve's Tailscale address.

## The log storage is down

Loki on CT 116, or the relay in front of it. After a cold start it needs about 15 minutes, so wait that long first.

On CT 116: `journalctl -u loki -n 50`, then `journalctl -u alloy -n 50`. Restart the one with the error.

## Some measurements are missing

Prometheus gets no data from one of its sources. [Grafana, query `up == 0`](https://grafana.ixphat.xyz/explore) shows which one: `job` is the kind, `instance` the machine.

- `node`: `systemctl status prometheus-node-exporter` on that machine
- `pve`: `systemctl status pve-exporter` on CT 116
- `authelia`: Authelia on CT 118
- `prometheus`, `alertmanager`: `systemctl status prometheus prometheus-alertmanager` on CT 116
- `blackbox`, `blackbox-dns`, `blackbox-loki`: `systemctl status prometheus-blackbox-exporter` on CT 116

## Discord did not take an alert

This one comes through healthchecks.io, because Discord is the broken path.

1. On CT 116: `journalctl -u prometheus-alertmanager -n 50`. HTTP 429 means too many messages at once: they come a few minutes later, and nothing is left to do.
2. HTTP 401 or 404: the webhook is gone. Make a new one in the settings of that Discord channel, put it into ansible-vault (`vault_discord_webhook_url` or `vault_discord_webhook_url_later`), then run `services monitoring`, `services docker` and `host pve`. Proxmox keeps its own copy: delete the target `discord` in Proxmox first (B-78).

## A disk is almost full

- **A container, pve, Hermes (VM 122), authentik (VM 123) or Polka (VM 124)**: as root on that machine, `du -xh -d2 / | sort -h | tail -20` shows what grew. Often it is old packages: `apt-get clean`.
- **The app server (VM 120)**: `sudo docker system df`. Old images go away with `sudo docker image prune -a`; then look for large folders in `/opt`.
- **The photo disk** (`/mnt/data1tb` on pve): `sudo du -xh -d2 /mnt/data1tb | sort -h | tail -20`. Never format it.
- **Proxmox itself (local-lvm)**: delete old snapshots and guests that you no longer need. A full storage gives errors in every guest.

## A machine is running out of memory

- **The app server (VM 120)**: `sudo docker stats --no-stream` shows how much each app uses. If Immich is on, switch it off first: [Immich on demand](immich-on-demand.md).
- **Hermes (VM 122), authentik (VM 123), Polka (VM 124), n8n (VM 125)**, or when no app stands out: `ps -eo rss,comm --sort=-rss | head` shows the biggest programs, in KB.
- Since when: [the memory graph in Grafana](https://grafana.ixphat.xyz/d/rYdddlPWk).

## The morning checks do not run

`homelab-check` on pve writes its results every morning at 08:00. On pve:

1. `systemctl status homelab-check.timer`: is it active?
2. `sudo homelab-check --drift` runs every check now.
3. `journalctl -u homelab-check -n 50` shows the error. A line with `unsure` names the check that could not run, for example because a machine was off.

## A login that was not you

A failed try can also be a typing mistake of your own. Authelia locks a user for one hour after 5 wrong tries.

1. Not you: change your Authelia password, and look at the address in the alert. `.13` is one of your own devices through Tailscale, another address is a device in the house.
2. Was the login good, so someone is in? Follow [stolen admin PC](../incident-response.md#lost-or-stolen-admin-pc-expertbook-or-fedora-pc) for that device, and end all Authelia sessions with `systemctl restart authelia` on CT 118.

For a login in authentik: [its own page](authentik.md#a-login-or-change-that-was-not-you).

## Authelia did not restart

Authelia restarts every day at 05:00, which ends every open login. It has now run for more than 25 hours. On CT 118:

1. `systemctl restart authelia` ends the old logins now. You log in again.
2. `systemctl list-timers authelia-restart.timer`: is a next run listed? If not, run `services` for `authelia` ([how](run-a-playbook.md)).
3. `journalctl -u authelia-restart -n 20` shows an error, if there was one.

## No logs from a machine

Alloy on that machine sends its logs. On that machine: `systemctl status alloy`, then `systemctl restart alloy`. If it says that it cannot reach `192.168.1.16:3100`, look at CT 116.

## No fresh backup outside your home

On VM 120: `sudo journalctl -u offsite-backup -n 50` shows the last error. After a fix, `sudo systemctl start offsite-backup` runs it now, but never in the [no-touch windows](../policies/backup-policy.md#no-touch-windows).

## Proxmox gets no security updates

On pve: `sudo systemctl enable --now apt-daily-upgrade.timer`.

## A Grafana key runs out

The alert comes 30 days before one of these dates. After renewing, put the new date in `homelab-check` in `ansible/host.yml`.

- **2027-08-22, Grafana's package key** (B-36): Grafana publishes a new one; refresh the pin in `roles/monitoring` and `roles/alloy`.
- **2027-11-16, the token of the home page** (B-13): Grafana, Service accounts, new token into `vault_homepage_grafana_token`, then run `services docker`.

## The log reader can see too much

Alloy may only read the journal; an update of its package gives it the group `adm` again. Run the playbook for that machine, it takes the group away: `host pve` for pve, `services <machine>` for the others.

## Another firewall may replace yours

Proxmox has a second, newer firewall program. It takes over when `/etc/pve/nodes/pve/host.fw` has a line `nftables: 1`, and then your rules may no longer hold ([firewall plan](../security/pve-firewall-plan.md)). On pve:

1. `grep nftables /etc/pve/nodes/pve/host.fw`: remove that line if it is there.
2. `sudo nft list tables` must print nothing. If it prints a table, find the program that made it.

## The Tailscale rules do not match

The rules in Tailscale and [the copy in the repo](../tailscale-policy.hujson) differ. The check cannot see who changed what. Put [the live rules](https://login.tailscale.com/admin/acls) next to the repo copy; `sudo journalctl -u homelab-check -n 50` on pve names the part that differs.

- **The repo is right** (nobody should have changed the live rules, or a new rule in the repo was never applied): paste the repo copy into the editor in Tailscale and save.
- **The live rules are right** (you changed them there): put the change into the repo copy, commit, then run `host pve`, which gives pve the new copy.
- **Not you, and not in the repo's history**: someone has your Tailscale account. Save the repo copy first, then look at Logs and Users in Tailscale, and follow [stolen admin PC](../incident-response.md#lost-or-stolen-admin-pc-expertbook-or-fedora-pc).

## Unknown access

Every morning pve compares who has access on Proxmox, pve and every guest with the code (B-52). Something is there that the code does not know: an account, an SSH key, an admin group, a sudo rule, a Proxmox token or right. The check never changes anything. On pve, `sudo homelab-check --access` compares again now, without a message; an empty result is one `note` line and `done`.

1. **You did it, and only the order was wrong**: the list on pve comes from `host pve`. Put the change into the code, commit, push, run `host pve`, then `services <machine>`. The next check sends "No more unknown access".
2. **A rebuilt machine**: run `services <machine>`; it takes away the keys that the first start put there.
3. **You cannot explain it**: treat it as a break-in. Do not delete it yet: note the machine, the account and the time, and look at who logged in there (Grafana, Explore, `{host="<machine>"} |= "Accepted"`). Then take the access away and follow [incident response](../incident-response.md).

To take access away: `services <machine>` (or `host pve`) removes every SSH key that is not in the code for the accounts that the code manages. An account, a group, a sudo rule, a Proxmox token or right is removed by hand. Afterwards, `sudo homelab-check --access` must no longer show it.

What the check cannot see is in [ADR-014](../decisions/ADR-014-continuous-compliance-monitoring.md#build-notes-2026-12-27-c2-b-52-round-part-109).

## Access is missing

The code lists an account, key or right that a machine does not have. Nobody has too much access, but a login or a job may fail.

- **You are in the middle of a change**: run `services <machine>`, or `host pve` for pve and Proxmox.
- **You took something away on purpose**: take it out of the code too, or the next run brings it back.
- **Couldn't check who has access**: the log names the machine. It was off, too slow, or gave an answer that makes no sense. If it says that the list of known access is not usable, run `host pve`.

## Hermes refused a command

The bot obeys only your account, in one channel. The refusal worked; the question is who tried.

1. Who: Grafana, Explore, `{host="hermes"} |= "Unauthorized slash attempt"`. The number after `id=` is the Discord account. Your own number: you used another channel, and nothing is wrong.
2. Not yours: someone else is in the bot's private server. Remove them, and delete the server's invites.
3. You cannot explain it: stop the bot, see [Hermes page or agent compromised](../incident-response.md#hermes-page-or-agent-compromised).

## Polka tried to get into your home network

A container on VM 124 asked for a private address, or used IPv6. The firewall stopped it ([ADR-034](../decisions/ADR-034-polka-own-vm-lan-block.md)). Polka has no reason to do either. An address with colons is IPv6, and it can also be one on the internet.

1. Was it `scripts/polka-isolation-proof.sh`? Then nothing is wrong.
2. Not that: treat the container as taken over. On VM 124: `sudo docker stop <name>`, and keep its logs. Then [restore the machine](../incident-response.md#compromised-or-corrupted-guest--restore); it has no nightly image, so build it again from code.

## Docker is down on Polka's machine

On VM 124 Docker runs only while the firewall is loaded. A plain stop of `nftables` stops Docker too, and it stays down.

1. Bring all back: `sudo systemctl start docker`. It starts `nftables` first, then the containers that have a restart policy.
2. Look: `systemctl is-active nftables docker` must say `active` twice, then `sudo docker ps`.
3. It does not start: `journalctl -u nftables -n 20` names the bad rule. Fix it in the repo and run `services polka`. Do not take the dependency away.

## Software changed

The Monday check found a package, service or container that is not in [ansible/software-baseline](../../ansible/software-baseline), or one that is gone.

- **You did it**: put it in the list of that machine and commit, then run `host pve`, which copies the lists to pve.
- **Not you**: find out where it comes from before you approve it.

## Syncthing

- **A PC hasn't synced for days**: switch it on and check that Syncthing runs there.
- **A PC is behind**: open Syncthing on that PC and look for a paused folder, a full disk or an error.
- **A folder does not sync, or Syncthing does not answer**: on VM 120, `sudo docker ps` shows whether the container runs; the page of Syncthing opens only through an SSH tunnel to port 8384. `sudo journalctl -u syncthing-check -n 50` has the details.
