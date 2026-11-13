# Set via env TF_VAR_state_passphrase (16+ chars)
variable "state_passphrase" {
  type      = string
  sensitive = true
}
