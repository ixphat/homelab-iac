# HL-05. Input (combined run): Ansible vars files (inventory, group_vars/all/main.yml, role defaults) and the
# vars: blocks of the playbooks ansible/*.yml (F-07); never vault.yml.
# gitleaks finds high-entropy or known-format secrets; this also catches a weak plaintext value.
package secrets

import data.lib
import rego.v1

vars_file(path) if endswith(path, "inventory.yml")

vars_file(path) if contains(path, "group_vars/")

vars_file(path) if endswith(path, "/defaults/main.yml")

secret_key(k) if regex.match(`(?i)(password|passphrase|secret|token|key)$`, k)

vault_ref(v) if regex.match(`^\{\{\s*vault_\w+(\.\w+|\[[^\]]+\])*\s*\}\}$`, v)

safe_value(v) if vault_ref(v)

# The name of an env var that holds the secret (homepage_cards immich_key: IMMICH_FAMILY_KEY)
safe_value(v) if regex.match(`^[A-Z][A-Z0-9_]*_(KEY|TOKEN|SECRET|PASSWORD)$`, v)

# [file, path prefix, vars tree]: a whole vars file, or one vars: block of a playbook
scopes contains [d.path, [], d.contents] if {
	some d in input
	vars_file(d.path)
	not endswith(d.path, "vault.yml")
}

scopes contains [d.path, p, v] if {
	some d in input
	regex.match(`(^|/)ansible/[^/]+\.yml$`, d.path)
	not vars_file(d.path)
	walk(d.contents, [p, v])
	count(p) > 0
	p[count(p) - 1] == "vars"
}

name(prefix, path) := concat(".", [sprintf("%v", [p]) | some p in array.concat(prefix, path)])

# A string directly under a secret-named key
findings contains {"rule": "HL-05", "target": k, "msg": msg} if {
	some [file, prefix, tree] in scopes
	walk(tree, [path, value])
	is_string(value)
	count(path) > 0
	k := path[count(path) - 1]
	is_string(k)
	secret_key(k)
	not safe_value(value)
	msg := sprintf("HL-05 (CIS 5.2): %s in %s is not a {{ vault_* }} reference or an env var name", [name(prefix, path), file])
}

# {value: ...} under a secret-named key (authelia_secrets.<name>.value): a vault reference only
findings contains {"rule": "HL-05", "target": k, "msg": msg} if {
	some [file, prefix, tree] in scopes
	walk(tree, [path, value])
	is_string(value)
	count(path) > 1
	path[count(path) - 1] == "value"
	k := path[count(path) - 2]
	is_string(k)
	secret_key(k)
	not vault_ref(value)
	msg := sprintf("HL-05 (CIS 5.2): %s in %s is not a {{ vault_* }} reference", [name(prefix, path), file])
}

deny contains f.msg if {
	some f in findings
	not lib.excepted(f.rule, f.target)
}
