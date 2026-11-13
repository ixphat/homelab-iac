# Token comes from env PROXMOX_VE_API_TOKEN
provider "proxmox" {
  endpoint = "https://192.168.1.42:8006/"
  insecure = true # self-signed cert for now
}
