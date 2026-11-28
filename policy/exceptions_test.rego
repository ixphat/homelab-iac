package exception_rows_test

import data.exception_rows
import data.lib
import rego.v1

row(rule, basis, expires) := {"rule": rule, "target": "t", "basis": basis, "expires": expires}

# One unpinned download named "t": HL-02 has a finding for target "t"
input_t := [{"path": "/tmp/x/software-inventory.json", "contents": {"group": "download", "component": "t", "pin": "unpinned", "source": "s"}}]

denials(rows) := d if {
	d := exception_rows.deny with input as input_t with data.exceptions as rows
}

warnings(rows) := w if {
	w := exception_rows.warn with input as input_t with data.exceptions as rows
}

in_days(n) := lib.date(time.add_date(time.now_ns(), 0, 0, n))

test_valid_row_passes if count(denials([row("HL-02", "R-005", "2999-12-31"), row("HL-02", "ADR-008", "2999-12-31")])) == 0

test_expired_row_fails if count(denials([row("HL-02", "R-005", "2000-01-01")])) == 1

test_unknown_rule_fails if count(denials([row("HL-99", "R-005", "2999-12-31")])) == 1

test_bad_basis_fails if count(denials([row("HL-02", "N/A", "2999-12-31")])) == 1

test_bad_date_fails if count(denials([row("HL-02", "R-005", "soon")])) == 1

test_used_far_row_no_warning if count(warnings([row("HL-02", "R-005", "2999-12-31")])) == 0

test_expiring_in_5_days_warns if {
	warnings([row("HL-02", "R-005", in_days(5))]) == {sprintf("exception expires within 14 days (%s): HL-02 on t, basis R-005", [in_days(5)])}
}

test_expiring_in_15_days_no_warning if count(warnings([row("HL-02", "R-005", in_days(15))])) == 0

test_unused_row_warns if {
	warnings([row("HL-01", "R-005", "2999-12-31")]) == {"unused exception (no finding matches it, remove the row): HL-01 on t, basis R-005"}
}

test_expired_row_no_unused_warning if count(warnings([row("HL-01", "R-005", "2000-01-01")])) == 0
