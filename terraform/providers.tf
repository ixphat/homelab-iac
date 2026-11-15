# Token comes from env PROXMOX_VE_API_TOKEN
# Tailnet only (B-10): tailscale serve on pve, valid cert, so TLS is verified
provider "proxmox" {
  endpoint = "https://pve.tail35e118.ts.net/"
}
