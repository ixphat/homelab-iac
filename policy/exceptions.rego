# Checks policy/exceptions.yaml (data.exceptions) against every rule's findings in the same combined run.
# Fails: malformed or expired row. Warns: row expiring within 14 days (like ADR-014 C4), row that matches no finding.
package exception_rows

import data.lib
import rego.v1

rules := {"HL-01", "HL-02", "HL-03", "HL-04", "HL-05"}

all_findings := (data.pins.findings | data.guests.findings) | data.secrets.findings

deny contains msg if {
	some e in data.exceptions
	not valid(e)
	msg := sprintf("exception row is malformed (rule, target, basis R-nnn/ADR-nnn, expires YYYY-MM-DD): %v", [e])
}

deny contains msg if {
	some e in data.exceptions
	valid(e)
	e.expires < lib.today
	msg := sprintf("expired exception (%s): %s on %s, basis %s", [e.expires, e.rule, e.target, e.basis])
}

warn contains msg if {
	some e in data.exceptions
	valid(e)
	e.expires >= lib.today
	e.expires <= lib.soon
	msg := sprintf("exception expires within 14 days (%s): %s on %s, basis %s", [e.expires, e.rule, e.target, e.basis])
}

warn contains msg if {
	some e in data.exceptions
	valid(e)
	e.expires >= lib.today
	not used(e)
	msg := sprintf("unused exception (no finding matches it, remove the row): %s on %s, basis %s", [e.rule, e.target, e.basis])
}

used(e) if {
	some f in all_findings
	f.rule == e.rule
	f.target == e.target
}

valid(e) if {
	e.rule in rules
	is_string(e.target)
	e.target != ""
	regex.match(`^(R|ADR)-\d{3}$`, e.basis)
	regex.match(`^\d{4}-\d{2}-\d{2}$`, e.expires)
}
