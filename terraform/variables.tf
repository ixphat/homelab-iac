# Set via env TF_VAR_state_passphrase (16+ chars)
variable "state_passphrase" {
  type      = string
  sensitive = true
}

# SSH keys shared with Ansible (group_vars is the single source)
locals {
  phat_ssh_keys = yamldecode(file("${path.module}/../ansible/group_vars/all/main.yml")).phat_ssh_keys
}
