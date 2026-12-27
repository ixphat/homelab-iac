# Docs rules

`scripts/check-doc-names.py` (pre-push gate and CI) checks the name characters, the docs root and the index lines for folders and root docs; `scripts/check-md-links.py` checks every link. The other rules are kept by review. Decision: [ADR-020](decisions/ADR-020-docs-layout-and-link-rewrites.md).

## Where a file goes

- A folder named for its purpose: `getting-started/` and `concepts/` (docs site pages), `policies/`, `inventories/`, `security/`, `runbooks/` (standing procedures), `compliance/`, and the records `decisions/`, `incidents/`, `audit/`, `vuln-triage/`, `evidence/`, `archive/` (finished one-offs), `assets/` (diagram source and icons), and `public/` (files the docs site serves as they are: the logo and favicon).
- The `docs/` root holds only this file, the [index](README.md), the registers, their generated views and the files ADR-020 lists as not moved yet.
- A new doc gets a line in the [index](README.md). The docs site ([ADR-021](decisions/ADR-021-docs-site-vitepress.md)) lists folders in its sidebar by itself; a new root doc or folder of pages also gets a sidebar line in `.vitepress/config.mts`.
- A page renders as plain Markdown: no raw HTML or Vue. A link to a file outside `docs/` opens it on GitHub.

## Names

- Lowercase letters, digits and hyphens; dots only for the extension or a version (`nist-csf-2.0-profile.md`).
- Records: `ADR-nnn-<title>.md`, `INC-nnn-<title>.md`, next free number.
- Dates as `YYYY-MM-DD` (or `YYYY-MM` for a period).
- A translation adds the language code: `on-site-card-th.md`.

## Signing a risk

- The agent drafts the text with the risk IDs and scores, ends it with `Signature: pending` and shows it in chat.
- The owner signs with a chat message that says "I sign R-nnn at N". "ok", "OK push" or a note from anyone else is never a signature. If the ID or the score differs from the draft, the agent asks. Without that sentence the line stays pending.
- The agent then writes `Signed: Phat (owner), <date>, approved in chat` and shows that line before the push. Older signatures stay as they are.

## Approving a commit

Each commit the agent writes ends with `Approved: chat <date time>`, the time of the owner's OK (+07), written only after the owner gave it (CM-03). Limit: the agent writes the line itself, so it proves nothing alone; at each quarterly review a small sample is compared with the chat record.

## Moving a file

`git mv`, then update every link and path to it in the same commit, the evidence log included (link targets only: link text and plain-text paths there stay as written). No stub at the old path. Record the move in a new evidence entry.
