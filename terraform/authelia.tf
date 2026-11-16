# SSO portal: Authelia (apt package, config from Ansible roles/authelia). VMID = 100 + last IP octet
resource "proxmox_virtual_environment_container" "authelia" {
  node_name    = "pve"
  vm_id        = 118
  unprivileged = true

  features {
    nesting = true
  }

  cpu {
    cores = 1
  }

  memory {
    dedicated = 512
  }

  operating_system {
    template_file_id = proxmox_download_file.debian13.id
    type             = "debian"
  }

  disk {
    datastore_id = "local-lvm"
    size         = 4
  }

  network_interface {
    name = "eth0"
  }

  initialization {
    hostname = "authelia"
    dns {
      domain  = "lan"
      servers = ["1.1.1.1"]
    }
    ip_config {
      ipv4 {
        address = "192.168.1.18/24"
        gateway = "192.168.1.1"
      }
    }
    user_account {
      keys = yamldecode(file("${path.module}/../ansible/group_vars/all/main.yml")).phat_ssh_keys
    }
  }

  # Both are create-only: a newer template or new SSH key must never replace the CT
  # (keys are kept up to date by Ansible roles/base)
  lifecycle {
    ignore_changes = [operating_system[0].template_file_id, initialization[0].user_account]
  }
}
