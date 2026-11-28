package exceptions_test

import data.exceptions
import rego.v1

row(rule, basis, expires) := {"rule": rule, "target": "t", "basis": basis, "expires": expires}

deny_with(rows) := d if {
	d := exceptions.deny with input as {"exceptions": rows}
}

test_valid_row_passes if count(deny_with([row("HL-02", "R-005", "2999-12-31"), row("HL-02", "ADR-008", "2999-12-31")])) == 0

test_expired_row_fails if count(deny_with([row("HL-02", "R-005", "2000-01-01")])) == 1

test_unknown_rule_fails if count(deny_with([row("HL-99", "R-005", "2999-12-31")])) == 1

test_bad_basis_fails if count(deny_with([row("HL-02", "N/A", "2999-12-31")])) == 1

test_bad_date_fails if count(deny_with([row("HL-02", "R-005", "soon")])) == 1
