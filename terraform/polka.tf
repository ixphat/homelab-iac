# Polka, the owner's Discord bot (ADR-034; config from Ansible). VMID = 100 + last IP octet
resource "proxmox_virtual_environment_vm" "polka" {
  node_name = "pve"
  vm_id     = 124
  name      = "polka"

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

  memory {
    dedicated = 2048
  }

  # B-132: the token may not ping the guest agent, so tofu's own reboot would fail halfway; the owner runs qm reboot
  reboot_after_update = false

  disk {
    datastore_id = "local-lvm"
    import_from  = proxmox_download_file.debian13_cloud.id
    interface    = "scsi0"
    size         = 16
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
      servers = ["1.1.1.1", "1.0.0.1"] # ADR-034 #2: not AdGuard, so the LAN block needs no exception
    }
    ip_config {
      ipv4 {
        address = "192.168.1.24/24"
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
    prevent_destroy = true # ADR-034 #6: no image of this VM exists
  }
}
