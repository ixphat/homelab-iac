# Shared by every rule: the combined input and the exception list (policy/exceptions.yaml, passed with --data).
package lib

import rego.v1

date(ns) := sprintf("%04d-%02d-%02d", time.date(ns))

# UTC dates, compared as text like the image gate (scripts/scan-images.sh): expired when expires < today
today := date(time.now_ns())

soon := date(time.add_date(time.now_ns(), 0, 0, 14)) # ADR-014 C4 window

# Contents of the combined input files whose path ends with suffix (a YAML/JSON list gives one doc per item)
docs(suffix) := [d.contents | some d in input; endswith(d.path, suffix)]

excepted(rule, target) if {
	some e in data.exceptions
	e.rule == rule
	e.target == target
	e.expires >= today
}
