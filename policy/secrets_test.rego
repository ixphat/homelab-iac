package secrets_test

import data.secrets
import rego.v1

denials(doc) := d if {
	d := secrets.deny with input as [{"path": "ansible/roles/x/defaults/main.yml", "contents": doc}] with data.exceptions as []
}

test_vault_ref_passes if count(denials({"app_password": "{{ vault_app_password }}"})) == 0

test_vault_ref_indexed_passes if count(denials({"x": {"client_secret": "{{ vault_digests.family }}"}})) == 0

test_env_var_name_passes if count(denials({"cards": [{"immich_key": "IMMICH_FAMILY_KEY"}]})) == 0

test_bool_and_id_list_pass if count(denials({"app_password_login": false, "tofu_token_ids": ["a"]})) == 0

test_plaintext_fails if denials({"app_password": "hunter2"}) == {"HL-05 (CIS 5.2): app_password in ansible/roles/x/defaults/main.yml is not a {{ vault_* }} reference or an env var name"}

test_nested_plaintext_token_fails if count(denials({"svc": {"api_token": "abc"}})) == 1

test_non_vault_jinja_fails if count(denials({"db_secret": "{{ other_var }}"})) == 1

test_vault_file_skipped if {
	d := secrets.deny with input as [{"path": "ansible/group_vars/all/vault.yml", "contents": {"x_password": "p"}}] with data.exceptions as []
	count(d) == 0
}

# F-07: wider names, playbook vars: blocks, nested {value: ...}
test_authkey_plaintext_fails if count(denials({"tailscale_authkey": "tskey-abc"})) == 1

test_authkey_vault_passes if count(denials({"tailscale_authkey": "{{ vault_tailscale_authkey }}"})) == 0

pb(doc) := d if {
	d := secrets.deny with input as [{"path": "ansible/host.yml", "contents": doc}] with data.exceptions as []
}

test_playbook_vars_plaintext_fails if pb([{"hosts": "pve", "vars": {"db_password": "hunter2"}}]) == {"HL-05 (CIS 5.2): 0.vars.db_password in ansible/host.yml is not a {{ vault_* }} reference or an env var name"}

test_playbook_task_vars_plaintext_fails if count(pb([{"tasks": [{"name": "t", "vars": {"x_token": "abc"}}]}])) == 1

test_playbook_vars_vault_passes if count(pb([{"vars": {"db_password": "{{ vault_db_password }}"}}])) == 0

test_playbook_module_args_not_checked if count(pb([{"tasks": [{"ansible.builtin.uri": {"url_password": "x"}}]}])) == 0

test_nested_value_plaintext_fails if denials({"app_secrets": {"session_secret": {"env": "APP_SESSION_SECRET", "value": "abc"}}}) == {"HL-05 (CIS 5.2): app_secrets.session_secret.value in ansible/roles/x/defaults/main.yml is not a {{ vault_* }} reference"}

test_nested_value_env_name_fails if count(denials({"s": {"api_key": {"value": "APP_API_KEY"}}})) == 1

test_nested_value_vault_passes if count(denials({"s": {"api_key": {"env": "APP_API_KEY", "value": "{{ vault_app_api_key }}"}}})) == 0

test_value_under_other_key_passes if count(denials({"s": {"port": {"value": "8080"}}})) == 0
