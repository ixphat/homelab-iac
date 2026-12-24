package guests_test

import data.guests
import rego.v1

inv := {"path": "ansible/inventory.yml", "contents": {"all": {"children": {
	"containers": {"hosts": {"web": {"ansible_host": "192.168.1.15"}}},
	"vms": {"hosts": {"app": {"ansible_host": "192.168.1.20"}}},
	"alloy": {"hosts": {"web": null}},
}}}}

play(hosts, roles) := {"path": "ansible/services.yml", "contents": {"hosts": hosts, "roles": roles}}

ct(vm_id, ip, unpriv) := {"path": "terraform/web.tf", "contents": {"resource": {"proxmox_virtual_environment_container": {"web": [{
	"vm_id": vm_id, "unprivileged": unpriv,
	"initialization": [{"hostname": "web", "ip_config": [{"ipv4": [{"address": sprintf("%s/24", [ip])}]}]}],
	"lifecycle": [{"ignore_changes": ["${operating_system[0].template_file_id}", "${initialization[0].user_account}"]}],
}]}}}}

vm := {"path": "terraform/app.tf", "contents": {"resource": {"proxmox_virtual_environment_vm": {"app": [{
	"name": "app", "vm_id": 120,
	"initialization": [{"ip_config": [{"ipv4": [{"address": "192.168.1.20/24"}]}]}],
}]}}}}

good := [inv, play("web", ["web", "firewall"]), play("app", ["docker", {"role": "firewall"}]), ct(115, "192.168.1.15", true), vm]

denials(docs) := d if {
	d := guests.deny with input as docs with data.exceptions as []
}

test_good_passes if count(denials(good)) == 0

test_group_pattern_passes if {
	docs := [inv, play("containers:vms:!pve", ["firewall"]), ct(115, "192.168.1.15", true), vm]
	count(denials(docs)) == 0
}

test_hl03_missing_firewall_fails if {
	docs := [inv, play("web", ["web"]), play("app", ["firewall"]), ct(115, "192.168.1.15", true), vm]
	denials(docs) == {"HL-03 (CIS 4.4): guest web has no play in services.yml that applies roles/firewall"}
}

test_hl03_uncovered_pattern_fails if {
	every pat in ["containers:!web", "containers:!alloy", "containers:&web"] {
		docs := [inv, play(pat, ["firewall"]), play("app", ["firewall"]), ct(115, "192.168.1.15", true), vm]
		denials(docs) == {"HL-03 (CIS 4.4): guest web has no play in services.yml that applies roles/firewall"}
	}
}

test_hl04_wrong_vmid_fails if {
	docs := [inv, play("containers:vms", ["firewall"]), ct(116, "192.168.1.15", true), vm]
	count(denials(docs)) == 1
}

test_hl04_ip_mismatch_fails if {
	docs := [inv, play("containers:vms", ["firewall"]), ct(116, "192.168.1.16", true), vm]
	count(denials(docs)) == 1
}

test_hl04_privileged_ct_fails if {
	docs := [inv, play("containers:vms", ["firewall"]), ct(115, "192.168.1.15", false), vm]
	count(denials(docs)) == 1
}

test_hl04_create_only_ct_passes if {
	docs := [inv, play("containers:vms", ["firewall"]), ct(115, "192.168.1.15", true), vm]
	count(denials(docs)) == 0
}

test_hl04_ct_without_create_only_fails if {
	c := ct(115, "192.168.1.15", true)
	r := object.union(c.contents.resource.proxmox_virtual_environment_container.web[0], {"lifecycle": [{"ignore_changes": ["${initialization[0].user_account}"]}]})
	bad := {"path": c.path, "contents": {"resource": {"proxmox_virtual_environment_container": {"web": [r]}}}}
	denials([inv, play("containers:vms", ["firewall"]), bad, vm]) == {`HL-04 (CIS 4.1): container web lacks ["${operating_system[0].template_file_id}"] in lifecycle.ignore_changes`}
}

test_hl04_privileged_ct_excepted_passes if {
	docs := [inv, play("containers:vms", ["firewall"]), ct(115, "192.168.1.15", false), vm]
	exc := [{"rule": "HL-04", "target": "web", "basis": "R-001", "expires": "2999-12-31"}]
	count(guests.deny) == 0 with input as docs with data.exceptions as exc
}

test_hl04_guest_missing_in_tofu_fails if {
	docs := [inv, play("containers:vms", ["firewall"]), vm]
	denials(docs) == {"HL-04 (CIS 1.1): inventory guest web has no OpenTofu resource"}
}

test_empty_input_fails if count(denials([])) == 1
