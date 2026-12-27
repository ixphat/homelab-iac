# Compliance policy as code (B-62)

Seven rules that used to be reviewer memory now fail CI (`policy` job in `.github/workflows/security.yml`) and the pre-push gate. Rego in [`policy/`](../../policy/), run by Conftest 0.71.1 (release binary, SHA-256 from the release's `checksums.txt`) through `scripts/policy-check.sh`: `conftest fmt --check`, `conftest verify` (unit tests, a pass and a fail case per rule), then `conftest test` on the repo. Conftest was picked over checkov custom policies and Kyverno (Kubernetes-only) in the B-62 row of the [CIS IG1 assessment](../cis-ig1-assessment.md).

Mappings are the ones this repo already uses: CIS → CSF from the [NIST CSF 2.0 profile](nist-csf-2.0-profile.md), CIS → ISO from the [SoA](iso27001-soa.md); "—" where CIS gives no mapping. Every rule also runs in CI under CIS 4.1 (CSF PR.PS-01, ISO 8.9).

| Rule | Fails when | Input | CIS v8 | CSF 2.0 | ISO 27001 | Overlap with existing checks |
|---|---|---|---|---|---|---|
| HL-01 | a container image is not pinned by digest (tag only or `latest`) | `scripts/software-inventory.py --json` (image rows) | 2.2, 7.4 | PR.PS-02 | 8.8 | The inventory reported "tag only" but never failed; checkov and Grype do not check pins |
| HL-02 | any other component (download, apt repo, CI tool, action, built binary) is unpinned | same, other rows | 2.2 | PR.PS-02 | — | Same: the inventory listed findings only; checkov 3.4.5 has no checksum check for `get_url` |
| HL-03 | an inventory guest (CT or VM) has no play in `services.yml` that applies `roles/firewall` | `inventory.yml` + `services.yml` | 4.4 | — | — | None (ansible-lint checks syntax and style, not play coverage) |
| HL-04 | tofu and the inventory disagree on guests, IP or VMID (100 + last octet), or a CT is not unprivileged or lacks the create-only `lifecycle.ignore_changes` (template, SSH user) | `inventory.yml` + `terraform/*.tf` (HCL2) | 1.1, 4.1 | ID.AM-01, PR.PS-01 | 5.9, 8.9 | None: checkov has no bpg/proxmox rules (R-022), tflint checks HCL only |
| HL-05 | a var whose name ends in `password`, `passphrase`, `secret`, `token` or `key` (e.g. `tailscale_authkey`) holds a string that is not `{{ vault_* }}` or an env var name; a `value:` under such a key (`authelia_secrets.<name>.value`) must be `{{ vault_* }}` (F-07) | inventory, `group_vars/all/main.yml`, role defaults, `vars:` blocks of `ansible/*.yml` (play and task level; module arguments are not checked) | 5.2 | — | 5.17 | gitleaks finds high-entropy and known-format secrets only: a planted `password: hunter2` passed it (E-152); the pre-push gate checks vault.yml is encrypted |
| HL-06 | a `pve_dir_mappings` path is not a subfolder of `/mnt/data1tb` (the whole disk, `..`, any other path) or is under `pve-backup*`, or a CT in tofu has a `mount_point` (R-008, audit part 28 A-21). No exception row: a hard rule | `group_vars/all/main.yml` + `terraform/*.tf` | 3.3 | — | 8.3 | `host.yml` asserts that live mappings match `pve_dir_mappings`, not what the var holds |
| HL-07 | a module task in a role writes below a folder on the list in `policy/owners.rego` (folders an app owns) without the owner as `become_user`. No exception row: a hard rule | `ansible/roles/*/{tasks,handlers}/*.yml` | 4.1 | PR.PS-01 | 8.9 | None: ansible-lint and checkov do not know who owns a folder |

Not made a rule: published container ports. DOCKER-USER already drops every published port except from Caddy and `docker_lan_ports` (B-58), so a "matching allow rule" holds by design, and the compose templates are Jinja, not YAML.

## Inputs and Jinja

Conftest parses the inventory, `services.yml`, role defaults, tasks and handlers, and `terraform/*.tf` natively; Jinja there sits only inside string values, which the rules treat as data. The compose templates (`image: {{ var }}`) are not valid YAML, so HL-01/HL-02 read the rows of the software inventory script, which already resolves them against role defaults; Rego only decides.

## Exceptions

[`policy/exceptions.yaml`](../../policy/exceptions.yaml), same model as the image gate ([vuln-triage/ignore.md](../vuln-triage/ignore.md)): one row per rule and target (the name the rule prints), basis R-nnn or ADR-nnn, expiry date. An expired or malformed row fails every run (push too, owner decision 2026-11-28), and the finding it covered fails again. Warnings, never failures: a row expiring within 14 days (like ADR-014 C4) and an unused row that matches no finding (remove it). All rules run in one combined Conftest run so the exception check sees every rule's findings; `EXCEPTIONS=<file> scripts/policy-check.sh` runs against a fixture list. Current rows: the 3 unpinned components already accepted (R-053 Tailscale apt, ADR-008 Caddy fallback builds; the 2 R-005 Pi-hole rows left with Pi-hole, B-85, E-196), all expiring at the next quarterly review, 2027-02-15.
