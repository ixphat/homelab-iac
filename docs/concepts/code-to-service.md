# From code to running service

Every service follows the same path from code to a monitored, backed-up host. This page traces the Gatus status page (CT 117) through it; other services differ only in their role and their entry in the lists below.

| Step | File | Result |
|---|---|---|
| 1. Guest | [terraform/gatus.tf](../../terraform/gatus.tf) | CT 117 exists on pve |
| 2. Inventory | [ansible/inventory.yml](../../ansible/inventory.yml) | Ansible knows the host and its firewall rules |
| 3. Playbook | [ansible/services.yml](../../ansible/services.yml) | Roles applied in order |
| 4. Role | [ansible/roles/gatus/](../../ansible/roles/gatus/tasks/main.yml) | Pinned binary, config, systemd unit |
| 5. Route | `caddy_proxies` in [group_vars/all/main.yml](../../ansible/group_vars/all/main.yml) | `status.ixphat.xyz` via Caddy, DNS record, probes |
| 6. Monitoring | [roles/monitoring/files/rules.yml](../../ansible/roles/monitoring/files/rules.yml) | Probe, alert, logs |
| 7. Backup | [backup policy](../policies/backup-policy.md) | Nightly vzdump of the guest |
| 8. Evidence | [evidence log](../evidence-log.md) | Dated record of the change |

## 1. Guest: OpenTofu

The container is a `proxmox_virtual_environment_container` resource (bpg/proxmox provider). VMID and IP follow the 100 + last octet rule.

```hcl
resource "proxmox_virtual_environment_container" "gatus" {
  node_name    = "pve"
  vm_id        = 117
  unprivileged = true # HL-04
  memory {
    dedicated = 512
  }
  initialization {
    hostname = "gatus"
    ip_config {
      ipv4 {
        address = "192.168.1.17/24"
        gateway = "192.168.1.1"
      }
    }
  }
}
```

The owner runs `tofu plan`, reviews it and applies; the encrypted state file is committed right after ([terraform rules](../../.claude/rules/terraform.md)). OpenTofu only creates the guest; everything inside it is Ansible's job.

## 2. Inventory

The host joins the `containers` group (and `alloy` for log shipping). Host variables carry its address and the extra firewall rules that `roles/firewall` renders into nftables.

```yaml
gatus:
  ansible_host: 192.168.1.17
  base_sudo_user: true # B-28 phase 1 (ADR-007)
  firewall_rules:
    - tcp dport 8080 ip saddr {{ hostvars['caddy']['ansible_host'] }} accept # only via Caddy
```

## 3. Playbook

`services.yml` runs these plays for CT 117, in order:

1. **CM-01 guard**: stops the run unless the tree is clean, HEAD equals `origin/main` locally and on GitHub, and the clock is outside the no-touch windows.
2. **Guest baseline** (`roles/base`): security updates, time zone, log retention, sudo user, SSH keys and hardening.
3. **Status page** (`roles/gatus`, then `roles/firewall`).
4. **Log shipping** (`roles/alloy`): logs to Loki.

## 4. Role

[roles/gatus](../../ansible/roles/gatus/tasks/main.yml):

- Builds nothing on the host. The binary is built from pinned source on the admin PC (`scripts/build-gatus.sh`) and the role refuses it unless its SHA-256 equals `gatus_sha256` ([R-031](../risk-register.md#r-031)).
- Creates a system user, installs the binary, renders `config.yaml` and a systemd unit, enables the service.

The config is generated, not hand-written: one endpoint per site in `caddy_proxies`, plus DNS checks and host pings from the inventory.

```yaml
endpoints:
{% for p in caddy_proxies %}
  - name: {{ p.name }}
    group: Sites
    url: https://{{ p.name }}.{{ proxy_domain }}{{ p.probe | default('/') }}
    interval: 60s
    conditions:
      - "[STATUS] == 200"
      - "[CERTIFICATE_EXPIRATION] > 336h"
{% endfor %}
```

## 5. Route: Caddy, DNS, Authelia

One list drives the routing. Adding an entry to `caddy_sites`, the source of `caddy_proxies`, gives the site a Caddy route, a DNS record on AdGuard, a Prometheus probe and a Gatus endpoint.

```yaml
- name: status # Gatus status page (CT 117), LAN/tailnet only
  backend: 192.168.1.17:8080
  probe: /health
```

With `auth: true`, Caddy asks Authelia before proxying (forward auth); `status` has no such flag, so the status page has no login.

## 6. Monitoring

- Prometheus's blackbox exporter probes every `caddy_proxies` site through Caddy. `SiteDown` fires after 5 minutes of failed probes and Alertmanager posts it to Discord.
- Alloy ships the guest's journal to Loki; Prometheus reads the guest's CPU, memory and disk from the Proxmox API (pve-exporter).
- Gatus itself sends no alerts: alerting stays in Alertmanager.

## 7. Backup

CT 117's only state is its status history (SQLite in `/var/lib/gatus`), kept by the nightly vzdump of every guest; the [backup policy](../policies/backup-policy.md) lists what each guest needs.

## 8. Change control and evidence

1. Commit to `main`. CI ([security.yml](../../.github/workflows/security.yml)) and the local pre-push gate run linters, policy checks, secret scans and render tests.
2. Push; wait for CI to pass.
3. Dry run, then the real run, by the owner (full command with the vault password and SSH key: [CLAUDE.md](../../CLAUDE.md#key-commands-repo-root-unless-noted-work-in-fish-and-bash)):

```bash
cd ansible && ansible-playbook services.yml --limit gatus --check --diff
```

4. Record the result as a dated entry in the [evidence log](../evidence-log.md) (append-only).

Why there is no automatic deployment: [ADR-011](../decisions/ADR-011-no-cd-by-design.md).
