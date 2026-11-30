# INC-005: pre-push gate fixtures committed into the repo and pushed to PR #2

Blameless postmortem. Date: 2026-11-30 (round part 36). Handler: AI coding agent, owner approved each repair step (see [incident response](../incident-response.md)). Evidence: E-161 addendum and E-162 in the [evidence log](../evidence-log.md); control: [ITGC-CM-01](../audit/itgc-change-management-2026-11.md) observation CM-01-O2; fix: B-73.

## Summary

The agent pushed Renovate PR #2's branch from a linked git worktree (a scratch checkout of that branch). Git ran the pre-push hook with `GIT_DIR` set to that worktree's git dir. The gate's fixture tests (`test-vault-encrypted-check.sh`, `test-cm01-guard.sh`) build temp repos with `git -C <tmp>`, which an exported `GIT_DIR` overrides, so their 7 fixture commits went onto the real branch, the CM-01 test moved the local `origin/main`, and `core.bare` was set to `true`. The branch on GitHub ended at the last fixture commit `44c822d`, whose tree deletes nearly every file. Nothing was merged; main, hosts and secrets were not affected.

## Timeline (2026-11-30, Asia/Bangkok; git reflog, commit dates, GitHub Actions)

| Time | Event |
|---|---|
| 21:18:28 | Agent commits `e4c3c3c`..`80d3b02` on the PR branch in the linked worktree, from trees each gated earlier with the full `scripts/pre-push-check.sh` run by hand (owner "ok ok ok") |
| 21:18:39 | Agent commits `2e44383`, `bc8ff76` on main in the main checkout |
| 21:21:38 | main pushed from the main checkout; gate passed for `bc8ff76`; CI 46438078536 green 21:21:39–21:23:51 |
| 21:22:44–21:22:57 | During the PR push's gate: fixture commits `4afcec1` (enc1, deletes the tree), `30810f8` (plain), `f93ca07`, `5e39f99`, `651fbe5`, `9670c3b`, `44c822d` land on the local branch; local `origin/main` set to `9670c3b` (21:22:53), then `44c822d` (21:22:57); `core.bare=true` |
| 21:23:31 | Push ends: output `bbd769a..80d3b02`, but the gate's last line reads "all checks passed for 44c822d" |
| after 21:23:31 | Agent notices the wrong SHA, stops, investigates read-only: `git ls-remote` shows GitHub's PR branch at `44c822d`; no secret in the fixtures; automerge off; no CI run on `44c822d`. Reports to the owner; a scratch-repo repro is blocked by the guard hook (it used `-c core.hooksPath`) and not worked around |
| 21:28:20–21:28:21 | Owner approves repair 1–2. `core.bare=false`, `git fetch origin` (local `origin/main` back to `bc8ff76`), scratch branch reset to `80d3b02`. Sweep: no other branch, tag, stash, hook, worktree config or remote ref holds a fixture commit, apart from GitHub's PR branch and its `refs/pull/2/*` |
| by 21:33:02 | B-73 fix built and proven (shell clock read after the proof runs); restore of the PR branch waits for B-73 on main and the owner's OK on a force-with-lease push |

## Impact

- GitHub branch `renovate/weekly-pin-updates` (PR #2) head `44c822d`: 7 unreviewed fixture commits; merging it would delete the repo's files. Not merged (owner merges only; Renovate `automerge: false`)
- Local repo: `core.bare=true`, `origin/main` wrong (the CM-01 guard would have refused every run: fails safe). Repaired 21:28
- No secrets: the fixtures hold a dummy `$ANSIBLE_VAULT;1.1;AES256` header line, the marker `fixture_plain_marker: x`, a copy of `ansible/cm01-guard.yml` and `other.txt`. The real vault.yml was never read
- No host impact, no playbook or tofu run, main unaffected
- The PR push's gate result is void (it reported the wrong commit); the three pushed trees had passed the gate by hand before

## Root cause

When `git push` runs from a linked worktree, git 2.56.1 starts the pre-push hook with `GIT_DIR` set to `.git/worktrees/<name>`. `scripts/pre-push-check.sh` and the fixture tests it calls inherited it. `git -C <tmp> init/add/commit/update-ref` honours `GIT_DIR` over `-C`, so every fixture operation hit the real repo, with the temp dir as its work tree; `git init` under an exported `GIT_DIR` also rewrote `core.bare`. Pushes from the main checkout were clean (main's push here, every earlier round): there git passes no `GIT_DIR`, or a relative `.git` that `git -C <tmp>` resolves inside the temp dir (not checked which). Reproduced on a throwaway clone (E-161 addendum): the old gate from a linked worktree changes the clone's config and refs and prints the wrong SHA; the fixed gate leaves both byte-identical. `scripts/test-git-env.sh` repeats this for the fixture tests in CI with a linked-worktree `GIT_DIR`.

How `44c822d` reached GitHub (owner-allowed read-only `gh api GET repos/…/activity?ref=refs/heads/renovate/weekly-pin-updates`, 2026-11-30): the branch has exactly one push after Renovate's, at 14:23:30Z (21:23:30 +07), activity type `push`, `bbd769a` → `44c822d`, by the owner's account (this session). So the one push itself delivered the fixture head; there was no second push. Not proven: why git's summary line and its local tracking ref show `80d3b02`. Likely git took the ref value for the summary before the hook ran and the one it sent after the hook had moved the branch; this was not checked in git's source.

## Detection

The agent read the gate's last line: the SHA it named was not the pushed commit. No automated check caught it.

## Corrective actions

| # | Action | Owner | Status |
|---|---|---|---|
| 1 | Local repair: `core.bare=false`, fetch, scratch branch reset; sweep of refs, stash, config, hooks, worktrees, remote | Agent (owner OK) | Done 2026-11-30 21:28 |
| 2 | B-73: the gate and both fixture tests unset `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY`, `GIT_COMMON_DIR`; `scripts/test-git-env.sh` (gate + CI) runs the fixture tests with `GIT_DIR` pointing at a throwaway repo and fails if its refs or config change | Agent (owner OK) | Done 2026-11-30: `8503822` on main, CI 46443750006 green |
| 3 | Restore GitHub's PR branch to `80d3b02` with `git push --force-with-lease` from the main checkout, after B-73 is on main and CI is green | Owner OK, agent runs | Done 2026-11-30 22:04:25 +07 (reflog), as `43f7138`, not `80d3b02`: the B-73 gate refused `80d3b02` (its tree, based on `3145d8c`, has no `scripts/test-git-env.sh`), so the 4 PR commits were rebased onto `058d254` (owner OK; patches identical, the inventory regenerated for shifted line numbers) and pushed with the lease on `44c822d`; gate and `git ls-remote` both name `43f7138`; PR CI 46446049796 and 46446065311 green |
| 4 | Process: push only from the main checkout, never from a linked worktree; after every push, `git ls-remote` must show the intended SHA (B-73 row, agent memory) | Agent | Done 2026-11-30 |

## What went well

- The gate prints the commit it checked; that one line exposed the fault within minutes
- The agent stopped and reported instead of repairing on its own; the guard hook blocked a workaround attempt and it was not bypassed
- Owner-only merge and Renovate's automerge off kept the destructive head out of main

## What to do differently

- Tests that build temp repos must not trust the inherited git environment
- A push that succeeds is not proof of what was pushed: compare `git ls-remote` with the intended SHA after every push
