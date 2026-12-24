# Add a service

End-to-end steps for a new service in its own LXC container. A compose app on VM 120 skips the guest steps; see [Compose app on VM 120](#compose-app-on-vm-120). The walkthrough of an existing service is [from code to running service](../concepts/code-to-service.md).

## Order

| # | Step | Who | Proof |
|---|---|---|---|
| 1 | Guest, inventory, role, play, route in one or more commits | Agent or owner | Pre-push gate, CI green |
| 2 | `tofu plan`, then apply; commit and push the state at once | Owner applies | Plan shows one guest added, nothing changed or destroyed |
| 3 | `services.yml --limit <host>` check run, then the real run | Owner | `--diff` output, role health check |
| 4 | `services.yml` check, then real, on the hosts that read `caddy_proxies`: `--limit caddy,adguard,authelia,monitoring,gatus,docker` | Owner | Site answers, probe and Gatus green |
| 5 | Software baseline, records, evidence | Agent or owner | `software-drift.yml` passes, generators `--check` pass |

Each run starts from a pushed, CI-green `main`: the CM-01 guard refuses anything else ([run a playbook](run-a-playbook.md)).

## 1. Address and ID

Pick a free address in .11–.49. The VMID is 100 + the last octet; rule HL-04 fails CI if tofu and the inventory disagree on either.

## 2. Guest (OpenTofu)

Copy an existing CT file, for example [terraform/gatus.tf](../../terraform/gatus.tf), to `terraform/<host>.tf` and change the name, `vm_id`, hostname, address and size. Keep:

```hcl
  unprivileged = true # HL-04
  lifecycle {
    ignore_changes = [operating_system[0].template_file_id, initialization[0].user_account]
  }
```

Add `protection = true` if the guest holds data that cannot be rebuilt. Plan: skill `tofu-plan`, or

```bash
cd ~/homelab-iac && rbw unlock && scripts/rbw-tofu -chdir=terraform plan; rbw lock
```

The state file is encrypted and committed: apply only from an up-to-date `main`, then commit and push `terraform/terraform.tfstate` straight away.

## 3. Inventory

Add the host under `containers` in [ansible/inventory.yml](../../ansible/inventory.yml), with only the ports it needs, each from Caddy only:

```yaml
        myapp:
          ansible_host: 192.168.1.21
          firewall_rules:
            - tcp dport 8080 ip saddr {{ hostvars['caddy']['ansible_host'] }} accept # only via Caddy
```

Add it to the `alloy` group so its journal reaches Loki.

## 4. Role and play

Create `ansible/roles/<host>/`:

| File | Content |
|---|---|
| `defaults/main.yml` | Version and SHA-256 of every download (rule HL-02); secrets only as `{{ vault_* }}` (rule HL-05) |
| `tasks/main.yml` | Install, config, systemd unit, service user |
| `tasks/update.yml`, `tasks/health.yml` | Used by `update.yml`: version bump, then a check that the service works |

Add a play to [services.yml](../../ansible/services.yml) that applies the role and then `firewall` (rule HL-03):

```yaml
- name: My app
  hosts: myapp
  roles:
    - myapp
    - firewall
```

New secrets go into `vault.yml` with `ansible-vault edit`; generate each value in Vaultwarden first ([secrets](../concepts/secrets.md)).

## 5. Route and login

Add an entry to `caddy_sites` (the source of `caddy_proxies`) in [group_vars/all/main.yml](../../ansible/group_vars/all/main.yml):

```yaml
  - name: myapp
    backend: 192.168.1.21:8080
    probe: /health # a path that answers 200 without login
    auth: true # Authelia forward auth; leave out if the app uses OIDC
```

This one entry gives the site a Caddy route, local DNS records on AdGuard Home, a blackbox probe with `SiteDown`, a Gatus endpoint and a Homepage card (details in `homepage_cards`, optional). The wildcard certificate already covers the name.

For an app with OIDC, add a client to `authelia_oidc_clients` in [roles/authelia/defaults/main.yml](../../ansible/roles/authelia/defaults/main.yml) with the PBKDF2 digest of its secret in the vault.

## 6. Backup

vzdump backs up every guest nightly (`--all 1`); nothing to add for the guest itself. Data that cannot be rebuilt also needs an app-level backup and a row in the [backup policy](../policies/backup-policy.md#scope).

## 7. Records

- `scripts/software-inventory.py` regenerates the [software inventory](../software-inventory.md) from the new pins; commit the result.
- After the first real run, write the host's software baseline with `software-drift.yml -e software_baseline_write=true --limit <host>` and commit `ansible/software-baseline/<host>.txt`.
- A new container also adds its service line (`service pve-container@<VMID>.service`) to pve's list, so refresh `ansible/software-baseline/pve.txt` too, then run `host.yml` on pve, which copies the lists there (B-98).
- Add the guest to the [asset inventory](../inventories/asset-inventory.md); record a technology choice as an ADR; add one evidence entry for the rollout.

## Compose app on VM 120

1. Role with `tasks/main.yml`, `templates/compose.yml.j2` and a dedicated uid; the image pinned by tag and digest (rule HL-01), as in [roles/homepage/defaults/main.yml](../../ansible/roles/homepage/defaults/main.yml):

   ```yaml
   homepage_image: ghcr.io/gethomepage/homepage:v2.9.1@sha256:62d91aa40aaa6ce04facb0d378d683f0b1e1b55c5d529153ecf589d87e5fd35e
   homepage_port: 8083 # on the VM's LAN IP; Caddy proxies to it
   ```

2. Add the role name to `docker_apps` in the inventory; `services.yml` includes each listed role.
3. Publish the port on the VM's address; the `DOCKER-USER` chain admits only Caddy.
4. Steps 5–7 as above; the runs use the `--limit` list of Order step 4, which includes `docker`.
