# HL-05. Input: one Ansible vars file (inventory, group_vars/all/main.yml, role defaults); never vault.yml.
# gitleaks finds high-entropy or known-format secrets; this also catches a weak plaintext value.
package secrets

import data.lib
import rego.v1

secret_key(k) if regex.match(`(?i)(^|_)(password|passphrase|secret|token|key)$`, k)

safe_value(v) if regex.match(`^\{\{\s*vault_\w+(\.\w+|\[[^\]]+\])*\s*\}\}$`, v)

# The name of an env var that holds the secret (homepage_cards immich_key: IMMICH_FAMILY_KEY)
safe_value(v) if regex.match(`^[A-Z][A-Z0-9_]*_(KEY|TOKEN|SECRET|PASSWORD)$`, v)

# shortcut: only string values directly under a secret-named key; a nested {value: ...} is not checked
deny contains msg if {
	walk(input, [path, value])
	is_string(value)
	count(path) > 0
	k := path[count(path) - 1]
	is_string(k)
	secret_key(k)
	not safe_value(value)
	not lib.excepted("HL-05", k)
	msg := sprintf("HL-05 (CIS 5.2): %s is not a {{ vault_* }} reference or an env var name", [concat(".", [sprintf("%v", [p]) | some p in path])])
}
