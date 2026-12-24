# Docker VM: Vaultwarden, Immich (family + camellia), Syncthing, ezBookkeeping, Homepage (source: docker_apps in ansible/inventory.yml), off-site backup. VMID = 100 + last IP octet
resource "proxmox_virtual_environment_vm" "docker" {
  node_name = "pve"
  vm_id     = 120
  name      = "docker"
  # holds the Vaultwarden vault
  protection = true # blocks delete until unset

  # Agent is installed by the Ansible docker role; static IP, so don't wait for it
  agent {
    enabled = true
    wait_for_ip {
      disabled = true
    }
  }

  cpu {
    cores = 6
    type  = "host" # Immich ML needs x86-64-v2; single node, no migration
  }

  # B-132: 5.15 GB peak with both Immich instances on (2026-12-24); no swap, no balloon
  memory {
    dedicated = 8192
  }

  # B-132: the token may not ping the guest agent, so tofu's own reboot would fail halfway; the owner runs qm reboot
  reboot_after_update = false

  disk {
    datastore_id = "local-lvm"
    import_from  = proxmox_download_file.debian13_cloud.id
    interface    = "scsi0"
    size         = 64
    discard      = "on" # thin LVM: give freed space back
  }

  # Folders on /mnt/data1tb; mappings are created by Ansible host.yml (pve_dir_mappings)
  dynamic "virtiofs" {
    for_each = keys(yamldecode(file("${path.module}/../ansible/group_vars/all/main.yml")).pve_dir_mappings)
    content {
      mapping = virtiofs.value
    }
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
      servers = ["1.1.1.1"]
    }
    ip_config {
      ipv4 {
        address = "192.168.1.20/24"
        gateway = "192.168.1.1"
      }
    }
    user_account {
      username = "phat"
      keys     = local.phat_ssh_keys
    }
  }

  # Image and cloud-init user only seed the first boot (keys: Ansible roles/base)
  lifecycle {
    ignore_changes  = [disk[0].import_from, initialization[0].user_account]
    prevent_destroy = true # `protection` alone can be cleared by the token (A-24)
  }
}
