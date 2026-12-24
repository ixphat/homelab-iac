# Pocket ID (trial)

CT 123, `id.ixphat.xyz`, login for Grafana only ([ADR-030](../decisions/ADR-030-pocket-id-trial.md), [R-077](../risk-register.md#r-077)). The trial ends on the date in B-129: without a decision, Grafana goes back to Authelia and CT 123 is deleted.

## Install day

Each step waits for the one before it. No run between 01:45 and 04:50, or between 06:00 and 07:00. Not before 2026-12-27 15:12 (ADR-030 #2), and R-077 is signed before step 4 opens the site.

1. **Vault** (ExpertBook): `vault_pocketid_encryption_key`, 64 letters and digits, generated in Vaultwarden. Commit, push, CI green.
2. **Guest** (ExpertBook): `tofu plan` shows one guest to add and nothing else; apply; commit and push the state at once.
3. **Pocket ID** (ExpertBook, not `admin`: CT 121 cannot reach a new guest until its own run): `scripts/play services pocketid`, then `scripts/play services pocketid,terminal --apply`. SSH asks once about the new host key. The run creates the admin `phat` and fails if `/setup` is still open; `terminal` gives CT 121 the way to CT 123.
4. **Site** (`admin`), straight after, because CT 116 takes CT 123's logs only from here on: `play services caddy,adguard,authelia,monitoring,gatus,docker`, then with `--apply`. Grafana still logs in through Authelia.
5. **Passkeys**: [get a one-time link](#both-passkeys-lost), open it at once, add the first passkey, then sign in with it and add the second one.
6. **Group and client** (browser, `id.ixphat.xyz`, Administration):
   - Group: name `admins`, member `phat`. Grafana reads the name, so it must be exactly this.
   - Client: name `Grafana`, callback URL `https://grafana.ixphat.xyz/login/generic_oauth`, PKCE on, device code flow off, allowed group `admins`.
   - Pocket ID shows the client secret once: save it in Vaultwarden at once. The client ID is not secret.
7. **Vault** (ExpertBook): `vault_grafana_pocketid_client_secret`. In the same push: `monitoring_grafana_pocketid_client_id` and `monitoring_grafana_idp: pocketid` in `roles/monitoring/defaults/main.yml`.
8. **Grafana** (`admin`): `play services monitoring`, then with `--apply`.
9. **Tests**, all before the trial starts:
   - The real `/setup` answers: `https://id.ixphat.xyz/signup/setup` offers no setup, and Pocket ID's audit log shows one account created.
   - Grafana logs in through Pocket ID as a second user, `phat@id.ixphat.xyz`, role Editor. The old user is unchanged.
   - [Back to Authelia](#back-to-authelia): Grafana logs in as the old user. Then the same line without `-e` brings Pocket ID back.
   - Both passkeys, and one login with a one-time link.
   - "Sign out everywhere" in Pocket ID: is Grafana still open?
   - On CT 123, `timeout 5 bash -c '</dev/tcp/1.1.1.1/443'; echo $?` prints 0 as root, and not 0 with `runuser -u pocketid --` in front of `timeout`.
   - CT 123's lines are in Loki.
   - RAM of CT 123 and free memory on pve.
10. **Records**: the software baseline with `play software-drift pocketid --apply -e software_baseline_write=true`, commit it with the evidence entry and the end date in B-129 and R-077. Then `play host pve --skip-tags upgrade`, check and `--apply`: pve's own checks learn about CT 123.

## Back to Authelia

One run, on `admin.ixphat.xyz`:

```bash
cd ~/homelab-iac && play services monitoring --apply -e monitoring_grafana_idp=authelia
```

It holds until the next normal run. To make it stay, commit `monitoring_grafana_idp: authelia`. If neither provider works, use Grafana's local admin ([incident response](../incident-response.md)).

## Both passkeys lost

The link signs `phat` in once, within an hour, and allows a new passkey. It is a login: never paste it into a chat, and open it at once, because Caddy's access log keeps its path with the code. On `admin.ixphat.xyz` or an admin PC (asks for the sudo password):

```bash
ssh -t phat@pve.tail35e118.ts.net 'sudo pct exec 123 -- /usr/local/sbin/pocketid-login-code'
```

Without a loaded SSH key, use the root pattern in [rbw secrets](rbw.md).

## Pocket ID is down

1. [Back to Authelia](#back-to-authelia), if Grafana is needed.
2. `systemctl status pocketid`, `journalctl -u pocketid -n 50` on CT 123.
3. The database is `/var/lib/pocketid/data` on CT 123, in the nightly vzdump. A restored copy opens only with the same `vault_pocketid_encryption_key`.
4. Before CT 123 starts with an empty database (rebuild, lost data): take `id` out of `caddy_sites` and run `caddy`. Otherwise `/setup` is open to the LAN and tailnet until Ansible closes it: Caddy asks only before a new route.

## Suspected misuse

1. Stop CT 123 on pve: `sudo pct stop 123`.
2. Open Grafana's local admin and switch the provider in one run: `play services monitoring --apply -e monitoring_grafana_idp=authelia -e monitoring_grafana_password_login=true`.
3. As `admin`, delete the user `phat@id.ixphat.xyz` and any user you do not know: that also ends their sessions.
4. Commit `monitoring_grafana_idp: authelia`, then `play services monitoring --apply`, which closes the password login again.
5. Read Pocket ID's audit log from a copy of the database.

## Update

Renovate proposes the version. Copy the SHA-256 of `pocket-id_linux_amd64` from the release's `checksums.txt` into `roles/pocketid/defaults/main.yml`, commit, push, CI green, then `play update pocketid` and the same with `--apply`. The check run ends red at "Deployed binary is the pinned one", because it does not replace the binary; any other red is real. There is no way back to an older version except the snapshot or a backup.

## Delete everything

1. Commit `monitoring_grafana_idp: authelia`, then `play services monitoring --apply`. Log in to Grafana once.
2. Remove `id` from `caddy_sites`, `pocketid` from the inventory and `services.yml`, `roles/pocketid`, the Pocket ID parts of `roles/monitoring` and `roles/caddy`, `software-baseline/pocketid.txt`, `host="pocketid"` in the two Grafana dashboards, its card in `roles/homepage`, its manager in `renovate.json`, `id` in `scripts/test-caddy-guard.sh`, the Pocket ID part of the firewall and Grafana tests, the CI steps that run a deleted test, the rows in the inventory and overview docs, and `terraform/pocketid.tf`. Several commits (`.github/` on its own), one push, CI green.
3. Apply the six site hosts: `caddy,adguard,authelia,monitoring,gatus,docker`. This removes the route, the DNS name and the checks. Then `play host pve --skip-tags upgrade --apply`, or pve's weekly check looks for a guest that is gone. From the ExpertBook: `scripts/play services terminal --apply`, which takes CT 123 out of CT 121's firewall.
4. `tofu plan` shows one guest to destroy, CT 123 and nothing else; apply; commit and push the state.
5. Remove both vault values, and both items in Vaultwarden.
6. Delete CT 123's backups in Proxmox (`backup-hdd`, only the files of guest 123). They are not pruned once the guest is gone.
7. Delete both passkeys for `id.ixphat.xyz` in Vaultwarden and Windows.
8. The Grafana user `phat@id.ixphat.xyz` has no way in any more. To remove it: one run with the break-glass login, delete the user, one run without it.
9. Close B-129 and R-077, set ADR-030 to rejected, evidence entry.
