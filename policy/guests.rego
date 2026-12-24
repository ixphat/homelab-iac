# HL-03, HL-04. Input (combined run): ansible/inventory.yml, ansible/services.yml
# and terraform/*.tf (YAML and HCL2 parsed natively; Jinja appears only inside string values).
package guests

import data.lib
import rego.v1

inventory := lib.docs("inventory.yml")[0]

plays := lib.docs("services.yml")

groups := {g: object.keys(inventory.all.children[g].hosts) | some g in ["containers", "vms"]}

# Inventory guests (CTs and VMs), name -> host vars
guests := {name: vars | some g, _ in groups; some name, vars in inventory.all.children[g].hosts}

# Tofu guests: name -> {kind, vm_id, ip, unprivileged}
tf := {name: g |
	some d in input
	endswith(d.path, ".tf")
	some kind in ["proxmox_virtual_environment_container", "proxmox_virtual_environment_vm"]
	some _, blocks in d.contents.resource[kind]
	r := blocks[0]
	name := guest_name(r)
	g := {
		"kind": kind,
		"vm_id": r.vm_id,
		"ip": split(r.initialization[0].ip_config[0].ipv4[0].address, "/")[0],
		"unprivileged": object.get(r, "unprivileged", false),
		"ignore": object.get(r, ["lifecycle", 0, "ignore_changes"], []),
	}
}

guest_name(r) := r.name if r.name # VM

else := r.initialization[0].hostname # CT

# Hosts a play's `hosts:` pattern reaches: names and inventory groups, minus `!x`; a pattern with `&` reaches none
play_hosts(p) := reached - excluded if {
	not contains(p.hosts, "&")
	pats := split(p.hosts, ":")
	reached := {h | some pat in pats; not startswith(pat, "!"); some h in expand(pat)}
	excluded := {h | some pat in pats; startswith(pat, "!"); some h in expand(trim_prefix(pat, "!"))}
}

expand(pat) := object.keys(hosts) if hosts := inventory.all.children[pat].hosts

else := {pat}

role_name(r) := r.role if is_object(r)

else := r

has_firewall(h) if {
	some p in plays
	h in play_hosts(p)
	some r in object.get(p, "roles", [])
	role_name(r) == "firewall"
}

deny contains "HL-03/HL-04: no inventory guests or no tofu guests in the input" if {
	count(guests) * count(tf) == 0
}

# HL-03: every guest applies roles/firewall
findings contains {"rule": "HL-03", "target": h, "msg": msg} if {
	some h, _ in guests
	not has_firewall(h)
	msg := sprintf("HL-03 (CIS 4.4): guest %s has no play in services.yml that applies roles/firewall", [h])
}

# HL-04: tofu and the inventory describe the same guests (VMID = 100 + last octet), every CT unprivileged
deny contains msg if {
	some h, _ in guests
	not tf[h]
	msg := sprintf("HL-04 (CIS 1.1): inventory guest %s has no OpenTofu resource", [h])
}

deny contains msg if {
	some h, _ in tf
	not guests[h]
	msg := sprintf("HL-04 (CIS 1.1): OpenTofu guest %s is not in ansible/inventory.yml", [h])
}

deny contains msg if {
	some h, g in tf
	guests[h].ansible_host != g.ip
	msg := sprintf("HL-04 (CIS 1.1): %s has IP %s in OpenTofu but %s in the inventory", [h, g.ip, guests[h].ansible_host])
}

deny contains msg if {
	some h, g in tf
	g.vm_id != 100 + to_number(split(g.ip, ".")[3])
	msg := sprintf("HL-04 (CIS 1.1): %s has VMID %d, expected 100 + last octet of %s", [h, g.vm_id, g.ip])
}

findings contains {"rule": "HL-04", "target": h, "msg": msg} if {
	some h, g in tf
	g.kind == "proxmox_virtual_environment_container"
	g.unprivileged != true
	msg := sprintf("HL-04 (CIS 4.1): container %s is not unprivileged", [h])
}

# HL-04: template and SSH user are create-only, a change must never replace a CT
create_only := {"${operating_system[0].template_file_id}", "${initialization[0].user_account}"}

deny contains msg if {
	some h, g in tf
	g.kind == "proxmox_virtual_environment_container"
	missing := create_only - {x | some x in g.ignore}
	count(missing) > 0
	msg := sprintf("HL-04 (CIS 4.1): container %s lacks %v in lifecycle.ignore_changes", [h, sort(missing)])
}

# Only HL-03 and the unprivileged check can take an exception; the tofu/inventory mismatches cannot
deny contains f.msg if {
	some f in findings
	not lib.excepted(f.rule, f.target)
}
