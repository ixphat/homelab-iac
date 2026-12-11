---
paths:
  - "terraform/**"
---

# OpenTofu (bpg/proxmox)

Human doc: [inventory](../../docs/inventories/asset-inventory.md), [ADR-011](../../docs/decisions/ADR-011-no-cd-by-design.md), [risk-register R-022](../../docs/risk-register.md#r-022)

- The agent runs only `plan` (skill `tofu-plan`); the owner applies from a clean, up-to-date main and commits + pushes terraform.tfstate at once. `tofu init` also needs TF_VAR_state_passphrase (encryption block): `scripts/rbw-tofu init`.
- Token tofu@pve: role TofuLXC on /, role TofuVM (Cloudinit, HWType; CDROM and GuestAgent.Audit tested unneeded) only on /vms/<id> from `tofu_vm_ids`, role TofuNode (`Sys.AccessNetwork`, template download; no `Sys.Modify`, A-11) on /nodes/pve. A deeper ACL replaces /, so TofuLXC is repeated there. New VM = add its ID to `tofu_vm_ids` and run host.yml first.
- LXC features: only nesting via OpenTofu (the token cannot set others); Docker goes in a VM; root-only features (keyctl, fuse…) only via Ansible `pct set` + `ignore_changes`, last resort.
- Guests ignore_changes their template and user_account (create-only, would force replacement).
- B-54: possible merge of the near-identical LXC files into one for_each resource (plan only, needs `tofu state mv` per CT).
- No IaC scanner has bpg/proxmox rules (R-022): a clean checkov run is no proof; the owner's plan review is the control.
