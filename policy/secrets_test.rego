package secrets_test

import data.secrets
import rego.v1

deny_with(doc) := d if {
	d := secrets.deny with input as doc with data.exceptions as []
}

test_vault_ref_passes if count(deny_with({"app_password": "{{ vault_app_password }}"})) == 0

test_vault_ref_indexed_passes if count(deny_with({"x": {"client_secret": "{{ vault_digests.family }}"}})) == 0

test_env_var_name_passes if count(deny_with({"cards": [{"immich_key": "IMMICH_FAMILY_KEY"}]})) == 0

test_bool_and_id_list_pass if count(deny_with({"app_password_login": false, "tofu_token_ids": ["a"]})) == 0

test_plaintext_fails if deny_with({"app_password": "hunter2"}) == {"HL-05 (CIS 5.2): app_password is not a {{ vault_* }} reference or an env var name"}

test_nested_plaintext_token_fails if count(deny_with({"svc": {"api_token": "abc"}})) == 1

test_non_vault_jinja_fails if count(deny_with({"db_secret": "{{ other_var }}"})) == 1
