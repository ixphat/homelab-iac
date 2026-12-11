# ADR-003: Keep ezBookkeeping as the finance app

- Status: accepted
- Date: 2026-11-18
- Related: R-023, B-17b, ADR-002

## Context

- ezBookkeeping (VM 120, ezb.ixphat.xyz) felt fiddly and not IaC-friendly: its data lives in a SQLite DB, not in files in the repo.
- On closer look the real worry was "can I recover if a PC dies". That is already covered: nightly `app-backup` (SQLite `.backup` + integrity check), Syncthing to the home PCs, and vzdump (docs/policies/backup-policy.md).
- The owner logs about 4 purchases a day, by hand, on the phone.

## Options considered

| Option | Result |
|---|---|
| Paisa v0.8.0 + ledger-cli (plain-text ledger) | Trialled on an unpushed branch with the real ezBookkeeping data converted and reconciled to the satang, then dropped: Paisa adds data only through a text editor or file/statement import, no entry form |
| Beancount + Fava | Rejected for the UI (same text-first entry problem) |
| Actual Budget | Not trialled |
| **Keep ezBookkeeping** | Chosen |

## Decision

Keep ezBookkeeping. Improve it in place instead of migrating.

## Reason

The workflow is several quick manual entries a day on a phone. ezBookkeeping has form-based entry that works on the phone; Paisa needs file or statement imports, which do not fit.

## Consequences

- ezBookkeeping gets Authelia OIDC login (two factors), with password login as break-glass only, same pattern as Immich.
- The plain-text ledger idea is parked. Paisa was removed from VM 120, Caddy, Gatus and healthchecks; the trial branch was deleted.
- Recovery stays as it is: app backup + Syncthing + vzdump; no export file is needed.
