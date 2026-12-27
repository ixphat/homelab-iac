# HL-07 (B-62): a role's module tasks write below an app's own folder only as its owner (become_user on the task)
package owners

import rego.v1

owned := {
	"{{ syncthing_dir }}/data/",
	"{{ seafile_data_dir }}/",
	"{{ seafile_mysql_dir }}/db",
	"{{ vaultwarden_dir }}/data/",
	"{{ ezbookkeeping_dir }}/data/",
	"{{ ezbookkeeping_dir }}/storage/",
	"{{ hermes_dir }}/data/",
	"{{ hermes_dir }}/logs/",
	"{{ n8n_dir }}/data/",
	"/mnt/immich-{{ inst.name }}/",
	"/var/lib/adguardhome/",
}

read_only := {"ansible.builtin.stat", "ansible.builtin.slurp"}

deny contains msg if {
	some d in input
	regex.match(`/roles/[^/]+/(tasks|handlers)/`, d.path)
	walk(d.contents, [_, task])
	some module, args in task
	not module in read_only
	some key in ["path", "dest"]
	some folder in owned
	startswith(args[key], folder)
	object.get(task, "become_user", "root") == "root"
	name := object.get(task, "name", "without a name")
	msg := sprintf("HL-07 (CIS 4.1): task '%s' in %s writes %s; let the folder's owner do it (become_user on the task)", [name, d.path, args[key]])
}
