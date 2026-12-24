# ADR-032: CISO Assistant on the ExpertBook, a 14-day trial

- Status: proposed (round part 96, 2026-12-24); the trial ends 14 days after the first import with keep or delete (B-131)
- Date: 2026-12-24
- Related: ADR-002, ADR-020, B-131, R-028; ISO/IEC 27001:2022 6.1.2, 6.1.3; NIST CSF ID.RA

## Context

- The owner wants to learn a GRC tool on real data: the 77 risks and the 93 controls of the [Statement of Applicability](../compliance/iso27001-soa.md).
- The repo already does this work, with better proof: Git shows who changed what and when. In CISO Assistant the audit log is in the paid edition only.
- pve has no room for another 3 GB guest next to the ones planned.

## Decision

1. **The repo stays the source of truth; the tool is a view of it.** `scripts/grc-import.py` copies one way. Nothing is copied back by hand. An edit in the page to an imported field is overwritten at the next import.
2. **Only on the ExpertBook, only on `localhost`.** No guest, no firewall change, no login through Authelia, no use from the phone. Its login is one local admin.
3. **Rootless Podman with `podman kube play` and one file, `grc/pod.yaml`.** It needs no extra package.
   - Three containers: backend, worker, web page. Not included: Qdrant, MCP and the project's Caddy.
   - Memory limits of 2, 1 and 1 GB, 4 GB together. The web page's Node heap is limited to 768 MB, so that it cleans up before it hits its limit.
   - Podman gives a new volume to root and the backend runs as user 1001. A small first container hands the volume over and stops.
   - Read-only root filesystem, no capabilities, debug off. `restartPolicy: Never`: nothing starts with Windows or WSL.
4. **v4.5.0, pinned by tag and digest, no automatic updates.** Renovate, the image scan and the generated software inventory do not cover it. That is acceptable for 14 days on localhost with public data, not for longer use.
5. **What is copied, and how.**
   - Risks match on their R-number, controls on their Annex A number. A second import updates and makes no doubles.
   - Our "residual" (controls in place) is the tool's "current". The tool's own "residual" stays empty. A 5×5 matrix of our own shows our scores as they are.
   - "No evidence" stays "not assessed". Both kinds of partial become "partially compliant", and the exact status is in the observation.
   - A closed risk gets the treatment "cancelled" and no current score.
   - A row the script cannot read stops it before the first request, and the message names the row. A risk that left the repo is named, not deleted.
6. **The script never accepts a risk.** A signature is copied as text with its date. "Accepted" as treatment appears only when the register has a signed block, or the owner's dated decision on the entry's Treatment line. The second kind has no signed block (R-043, R-044, R-045 and R-056): the text in the tool says so and the dry run counts them. "Proposed" stays "open". Five old signed blocks name no risk in their heading. Their text is final, so the script holds a fixed list of what they cover.
7. **The API token** has all rights of its user, because a narrow one is paid. It lives 30 days and comes from a hidden prompt or from a file outside the repo. The script talks to this PC only.
8. **Copyright and privacy.** No ISO text, export, screenshot or CIS file in the repo; `.gitignore` covers the export types. Only content that is already public goes into the tool. The tool's own CIS mapping is never our rating.

## Alternatives

- **A page on the docs site** with a heat map and filters: simpler and safer, but it teaches no GRC tool. It is the fallback after "delete".
- **Probo**: needs PostgreSQL, file storage and a headless Chrome, and had 25 advisories in 2026.
- **On pve**: its own VM behind Caddy and Authelia, started only when used. Only after "keep", and after n8n. It then needs its own ADR and risk entry, an update path and the image scan.
- **CSV import with the project's own tools**: makes a new copy each time, and leaves export files behind.

## Consequences

- **Known weakness**: the project promises security advisories, but GitHub shows none, while several releases contain "security tightening". The one public CVE (CVE-2026-135165, medium) is fixed in the version used here.
- **Who can reach it**: programs on the ExpertBook. They already run as the owner (R-028), and the data is public.
- **Worst case**: the page shows something wrong. We notice at the next import, which prints every field it corrects. The way back is the next import, or delete and import again.
- **No backup**: the repo rebuilds it. Only things made in the page itself are lost.
- **Not tested before the first start**: the containers. CT 121 has no Podman and runs no third-party code. The import is tested against a fake API in CI.

## Rollback

"Delete everything" in the [runbook](../runbooks/ciso-assistant.md), then revert the commits.
