# HL-01, HL-02. Input: rows of `scripts/software-inventory.py --json`, saved as software-inventory.json.
# The inventory script already resolves the Jinja compose templates; Rego only decides.
package pins

import data.lib
import rego.v1

# HL-01: every container image is pinned by digest (tag + @sha256)
findings contains {"rule": "HL-01", "target": r.component, "msg": msg} if {
	some r in lib.docs("software-inventory.json")
	r.group == "image"
	r.pin != "digest"
	msg := sprintf("HL-01 (CIS 2.2, 7.4): image %s is %s, not pinned by digest (%s)", [r.component, r.pin, r.source])
}

# HL-02: every other component has a pin (version, checksum or digest), or an exception tied to a risk
findings contains {"rule": "HL-02", "target": r.component, "msg": msg} if {
	some r in lib.docs("software-inventory.json")
	r.group != "image"
	unpinned(r.pin)
	msg := sprintf("HL-02 (CIS 2.2): %s is %s (%s)", [r.component, r.pin, r.source])
}

unpinned(pin) if startswith(pin, "unpinned")

unpinned("tag only")

deny contains f.msg if {
	some f in findings
	not lib.excepted(f.rule, f.target)
}
