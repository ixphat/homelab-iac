package owners_test

import data.owners
import rego.v1

denials(task) := d if {
	d := owners.deny with input as [{"path": "ansible/roles/x/tasks/main.yml", "contents": [{"block": [task]}]}]
}

test_edit_as_root_fails if count(denials({"name": "t", "ansible.builtin.blockinfile": {"path": "{{ seafile_data_dir }}/a"}})) == 1

test_xml_edit_as_root_fails if count(denials({"name": "t", "community.general.xml": {"path": "{{ syncthing_dir }}/data/config/config.xml"}})) == 1

test_task_without_name_fails if count(denials({"ansible.builtin.copy": {"dest": "{{ hermes_dir }}/data/a"}})) == 1

test_become_root_fails if count(denials({"ansible.builtin.copy": {"dest": "{{ hermes_dir }}/data/a"}, "become_user": "root"})) == 1

test_as_the_owner_passes if count(denials({"ansible.builtin.copy": {"dest": "{{ hermes_dir }}/data/a"}, "become_user": "u"})) == 0

test_the_folder_itself_passes if count(denials({"ansible.builtin.file": {"path": "{{ syncthing_dir }}/data"}})) == 0

test_root_owned_file_passes if count(denials({"ansible.builtin.template": {"dest": "{{ syncthing_dir }}/compose.yml"}})) == 0

test_stat_passes if count(denials({"ansible.builtin.stat": {"path": "{{ hermes_dir }}/data/.env"}})) == 0
