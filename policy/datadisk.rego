# HL-06 (R-008). Input (combined run): ansible/group_vars/all/main.yml and terraform/*.tf.
package datadisk

import data.lib
import rego.v1

# No exception: a hard rule in CLAUDE.md
deny contains msg if {
	some vars in lib.docs("group_vars/all/main.yml")
	some id, path in object.get(vars, "pve_dir_mappings", {})
	not regex.match(`^/mnt/data1tb/[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*$`, path)
	msg := sprintf("HL-06 (CIS 3.3): mapping %s is %s, not a subfolder of /mnt/data1tb (R-008)", [id, path])
}

deny contains msg if {
	some vars in lib.docs("group_vars/all/main.yml")
	some id, path in object.get(vars, "pve_dir_mappings", {})
	startswith(path, "/mnt/data1tb/pve-backup")
	msg := sprintf("HL-06 (CIS 3.3): mapping %s exposes the vzdump folder %s (R-008)", [id, path])
}

deny contains msg if {
	some d in input
	endswith(d.path, ".tf")
	some name, blocks in d.contents.resource.proxmox_virtual_environment_container
	some r in blocks
	has_mount_point(r)
	msg := sprintf("HL-06 (CIS 3.3): container %s has a mount_point; host folders reach guests only through pve_dir_mappings (R-008)", [name])
}

has_mount_point(r) if r.mount_point

has_mount_point(r) if r.dynamic.mount_point
