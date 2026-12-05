---
name: delete-comments
description: Audit code comments and remove the ones without a record ID or real reason (comment ratchet, E-172). Use for a comment cleanup round or when the comment ratchet fails.
---

# Delete comments

1. Scope: tracked files outside EXCLUDE in `scripts/comment-ratchet.py` (docs/, *.md, vendored, lock and binary files). The ratchet gives per-file counts (`scripts/comment-ratchet.baseline`); read those files for the comments themselves.
2. Classify each: tautology (repeats the code) or stale (code gone) → delete; excuse (a hack, `shortcut:`) → one backlog row per issue, comment becomes `B-nn` (in the file's comment syntax; a `shortcut:` without B-nn always fails the ratchet); decision → ADR-016 (or an append to the ADR it belongs to), comment becomes `ADR-nnn Dn: <short why>`; control ref (framework IDs need a control number, e.g. CIS 7.3) → keep, shrink to the ID only when a check covers it (CLAUDE.md); tool directive in its exact syntax (DIRECTIVE in `scripts/comment-ratchet.py`; CLAUDE.md) → keep. A one-line WHY or header/usage line may stay (frozen by the baseline).
3. Host-rendered (`*.j2`, `files/`, `content: |` blocks; not `{# #}`): leave them unless the owner agrees to a host run (`--check --diff` must show comment-only changes).
4. Deleted lines shift `file:NNN` refs in docs: re-point open refs to the code they mean, leave evidence and done rows as written.
5. `python3 scripts/comment-ratchet.py --update` lowers the baseline; commit it with the change. Never raise a line except by hand, and justify it in that commit's message.
6. Gate each commit; evidence row via skill `evidence-entry` (before/after counts, rows and ADRs opened, CI run).
