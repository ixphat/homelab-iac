# ADR-021: Docs site with VitePress, built from docs/ in place

- Status: accepted (owner, 2026-12-12, round part 54), amended 2026-12-13 (part 67)
- Date: 2026-12-12
- Related: ADR-009, ADR-020, ITGC-CM-01

## Context

The repo has over a hundred docs but no way in for a reader who does not know the lab yet, the owner included. A docs site with a sidebar, search and short product-style pages (overview, concepts, guides, reference, with real file paths and snippets) makes the repo readable on its own. ADR-020 already chose folders by purpose and left Diataxis categories to a site generator's sidebar.

## Decision

1. **VitePress 1.6.4** (latest stable; 2.0 is still alpha), built from `docs/` in place: `.vitepress/config.mts` at the repo root sets `srcDir: 'docs'`. No file moves; folders keep their ADR-020 names.
2. **Sidebar in config**, four groups: Getting started (`docs/getting-started/`), Concepts (`docs/concepts/`), Guides (the runbooks and incident response), Reference (policies, inventories, security, compliance, the registers, decisions, incidents, audits). New site pages go in the first two folders, created only when they get a page; existing docs stay where ADR-020 put them. Folder groups are read from disk, so a new ADR appears without a config edit. Pages are neutral reference writing, like typical product docs.
3. **Existing docs build unchanged**: raw HTML is off and every page renders inside `v-pre`, because docs hold Jinja `{{ }}` and `<placeholder>` text. A link to something the site does not serve (code outside `docs/`, folders, configs, images and text files under `docs/evidence/`) is rewritten to the file on GitHub; links between docs pages stay as they are and VitePress's dead-link check fails the build on a broken one.
4. **TypeScript and pnpm**: the config is TypeScript, type-checked by `tsc` (strict) before every build. pnpm 12.28.0 installs from `pnpm-lock.yaml` (integrity hashes); `packageManager` pins pnpm by SHA-512.
5. **Build only**: CI job `docs-site` runs `pnpm install --frozen-lockfile` and `pnpm run docs:build` on every push. Nothing is published. GitHub Pages is a later decision, taken only when the repo goes public.

## Dependencies (ADR-009)

- Exact versions in `package.json`; every indirect package pinned with its hash in `pnpm-lock.yaml`.
- `pnpm-workspace.yaml` sets `minimumReleaseAge` to 3 days for every package, indirect ones too, the same age rule as Renovate. pnpm 12.29.0 was 2 days old on this date, so 12.28.0 is pinned.
- Install scripts are off by default in pnpm; esbuild's is denied explicitly (it only checks its binary; the build works without it).
- Renovate's `npm` manager is enabled, so the packages and the lockfile join the weekly PR; `setup-node`'s `node-version` comes with the github-actions manager.
- The software inventory lists pnpm, VitePress, TypeScript, @types/node and node.

## Licenses

All 129 installed packages use permissive licenses (`pnpm licenses list`, 2026-12-12): MIT 121, Apache-2.0 2 (TypeScript), ISC 2, BSD-3-Clause 2, BSD-2-Clause 1, CC0-1.0 1. None reaches the repo: they are build tools, and the built site holds only the repo's own MIT content plus VitePress's MIT theme code.

## Consequences

- One more toolchain (Node, pnpm) on the admin PCs, needed only to preview the site; the pre-push gate does not build it, CI does.
- A doc page cannot use Vue components or raw HTML. Diagrams stay D2 source with a committed SVG, shown as an image.
- Repo-file links open on GitHub, which needs a GitHub login while the repo is private. Update 2026-12-22 (E-219): the repo is public, so they open without a login.
- The site's logo (`scripts/gen-logo.py`) and dark aqua palette also brand the Authelia login page (logo, favicon, `theme: dark`; Authelia offers no custom colours) and the Gatus status page (logo and favicon served by Authelia, custom CSS that leaves the status colours alone), added in round part 67.
