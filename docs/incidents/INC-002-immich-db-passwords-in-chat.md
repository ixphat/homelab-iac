# INC-002: Immich database passwords pasted into an AI chat

Blameless postmortem. Date: 2026-11-16. Handler: owner (see [incident response](../incident-response.md)). Evidence: E-033 in the [evidence log](../evidence-log.md).

## Summary

While checking which vault entries were still in use, the owner pasted part of the decrypted vault into the Claude Code chat, including both values of `vault_immich_db_passwords` (Postgres password of each Immich instance). The values left the owner's machine. Both passwords were rotated the same afternoon; no sign of misuse, no data loss, no outage beyond a container restart.

## Timeline (2026-11-16, Asia/Bangkok)

Exact times were not written down; order is from the chat.

| Step | Event |
|---|---|
| 1 | Owner pastes the `vault_immich_db_passwords` block (and two Tailscale placeholder values) into the chat to ask whether they are still used |
| 2 | Agent flags the exposure, checks the code: still used (`roles/immich/templates/env.j2`), Postgres not published (`compose.yml.j2` publishes only the server port) |
| 3 | Owner decides to rotate. New passwords generated in Vaultwarden (48 letters/digits) |
| 4 | `\password postgres` in each `database` container (hidden prompt, nothing in shell history) |
| 5 | Vault updated (`ansible-vault edit`); a format slip (YAML lines in the JSON vault) fixed and checked with a parse test that prints key names only |
| 6 | `services.yml` `--check --diff`, then real run: both Immich `.env` files changed, server + database recreated, all containers `healthy`; both instances log in (E-033) |

## Impact

- Two database passwords exposed outside the owner's machine. Postgres listens only on each compose project's internal Docker network, so using them needed access inside VM 120, where the `.env` files can be read anyway
- No unauthorised access seen; old passwords no longer work
- Old vzdump backups of VM 120 and the old `.env` inside them still contain the old passwords (accepted: they no longer open anything)

## Root cause

- Decrypted vault output was pasted to ask a question that only needed the key names
- The habit "compare secrets by hash, never paste them" (used for the Discord webhook the same day) wasn't applied to a quick question

## Corrective actions

| # | Action | Owner | Status |
|---|---|---|---|
| 1 | Rotate both Immich DB passwords | Owner | Done 2026-11-16 (E-033) |
| 2 | To ask about vault entries, show key names only: `ansible-vault view … \| python3 -c 'import json,sys; print(sorted(json.load(sys.stdin)))'` | Owner | Done 2026-11-16 (rule below) |
| 3 | Delete the old passwords from Vaultwarden once both instances work | Owner | Done 2026-11-16 |

## What went well

- The exposure was flagged at once and assessed against the actual compose files, not guessed
- Rotation needed no downtime planning: `\password` changes the DB first, the playbook then recreates the containers with the new value
