# Monitoring: Prometheus, Grafana, exporters, Alertmanager. VMID = 100 + last IP octet
resource "proxmox_virtual_environment_container" "monitoring" {
  node_name    = "pve"
  vm_id        = 116
  unprivileged = true

  features {
    nesting = true
  }

  cpu {
    cores = 2
  }

  memory {
    dedicated = 3072 # 3 GB since Loki (ADR-004)
  }

  operating_system {
    template_file_id = proxmox_download_file.debian13.id
    type             = "debian"
  }

  disk {
    datastore_id = "local-lvm"
    size         = 24 # grow only; Loki data (ADR-004)
  }

  network_interface {
    name = "eth0"
  }

  initialization {
    hostname = "monitoring"
    dns {
      domain  = "lan"
      servers = ["1.1.1.1"]
    }
    ip_config {
      ipv4 {
        address = "192.168.1.16/24"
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
