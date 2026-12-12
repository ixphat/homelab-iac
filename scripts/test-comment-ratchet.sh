#!/usr/bin/env bash
# Fixture test for comment-ratchet.py (E-172): added comment fails, removed one passes and lowers the baseline, ID comment passes.
set -uo pipefail
# B-73: an inherited GIT_DIR would point the fixture repo at a real one (INC-005)
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
rat=$(cd "$(dirname "$0")" && pwd)/comment-ratchet.py
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir -p "$t/scripts" "$t/docs/decisions" "$t/docs/incidents" "$t/r/templates"
git -C "$t" init -q
printf '| B-12 | open |\n| ~~B-13~~ | done |\n' > "$t/docs/cis-ig1-assessment.md"
printf '| E-001 | 2026-01-01 |\n' > "$t/docs/evidence-log.md"
printf '### R-008\n' > "$t/docs/risk-register.md"
: > "$t/docs/decisions/ADR-001-x.md"
: > "$t/docs/incidents/INC-001-x.md"
# shellcheck disable=SC2016 # E-172: a literal ${#a[@]} the ratchet must not count
printf '#!/bin/sh\n# why one\necho "a # b" "c \\" # d" http://x/#y ${#a[@]}\n' > "$t/a.sh"
printf '{# why two #}\n{{#if x}}\n{#\n  B-12: id\n#}\nx: 1 # B-12: id\n' > "$t/r/templates/c.yml.j2"
printf 'A\techo hi # data, not a comment\n' > "$t/x.cases"
printf '// why three\nx := 1\n' > "$t/g.go"
printf 'k: v # not counted: docs/ is out of scope\n' > "$t/docs/d.yml"
printf '1\ta.sh\n1\tg.go\n1\tr/templates/c.yml.j2\n' > "$t/scripts/comment-ratchet.baseline"
git -C "$t" add -A
fail=0
want() {
  w=$1; n=$2; p=$3; shift 3
  python3 "$rat" --root "$t" "$@" > "$t/out" 2>&1; g=$?
  [ "$g" = "$w" ] || { echo "::error::comment-ratchet: $n exit $g, want $w"; cat "$t/out"; fail=1; }
  [ "$w" = 0 ] || grep -qE "^::error::comment-ratchet: $p( has|:)" "$t/out" || { echo "::error::comment-ratchet: $n failed without an error line for $p"; fail=1; }
}
base() { cat "$t/scripts/comment-ratchet.baseline"; }
want 0 at-baseline -
printf '# why four\n' >> "$t/a.sh"
want 1 added-comment a.sh
want 1 update-never-raises a.sh --update
grep -qx '1	a.sh' <(base) || { echo "::error::comment-ratchet: --update raised a.sh"; fail=1; }
printf '#!/bin/sh\necho ok # CIS 4.1\n' > "$t/a.sh"
printf '{# why five #}\n' >> "$t/r/templates/c.yml.j2"
want 1 added-jinja-comment r/templates/c.yml.j2
printf '{# why two #}\n{{#if x}}\nx: 1 # B-12: id\n' > "$t/r/templates/c.yml.j2"
want 0 removed-and-id-comment -
grep -q 'run --update' "$t/out" || { echo "::error::comment-ratchet: no stale-baseline warning"; fail=1; }
want 0 update-lowers - --update
grep -q 'a.sh' <(base) && { echo "::error::comment-ratchet: --update kept a.sh at 0"; fail=1; }
grep -qx '1	r/templates/c.yml.j2' <(base) || { echo "::error::comment-ratchet: --update lost the jinja comment"; fail=1; }
grep -qx '1	g.go' <(base) || { echo "::error::comment-ratchet: --update lost the // comment"; fail=1; }
printf '# shellcheck disable=SC2086\n# v1.2.3\n# R-008: never format\n# CIS 7.3 x\n# NIST PR.AA-01 x\n# NIST CSF 2.0 GV.OC-01 x\n# ISO A.8.9 x\n# ISO 27001:2022 A.5.15 x\n# ITGC-CM-01 x\n# shortcut: slow path, B-12\n' > "$t/e.sh"; git -C "$t" add e.sh
want 0 new-file-allowed-only -
printf '# new why\n' >> "$t/e.sh"
want 1 new-file-disallowed e.sh
printf '# shellcheck disable=SC2086\n# see CIS and NIST\n' > "$t/e.sh"
want 1 bare-framework-name e.sh
printf '# shortcut: no row, only R-008\n' > "$t/h.sh"; git -C "$t" add h.sh
printf '5\th.sh\n' >> "$t/scripts/comment-ratchet.baseline"
rm "$t/e.sh"; git -C "$t" rm -q --cached e.sh
want 1 shortcut-without-backlog-row h.sh
grep -q '^::error::comment-ratchet: h\.sh:1: shortcut:' "$t/out" || { echo "::error::comment-ratchet: shortcut rule did not name h.sh:1"; fail=1; }
printf '# Shortcut: capitalised, only R-008\n' > "$t/h.sh"
want 1 capitalised-shortcut h.sh
printf '# shortcut: no row yet, B-12\n' > "$t/h.sh"
want 0 shortcut-with-backlog-row -
mkdir -p "$t/ansible"
printf '{{/* B-12: id\n     why six */}}\nx: "a/*b" /* why seven */\n' > "$t/m.tmpl"
printf '/* why eight */ a {}\nb { color: #fff; }\n' > "$t/s.css"
printf 'x: 1 {# why nine\n  why ten #}\n' > "$t/ansible/p.yml"
git -C "$t" add m.tmpl s.css ansible/p.yml
want 1 block-comment-lines m.tmpl
grep -q '^::error::comment-ratchet: s\.css has 1' "$t/out" || { echo "::error::comment-ratchet: /* */ in s.css not counted"; fail=1; }
grep -q '^::error::comment-ratchet: ansible/p\.yml has 2' "$t/out" || { echo "::error::comment-ratchet: {# #} in ansible/p.yml not counted per line"; fail=1; }
printf '2\tm.tmpl\n1\ts.css\n2\tansible/p.yml\n' >> "$t/scripts/comment-ratchet.baseline"
want 0 block-comment-at-baseline -
printf '#!/usr/bin/env bash\n# shellcheck disable=SC2086,SC2016\n# shellcheck source=/dev/null\nx # noqa: S310\n# noqa: jinja[invalid]\n# checkov:skip=CKV2_ANSIBLE_1\n# renovate: datasource=docker depName=caddy\nx # gitleaks:allow\n# v1.2.3\n# Managed by Ansible (roles/x)\n' > "$t/k.sh"; git -C "$t" add k.sh
want 0 exact-directives -
printf '# shellcheck is fine here\nx # noqa because prose\n# shellcheck disable=SC2086 # why\n# CKV_AWS_1 prose\n# Managed by Ansible. prose\n# checkov:skip=CKV2_ANSIBLE_1: prose\n# SPDX-License-Identifier: MIT\n' >> "$t/k.sh"
want 1 directive-with-prose k.sh
grep -q '^::error::comment-ratchet: k\.sh has 7' "$t/out" || { echo "::error::comment-ratchet: prose next to a directive not counted"; fail=1; }
printf '7\tk.sh\n' >> "$t/scripts/comment-ratchet.baseline"
printf '# B-12, B-13, E-001, R-008, ADR-001, INC-001\n# ITGC-CM-01-E3 x\n' > "$t/i.sh"; git -C "$t" add i.sh
want 0 existing-ids -
printf '# B-12..B-99: x\n' > "$t/i.sh"
want 1 range-end-checked i.sh
grep -q '^::error::comment-ratchet: i\.sh:1: B-99 has no row' "$t/out" || { echo "::error::comment-ratchet: range end B-99 not checked"; fail=1; }
for id in B-99 B-27 E-133 R-999 ADR-015 INC-999; do
  printf '# %s: x\n' "$id" > "$t/i.sh"
  want 1 "missing-$id" i.sh
  grep -q "^::error::comment-ratchet: i\.sh:1: $id has no row" "$t/out" || { echo "::error::comment-ratchet: $id without a record not named"; fail=1; }
done
echo "comment-ratchet fixtures: fail=$fail"
exit "$fail"
