# Pi-hole: DNS only (DHCP stays on the router). VMID = 100 + last IP octet
resource "proxmox_virtual_environment_container" "pihole" {
  node_name    = "pve"
  vm_id        = 114
  unprivileged = true
  protection   = true # blocks delete until unset

  # DNS first, others after
  startup {
    order = 1
  }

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
    hostname = "pihole"
    dns {
      # Not ixphat.xyz: PVE puts hostname.domain in /etc/hosts, which Pi-hole serves
      domain  = "lan"
      servers = ["1.1.1.1"]
    }
    ip_config {
      ipv4 {
        address = "192.168.1.14/24"
        gateway = "192.168.1.1"
      }
    }
    user_account {
      # Same keys as Ansible, single source of truth
      keys = yamldecode(file("${path.module}/../ansible/group_vars/all/main.yml")).phat_ssh_keys
    }
  }

  # Both are create-only: a newer template or new SSH key must never replace the CT
  # (keys are kept up to date by Ansible roles/base)
  lifecycle {
    ignore_changes = [operating_system[0].template_file_id, initialization[0].user_account]
  }
}
