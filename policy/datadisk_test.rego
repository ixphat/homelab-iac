package datadisk_test

import data.datadisk
import rego.v1

vars(maps) := {"path": "ansible/group_vars/all/main.yml", "contents": {"pve_dir_mappings": maps}}

ct(extra) := {"path": "terraform/web.tf", "contents": {"resource": {"proxmox_virtual_environment_container": {"web": [object.union({"vm_id": 115}, extra)]}}}}

denials(docs) := d if {
	d := datadisk.deny with input as docs
}

test_subfolders_pass if count(denials([vars({"a": "/mnt/data1tb/immich-family", "b": "/mnt/data1tb/x/y"}), ct({})])) == 0

test_whole_disk_fails if denials([vars({"all": "/mnt/data1tb"})]) == {"HL-06 (CIS 3.3): mapping all is /mnt/data1tb, not a subfolder of /mnt/data1tb (R-008)"}

test_trailing_slash_fails if count(denials([vars({"all": "/mnt/data1tb/"})])) == 1

test_dotdot_fails if count(denials([vars({"up": "/mnt/data1tb/a/.."})])) == 1

test_other_path_fails if count(denials([vars({"etc": "/etc"})])) == 1

test_backup_folder_fails if denials([vars({"bk": "/mnt/data1tb/pve-backup"})]) == {"HL-06 (CIS 3.3): mapping bk exposes the vzdump folder /mnt/data1tb/pve-backup (R-008)"}

test_backup_subfolder_fails if count(denials([vars({"bk": "/mnt/data1tb/pve-backup2/dump"})])) == 1

test_mount_point_fails if count(denials([ct({"mount_point": [{"volume": "/mnt/data1tb", "path": "/data"}]})])) == 1

test_dynamic_mount_point_fails if count(denials([ct({"dynamic": {"mount_point": [{"for_each": [1], "content": [{"volume": "/mnt/data1tb", "path": "/data"}]}]}})])) == 1

test_other_dynamic_block_passes if count(denials([ct({"dynamic": {"network_interface": [{"for_each": [1], "content": [{"name": "eth0"}]}]}})])) == 0
