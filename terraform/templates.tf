# Debian 13 LXC template; checksum from Proxmox aplinfo
resource "proxmox_download_file" "debian13" {
  content_type       = "vztmpl"
  datastore_id       = "local"
  node_name          = "pve"
  url                = "http://download.proxmox.com/images/system/debian-13-standard_13.6-1_amd64.tar.zst"
  checksum           = "4c0c27ca6ceab5ef0b84db57825a00f26157ef1854bafe97297813e1cbe8ecb8cc9c453cab6b3b0efe1ba193a50c47ece1e41d950e411b8730b835b71e9e754b"
  checksum_algorithm = "sha512"
}

# Debian 13 cloud image for VMs; checksum from Debian's SHA512SUMS
resource "proxmox_download_file" "debian13_cloud" {
  content_type       = "import"
  datastore_id       = "local"
  node_name          = "pve"
  url                = "https://cloud.debian.org/images/cloud/trixie/20261111-2659/debian-13-generic-amd64-20261111-2659.qcow2"
  checksum           = "ec8c175e39d59e711798c3a2f22ba11b9aee9bca1887c7e505a800aeffd5d7616099bd0e9fad869efba96100fe09d2c8b49d6d7001d501f0056c556bdc25b605"
  checksum_algorithm = "sha512"
  overwrite          = false # pinned URL; skip the upstream size check on every plan
}
