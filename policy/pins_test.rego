package pins_test

import data.pins
import rego.v1

row(r) := [{"path": "/tmp/x/software-inventory.json", "contents": r}]

img(pin) := row({"group": "image", "component": "docker.io/x/app", "pin": pin, "source": "s"})

dl(pin) := row({"group": "download", "component": "https://example.org/tool.tgz", "pin": pin, "source": "s"})

ok_exc := [{"rule": "HL-02", "target": "https://example.org/tool.tgz", "basis": "R-001", "expires": "2999-12-31"}]

old_exc := [{"rule": "HL-02", "target": "https://example.org/tool.tgz", "basis": "R-001", "expires": "2000-01-01"}]

test_hl01_digest_passes if count(pins.deny) == 0 with input as img("digest") with data.exceptions as []

test_hl01_tag_only_fails if count(pins.deny) == 1 with input as img("tag only") with data.exceptions as []

test_hl01_latest_fails if count(pins.deny) == 1 with input as img("unpinned") with data.exceptions as []

test_hl02_checksum_passes if count(pins.deny) == 0 with input as dl("checksum") with data.exceptions as []

test_hl02_unpinned_fails if count(pins.deny) == 1 with input as dl("unpinned") with data.exceptions as []

test_hl02_exception_passes if count(pins.deny) == 0 with input as dl("unpinned") with data.exceptions as ok_exc

test_hl02_expired_exception_fails if count(pins.deny) == 1 with input as dl("unpinned") with data.exceptions as old_exc
