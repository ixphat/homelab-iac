# Shared by every rule: the exception list (policy/exceptions.yaml, passed with --data).
package lib

import rego.v1

# UTC date, compared as text like the image gate (scripts/scan-images.sh): expired when expires < today
today := sprintf("%04d-%02d-%02d", time.date(time.now_ns()))

excepted(rule, target) if {
	some e in data.exceptions
	e.rule == rule
	e.target == target
	e.expires >= today
}
