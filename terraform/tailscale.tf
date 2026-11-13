# Tailscale subnet router (userspace mode, no tun needed). VMID = 100 + last IP octet
resource "proxmox_virtual_environment_container" "tailscale" {
  node_name    = "pve"
  vm_id        = 113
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
    hostname = "tailscale"
    dns {
      domain  = "lan"
      servers = ["1.1.1.1"]
    }
    ip_config {
      ipv4 {
        address = "192.168.1.13/24"
        gateway = "192.168.1.1"
      }
    }
    user_account {
      keys = yamldecode(file("${path.module}/../ansible/group_vars/all/main.yml")).phat_ssh_keys
    }
  }
}
