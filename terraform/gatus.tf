# Status page: Gatus (config from Ansible, binary built from source on the controller). VMID = 100 + last IP octet
resource "proxmox_virtual_environment_container" "gatus" {
  node_name    = "pve"
  vm_id        = 117
  unprivileged = true # HL-04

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
    hostname = "gatus"
    dns {
      domain  = "lan"
      servers = ["1.1.1.1"]
    }
    ip_config {
      ipv4 {
        address = "192.168.1.17/24"
        gateway = "192.168.1.1"
      }
    }
    user_account {
      keys = local.phat_ssh_keys
    }
  }

  # Create-only, SSH keys via roles/base (HL-04)
  lifecycle {
    ignore_changes = [operating_system[0].template_file_id, initialization[0].user_account]
  }
}
