# Web terminal with Claude Code (ADR-026; config from Ansible roles/terminal). VMID = 100 + last IP octet
resource "proxmox_virtual_environment_container" "terminal" {
  node_name    = "pve"
  vm_id        = 121
  unprivileged = true # HL-04
  protection   = true # ADR-026 rollback: unset before destroy

  # ADR-026: for ttyd.service's systemd sandbox (mount namespaces), not for Claude Code; no mount points (HL-06)
  features {
    nesting = true
  }

  cpu {
    cores = 2
  }

  memory {
    dedicated = 4096 # ADR-027 #16
  }

  operating_system {
    template_file_id = proxmox_download_file.debian13.id
    type             = "debian"
  }

  disk {
    datastore_id = "local-lvm"
    size         = 20 # ADR-027 #16
  }

  network_interface {
    name = "eth0"
  }

  initialization {
    hostname = "terminal"
    dns {
      domain  = "lan"
      servers = ["192.168.1.19"] # ADR-026: egress allows DNS only to AdGuard
    }
    ip_config {
      ipv4 {
        address = "192.168.1.21/24"
        gateway = "192.168.1.1"
      }
    }
    user_account {
      keys = local.phat_ssh_keys
    }
  }

  # Create-only, SSH keys via roles/base (HL-04); /dev/net/tun via host.yml (ADR-027 #9: devN is root@pam only)
  lifecycle {
    ignore_changes = [operating_system[0].template_file_id, initialization[0].user_account, device_passthrough]
  }
}
