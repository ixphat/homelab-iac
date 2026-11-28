# HL-01, HL-02. Input: one row of `scripts/software-inventory.py --json` (Conftest splits the array).
# The inventory script already resolves the Jinja compose templates; Rego only decides.
package pins

import data.lib
import rego.v1

# HL-01: every container image is pinned by digest (tag + @sha256)
deny contains msg if {
	input.group == "image"
	input.pin != "digest"
	not lib.excepted("HL-01", input.component)
	msg := sprintf("HL-01 (CIS 2.2, 7.4): image %s is %s, not pinned by digest (%s)", [input.component, input.pin, input.source])
}

# HL-02: every other component has a pin (version, checksum or digest), or an exception tied to a risk
deny contains msg if {
	input.group != "image"
	unpinned(input.pin)
	not lib.excepted("HL-02", input.component)
	msg := sprintf("HL-02 (CIS 2.2): %s is %s (%s)", [input.component, input.pin, input.source])
}

unpinned(pin) if startswith(pin, "unpinned")

unpinned("tag only")
