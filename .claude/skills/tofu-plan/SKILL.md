---
name: tofu-plan
description: Plan an OpenTofu change in terraform/ and hand the apply to the owner. Use for any change to terraform/*.tf.
---

# OpenTofu: agent plans, owner applies

1. Edit, then `tofu -chdir=terraform fmt -check -recursive` and `tofu -chdir=terraform validate`.
2. The owner runs the plan (the token and passphrase come from rbw, which the agent may not use):
   `cd ~/homelab-iac && git pull --ff-only && rbw unlock && scripts/rbw-tofu -chdir=terraform plan; rbw lock`
   (first time on a clone: `scripts/rbw-tofu -chdir=terraform init`).
3. Summarize the plan for review: every add/change/destroy, and flag any replacement (template and user_account are ignore_changes; a replacement there is a bug).
4. Apply is the owner's: from a clean, up-to-date main only, then commit + push `terraform/terraform.tfstate` at once (two PCs, no locking; never merge state by hand).
5. Evidence entry (skill `evidence-entry`).
