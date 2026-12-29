# n8n

VM 125, `n8n.ixphat.xyz` ([ADR-015](../decisions/ADR-015-n8n-control-report.md), [R-079](../risk-register.md#r-079)). Every Tuesday at 09:00 it sends one message to Discord.

The workflow is code: `roles/n8n/files/report.js` writes the message, `control-report.json` holds the steps, `defaults/main.yml` the settings. Change it there. An edit in the web page is overwritten by the next Ansible run.

The run says "somebody changed the workflow or the webhook in the web page": first look whether the run before it failed halfway. Then the run itself made that change, and this run has repaired it. If it did not fail and you changed nothing yourself, somebody else was in: [go here](#somebody-else-was-in).

Commands "on VM 125" start from a root shell. On `admin.ixphat.xyz` or an admin PC:

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && rbw lock && ssh -t phat@192.168.1.25 sudo -i'; rbw lock
```

## First login

Do this right after the first run, because the page to make the owner account is open to whoever passes Authelia.

1. Open `https://n8n.ixphat.xyz`, log in with the passkey, and make the owner account: password from Vaultwarden, used nowhere else.
2. Settings, Personal, Two-factor authentication: turn it on, and keep the recovery codes in Vaultwarden.
3. Run `play services n8n`. It must not say "account without 2FA" any more.

## Try it by hand

Open the workflow and press **Execute workflow**. The message in Discord starts with "TEST, not the weekly run". healthchecks.io notes it, but it does not count as the weekly report.

To see a forced result: open the node **Checks**, run it once, press **Edit output** (the pencil), change the numbers, save, and execute the workflow.

- **Failed**: change the value of a line with `"m": "now"` to `"0"`.
- **No data**: delete that line, or change the value of a line with `"m": "last"` to a time that is too old.

**Edit output** replaces the whole answer of the node, so a short made-up answer works too: every check that is not in it says "no data".

A test with **Edit output** saves a new version of the workflow itself, not a copy, and unpinning does not undo that. So after every such test:

1. Unpin the data.
2. `play services n8n`, then with `--apply`. It reports that somebody changed the workflow: that was you.
3. `play services n8n` once more. It must say changed=0.

## No report came

healthchecks.io tells you at about 15:00 on Tuesday, by ntfy and email. On VM 125:

```bash
docker ps -a; docker logs --since 24h n8n | tail -50; journalctl -k --since 09:00 | grep nft- | tail
```

- The container does not run: `docker compose -f /opt/n8n/compose.yml up -d`.
- It runs: open the web page, Executions, and read which step is red.
- `nft-out-drop` with `UID=10125`: [an address changed](#an-address-changed).
- Discord refuses: the webhook was deleted. Make a new one, put it into the vault as `vault_n8n_discord_webhook_url`, and run `play services n8n --apply`.

Then press **Execute workflow** for the report of this week.

## A row says no data

| Text | What to do |
|---|---|
| The check could not run | The check itself has a problem: Grafana, "Results per check", or `journalctl -u homelab-check` on pve |
| No fresh result | The job on pve did not run: `systemctl status homelab-check.timer` on pve |
| No values for a part of the week | Prometheus or pve was off that long, or the check is new. Nothing to do if you know why; it ends by itself after 7 days |
| Prometheus did not answer | On CT 116: `systemctl status prometheus nftables`. Prometheus does not start without the firewall |
| GitHub gave no weekly run | Look at the [CI page](https://github.com/ixphat/homelab-iac/actions/workflows/security.yml). It is there: [an address changed](#an-address-changed) |
| The due dates could not be read | As above, or the format of `docs/roadmap.md` changed: CI tests that |

## An address changed

VM 125 may reach only the lists in `n8n_out` in `ansible/inventory.yml`. Compare them with the sources:

- GitHub: the `api` list in <https://api.github.com/meta>, only the lines without `:`.
- healthchecks.io: <https://healthchecks.io/ipv4.txt>.
- Discord: `getent ahostsv4 discord.com` must be inside the list.

Change the list, commit, CI green, then `play services n8n`, and with `--apply`.

## Is port 9090 still closed

Prometheus has no login: only the firewall of CT 116 keeps others out. After a change there, on `admin.ixphat.xyz` or an admin PC:

```bash
cd ~/homelab-iac && scripts/port-9090-proof.sh a
```

- `a` must say closed for VM 120, and `b` open for n8n. `c` restarts CT 116 and asks all the time, which takes about 3 minutes.
- It says OPEN: `systemctl stop prometheus` on CT 116 first, then look for the cause.
- It says NOT CLEAR: nothing is proven. Fix what it names and run it again.

## Update

Renovate says when there is a new version. Read the [release notes](https://github.com/n8n-io/n8n/releases) and the [advisories](https://github.com/n8n-io/n8n/security/advisories). Stay on stable releases.

1. Merge the new version and digest. The CI job `n8n` starts the real n8n with it, so it must be green.
2. `play update n8n`, then with `--apply`. The run makes a snapshot first.
3. Execute the workflow once by hand.

An older version may not open a newer database. The way back is the snapshot.

## Password or second factor is lost

On VM 125, for the second factor, with the address of your account in n8n:

```bash
docker exec n8n n8n mfa:disable --email=<your address>
```

For the password, run that line first, then this one. It removes the owner account from n8n and keeps the workflow:

```bash
docker exec n8n n8n user-management:reset && docker restart n8n
```

Then do the [first login](#first-login) again, at once.

## Somebody else was in

1. On VM 125: `docker stop n8n`.
2. What they could reach: the metrics in Prometheus, the webhook of the report channel, the address of the healthchecks.io check. No host, no password of another app.
3. Make a new webhook in Discord and delete the old one. Make a new check at healthchecks.io. Put both into the vault.
4. Restore VM 125 from a backup from before ([restore a backup](restore-a-backup.md)), or delete `/opt/n8n/data` and start from zero: only the history is lost.
5. `play services n8n --apply`, then the [first login](#first-login) with a new password.

## Remove n8n

1. In one commit: `n8n` out of `caddy_sites`, the inventory (with the rule for port 9090 on CT 116), `services.yml` and `software-drift.yml`; Prometheus back to `127.0.0.1:9090`; 125 out of `tofu_vm_ids`; `roles/n8n`, `terraform/n8n.tf` (first `prevent_destroy = false`); every line that `git grep -i n8n` still finds. `.github/` is its own commit. CI green.
2. `play services caddy,adguard,authelia,monitoring,gatus,docker --apply`, then `play host pve --skip-tags upgrade --apply`.
3. `tofu plan` shows one VM to destroy, 125, and nothing else. Apply, commit and push the state.
4. Delete the webhook in Discord, the check at healthchecks.io, the three vault values with their items in Vaultwarden, and the backups of guest 125 in Proxmox.
