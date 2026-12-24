# Hermes Agent, the owner's personal assistant (ADR-028; config from Ansible roles/hermes). VMID = 100 + last IP octet
resource "proxmox_virtual_environment_vm" "hermes" {
  node_name  = "pve"
  vm_id      = 122
  name       = "hermes"
  protection = true # ADR-028 rollback: unset before destroy

  # ADR-028 #1: agent is installed by the Ansible docker role; static IP, so don't wait for it
  agent {
    enabled = true
    wait_for_ip {
      disabled = true
    }
  }

  cpu {
    cores = 2
    type  = "host" # ADR-028 #1: single node, no migration
  }

  # ADR-028 #2, A26: balloon between floating (minimum) and dedicated (maximum)
  memory {
    dedicated = 4096
    floating  = 2048
  }

  # B-132: the token may not ping the guest agent, so tofu's own reboot would fail halfway; the owner runs qm reboot
  reboot_after_update = false

  disk {
    datastore_id = "local-lvm"
    import_from  = proxmox_download_file.debian13_cloud.id
    interface    = "scsi0"
    size         = 32
    discard      = "on" # ADR-028 #1: thin LVM, give freed space back
  }

  network_device {
    bridge = "vmbr0"
  }

  operating_system {
    type = "l26"
  }

  initialization {
    dns {
      domain  = "lan"
      servers = ["192.168.1.19"] # ADR-028 #9: egress allows DNS only to AdGuard
    }
    ip_config {
      ipv4 {
        address = "192.168.1.22/24"
        gateway = "192.168.1.1"
      }
    }
    user_account {
      username = "phat"
      keys     = local.phat_ssh_keys
    }
  }

  # ADR-028 #1: image and cloud-init user only seed the first boot (keys: Ansible roles/base)
  lifecycle {
    ignore_changes  = [disk[0].import_from, initialization[0].user_account]
    prevent_destroy = true # `protection` alone can be cleared by the token (A-24); ADR-028 rollback removes it
  }
}
