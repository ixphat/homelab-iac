# Publish the repo

Turns this repo public and sets the GitHub protection that goes with it. **Status: done 2026-12-22 (E-219); the repo is public.** The blocker B-116 (rotate credentials before publication) was cleared the same day (E-218). The publication review is E-217. Steps 1 to 5 are the owner's, in the browser; the agent reads the settings back afterwards.

## Before

- [x] B-116 is done for every credential in its scope, and its evidence entry shows each old one refused (E-218)
- [x] GitHub two-factor authentication is on, recovery codes checked (owner-reported, E-219)
- [x] gitleaks over every ref finds nothing new, and every commit since E-217 was read as public text (E-219)
- [ ] No open pull request, and no workflow log or artifact added since E-217 that was not checked. Not met as written: six Renovate pull requests were open; their content was checked and publication went ahead. Every log was checked, and there was no artifact (E-219)

## Steps

1. Settings → General → Danger Zone: change the visibility to public.
2. Settings → Advanced Security: turn on secret scanning and push protection. They are two switches: read both back.
3. Settings → Actions → General:
   - Approval for running fork pull request workflows: **Require approval for all external contributors**
   - Actions permissions: **Require actions to be pinned to a full-length commit SHA** (every action here already is)
   - Workflow permissions: leave at **Read repository contents**, and leave "Allow GitHub Actions to create and approve pull requests" off
4. Settings → Rules → Rulesets: create the ruleset below.
5. Run the `security` workflow on `main` and wait for green. It covers the commits pushed on the local gate alone, listed in E-212, E-217 and E-218.
6. Commit the classification change below, with an evidence entry.

## Ruleset for main

| Setting | Value |
|---|---|
| Name | `main` |
| Enforcement | Active |
| Target | Default branch |
| Bypass list | Empty, the owner included |
| Restrict deletions | On |
| Block force pushes | On |
| Require a pull request, require status checks | Off: commits go straight to `main` (R-039) |

Check: `gh api repos/{owner}/{repo}/rules/branches/main` lists `deletion` and `non_fast_forward` and nothing else. No test force push against `main`.

This covers the force-push and deletion part of R-039 and R-064. It does not tell the agent's pushes from the owner's; that stays with B-113.

## Classification change

Same commit as the evidence entry:

- [data-inventory.md](../inventories/data-inventory.md), row "Repo, everything else": class **Public**, place "GitHub (public) + both PCs"
- [data-management.md](../policies/data-management.md): move "This repo (outside the vault and state)" from the Internal examples to the Public ones, and drop the B-116 remark in "Never in"
- [threat-model.md](../security/threat-model.md), row "GitHub + CI": "Public repo"
- [risk-register.md](../risk-register.md): update R-039, R-051 and R-064 for the ruleset and R-069 for the public repo; the owner re-rates them
- [ADR-021](../decisions/ADR-021-docs-site-vitepress.md): dated note that repo-file links no longer need a GitHub login
- `renovate.json`, description: "main has no branch protection" becomes "main requires no status checks"

## Going back

Changing the visibility back to private stops new readers only. Copies, forks and search caches stay, so anything that was public counts as disclosed.
