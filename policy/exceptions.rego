# Input: policy/exceptions.yaml. Every row needs a known rule, a target, a risk or ADR, and a date not yet passed.
package exceptions

import data.lib
import rego.v1

rules := {"HL-01", "HL-02", "HL-03", "HL-04", "HL-05"}

deny contains msg if {
	some e in input.exceptions
	not valid(e)
	msg := sprintf("exception row is malformed (rule, target, basis R-nnn/ADR-nnn, expires YYYY-MM-DD): %v", [e])
}

deny contains msg if {
	some e in input.exceptions
	valid(e)
	e.expires < lib.today
	msg := sprintf("expired exception (%s): %s on %s, basis %s", [e.expires, e.rule, e.target, e.basis])
}

valid(e) if {
	e.rule in rules
	is_string(e.target)
	e.target != ""
	regex.match(`^(R|ADR)-\d{3}$`, e.basis)
	regex.match(`^\d{4}-\d{2}-\d{2}$`, e.expires)
}
