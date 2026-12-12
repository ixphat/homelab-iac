# IDs

Records, code comments and commits refer to each other by ID. Each series counts up; a new record takes the next free number, and a number that was reserved or skipped is never used.

## Record series

| Prefix | Record | Lives in | Example |
|---|---|---|---|
| `E-nnn` | Evidence entry: a dated check, run or change with its method and result | [Evidence log](../evidence-log.md) (append-only) | E-176: the DNS switch to AdGuard Home |
| `B-nnn` | Backlog item: open or done work, tied to a CIS safeguard | [CIS IG1 assessment](../cis-ig1-assessment.md#prioritized-backlog) | B-85: remove Pi-hole |
| `R-nnn` | Risk, with treatment and any accepted exception | [Risk register](../risk-register.md) | R-031: Gatus built from source |
| `ADR-nnn` | Architecture decision | [decisions/](../decisions/) | ADR-017: AdGuard Home replaces Pi-hole |
| `INC-nnn` | Incident write-up | [incidents/](../incidents/) | INC-001: Ansible vault password lost |

Reserved and skipped numbers are listed at the top of the evidence log.

## Finding and control series

| Prefix | Meaning | Defined in |
|---|---|---|
| `A-nn` | Finding of the part 28 whole-repo audit (A-01–A-47) | [audit report](../evidence/audit-part28-2026-11-28.md) |
| `F-nn` | Finding of an ITGC audit report, local to that report | [audit/](../audit/) |
| `S-n` and area prefixes | Findings of a security audit, local to that report; they become B- or R- rows when opened | [audit method](../audit/method.md) |
| `HL-nn` | Conftest policy rule (HL-01–HL-06) | [Policy as code](../compliance/policy-as-code.md) |
| `ITGC-CM-01`, `ITGC-AM-01` | IT general controls: change management, access management | [audit/](../audit/) |
| `CM-01-E<n>` | Logged use of the CM-01 emergency override | [ITGC change management](../audit/itgc-change-management-2026-11.md) |

Framework references use the framework's own numbering: CIS Controls v8.1 safeguards as `x.y` (for example `4.1`), NIST CSF 2.0 as `PR.PS-01`, ISO 27001:2022 Annex A as `A.8.8` or `8.8`.

## In code

A code comment carries a WHY or the ID of the control it implements, nothing else. The ID points to the record that explains it:

```yaml
- name: CM-01 guard (clean tree, HEAD == origin/main)
  hosts: all
  gather_facts: false
  any_errors_fatal: true # ITGC-CM-01: one failed host stops every host
```

`scripts/comment-ratchet.py` (CI and the pre-push gate) fails when a file gains a comment that carries no ID or tool directive (its baseline counts the existing ones), or when a B-, E-, R-, ADR- or INC- ID in a comment has no record in `docs/`.

## In commits

Conventional Commits, one item per commit, with the ID in the subject or body:

```text
docs(evidence): E-189 docs site scaffold and first pages, push and CI run
docs(backlog): B-101 remaining docs site pages
```
