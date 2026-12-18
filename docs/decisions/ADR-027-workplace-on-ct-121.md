# ADR-027: CT 121 as the daily workplace, for development and administration

- Status: proposed (round part 73, 2026-12-19, docs only, E-209); built in one later round (B-108)
- Date: 2026-12-19
- Related: ADR-026, ADR-002, ADR-005, R-028, R-038, R-039, R-060, R-064, R-065, R-066, B-10, B-58, B-108, CIS 4.4, 5.4, 6.5, 12.2, 13.4

## Context

- The owner wants a browser tab to CT 121 to be the only daily workplace. Development (edits, lint, render tests, commits) and administration (real playbooks, `tofu apply`, pve sudo, state commits) would both happen there, with no terminal open on either admin PC.
- CT 121 today (ADR-026) is empty on purpose: user `claude` has no sudo, no repo, no key and no vault, and its egress reaches only Anthropic. R-060 is low only because a stolen session reaches nothing.
- On the admin PCs the agent runs as the owner, and only the guard hook keeps it away from the owner's keys (R-028).
- GitHub Free has no branch protection or rulesets for this private repo. Checked read-only 2026-12-19: `branches/main/protection` and `rulesets` both answer 403 "Upgrade to GitHub Pro or make this repository public" (same limit as R-039; E-209).
- Authelia 4.39.28 is deployed, with one session cookie for `ixphat.xyz` (5 min idle, 1 h maximum, remember-me off, SameSite strict). It has TOTP and WebAuthn as second factors.

## Decision

One line of reason each.

| # | Decision | Reason |
|---|---|---|
| 1 | Development and administration move together, built in one round (B-108). Order: user `claude` first, then user `phat`. `admin.ixphat.xyz` goes live only after the owner has registered two passkeys (#5) | A half-built admin path would be a shell with keys behind the weaker login |
| 2 | Two users and two sites. `claude` (term.ixphat.xyz) runs Claude Code: edits, lint, render tests, commits and pushes after the owner's OK; it never holds an SSH key, vault password or rbw. `phat` (admin.ixphat.xyz, its own ttyd on another port) is the owner's shell: rbw unlocked per command then locked, real playbooks, `tofu apply`, state commits. Both homes 0700. `phat`'s shell start files (`.bashrc`, `.profile`, `.bash_profile`) and the tools it runs (rbw, ansible, tofu) are root-owned, and its PATH has no folder it can write | The agent cannot read the owner's secrets even by mistake, which is stronger than R-028 on the PCs today; a stolen `admin` session cannot plant a wrapper that catches the rbw master at the next unlock |
| 3 | Rejected: one site with `su` to the owner inside the shared tmux | The agent's session would share the terminal and could see the owner's keystrokes and output |
| 4 | `claude` pushes straight to `main`, as the agent does on the PCs today, and only after the owner's OK. `/etc/claude-code/managed-settings.json` (root-owned) sets `git push` to ask, so Claude Code cannot push without the owner's click; a stolen shell is not stopped by it. GitHub has no branch protection here (Context) | Owner decision; same flow as today, no fork or pull-request step; managed settings outrank the user's |
| 5 | GitHub token for `claude`: fine-grained PAT for this repo only, with Contents read/write, Metadata read and Actions read (`gh run` for CI). It has no Workflows permission and expires after 90 days. The owner copies it from Vaultwarden into a 0600 file in `claude`'s home, never on a command line; rotation in a runbook | Least privilege: without Workflows the token cannot edit `.github/workflows/`, so those changes are pushed by `phat`; changes to what the workflows run (scripts, policies, tests) are caught by the owner's commit check (#6, R-064) |
| 6 | Before every real host run, `phat` runs `git fetch && git merge-base --is-ancestor <last-approved-sha> origin/main && git log --format='%h %ad %s' --date=iso <last-approved-sha>..origin/main` and checks each commit listed against the ones OK'd in chat (to be added to the `playbook-run` skill in the build round) | A stolen `term` session can push to `main` (R-064); this catches it, and a rewritten history too, before any host runs the code |
| 7 | Tailscale on CT 121 in kernel mode (`/dev/net/tun` passed to the unprivileged CT), own tag `tag:terminal`, `--accept-routes=false`, `--accept-dns=false`. The tailnet policy grants `tag:terminal` only pve's 22, 443 and 8006, as the PCs have today. nft allows `oifname tailscale0` only for uid `phat`. tailscaled's own traffic (control plane, DERP, peers) is matched by the fwmark tailscaled sets on its sockets (`meta mark & 0xff0000 == 0x80000`; setting a mark needs CAP_NET_ADMIN, which `claude` lacks), tested in the build round. DNS stays on AdGuard; `phat` reaches pve by its fixed tailnet IP through a managed `/etc/hosts` entry | Kernel mode gives a real interface, so nft can filter by uid; in userspace mode (CT 113) all tailnet traffic leaves as root through a proxy, so no per-uid limit is possible. pve stays "admin only via the tailnet" (B-10), with no new LAN input rule on pve |
| 8 | Guests are reached over the LAN, not through CT 113's subnet route: each guest gets one input rule, SSH from .21, next to .13; this amends B-58. Only uid `phat` may send to port 22. A LAN device could take .21 while CT 121 is down (R-027); it would still need the owner's SSH key | With subnet routes, Linux Tailscale puts the LAN into its own routing table ahead of the main one, so replies to Caddy (.15) would leave by `tailscale0` and break ttyd |
| 9 | `/dev/net/tun` passthrough as code: `dev0` in `terraform/terminal.tf` if the bpg provider and the `tofu@pve` token may set it, else a `pct set 121 -dev0 /dev/net/tun` task in host.yml (root) together with `ignore_changes` for the device in `terminal.tf`, and a plan that shows no change. Checked in the build round | Device passthrough may need `root@pam`; either way it stays in the repo and tofu and host.yml do not fight over it |
| 10 | `admin.ixphat.xyz`: password plus a WebAuthn passkey with `user_verification: required`. Two platform passkeys, the owner's phone and Windows Hello on the ExpertBook, each the other's backup; no hardware keys. The Fedora PC has no platform authenticator and signs in with the phone over hybrid (Bluetooth) | The owner is not buying keys; two passkeys on two devices remove the single point of loss |
| 11 | Authelia cannot require WebAuthn for one site only: an access-control rule asks for `two_factor`, not for a method. Closest option: after the two passkeys are registered, turn TOTP off (`totp.disable: true`), so every site needs password plus passkey | Passkey login alone counts as one factor; making it count as two is `experimental_enable_passkey_uv_two_factors`, which Authelia says is unsupported and will be removed ([WebAuthn config](https://www.authelia.com/configuration/second-factor/webauthn/), read 2026-12-19). Not adopted |
| 12 | `admin.ixphat.xyz` cannot get its own session settings: Authelia allows several cookie domains only if none is a subdomain of another, so `admin.ixphat.xyz` cannot sit beside `ixphat.xyz` ([4.38 release notes](https://www.authelia.com/blog/4.38-release-notes/), [session config](https://www.authelia.com/configuration/session/introduction/), read 2026-12-19). Closest option: keep the shared session, which is already stricter than the 15 min asked for (5 min idle, 1 h maximum, remember-me off), and set Caddy `stream_timeout 15m` on `admin`, so an admin shell lives at most ~1 h 15 min after the last login | A separate registrable domain for admin would cost a domain and a second Authelia cookie for one site; not worth it |
| 13 | Egress per uid. `claude`: Anthropic (as now) and GitHub. `phat`: GitHub, Vaultwarden (via Caddy .15:443), the tailnet (`tailscale0`) and LAN SSH to the guests. GitHub is a named set refreshed by a timer from GitHub's published meta ranges (`git`, `web`, `api`); it is replaced atomically and kept as it was if the fetch fails. No HTTPS proxy | GitHub's addresses change; a proxy would be one more service to run and patch for one host. Known limit: release assets, raw files and Actions logs come from CDN hosts outside those ranges, so `gh run view --log` may fail; tested in the build round |
| 14 | Tool downloads (tool bumps, the controller-side downloads of roles) run only with `-e terminal_egress_open=true`, like the Alloy key in ADR-026 #17 | Keeps npm, PyPI, the tofu registry and the Go proxy out of the standing allow-list |
| 15 | Tools as code, pinned and hash-checked: git, gh, ansible-core and its collections, ansible-lint, tofu, shellcheck, gitleaks, conftest, checkov, d2, Node and pnpm, at the versions CI pins | Same versions as CI, so a check that passes on CT 121 passes in CI |
| 16 | Resize CT 121 to 4 GB RAM and a 20 GB disk in the build round | checkov and Node need the memory; pve's minimum available memory over 7 days was 7.7 GiB (E-208) |
| 17 | CT 121 becomes a third admin PC under ADR-002: its own SSH key (in rbw), PVE token and rbw item names, used only by `phat` | One credential set per workplace, revoked on its own |
| 18 | Break-glass: keep both admin PCs with their own keys (ExpertBook portable, Fedora PC at home next to pve); retire neither. Alternate the quarterly break-glass test between them | CT 121, Caddy or Authelia down means no browser access; each PC covers a different place |

## Last resort

When the lab itself is down, Vaultwarden (VM 120) is down too, so the credentials have to exist outside it.

- **pve local console** at home, and the pve GUI through its own tailnet node: [incident response, CT 113 down](../incident-response.md#ct-113-subnet-router-down).
- **Paper key sheet**: Vaultwarden master password, homelab secrets, recovery codes and the restic/B2 passwords, tested quarterly: [secrets recovery test](../policies/backup-policy.md#secrets-recovery-test).
- **Vaultwarden off the lab**: its nightly backup already sits on both PCs (Syncthing, [backup policy](../policies/backup-policy.md)) and on the monthly USB inside restic ([USB offline copy](../policies/backup-policy.md#usb-offline-copy-refresh-monthly-adr-013)); rbw on each PC keeps an encrypted copy of the `ops` items. Reading the main account needs that backup in a Vaultwarden instance.
- **Gap**: starting Vaultwarden from the backup on a PC (pinned image, Docker) without the lab has never been tested. The build round tests it once (B-108).
- No secret and no storage place is written in the repo.

## Consequences

- A stolen `term` session can push to `main` (R-064). A stolen `admin` session holds the shell that runs playbooks, so R-060 rises for `admin`; it is limited by passkey-only second factor, rbw locked by default (the master password is still needed) and the 15 min websocket cap.
- Two more allow-lists can drift: GitHub's meta ranges and the per-uid rules (R-065).
- B-58 (guests accept SSH only from CT 113) gains a second source, .21.
- term.ixphat.xyz becomes the single daily way in (R-066); the two PCs and the last-resort kit cover it.
- CLAUDE.md's admin-PC section and the `playbook-run` skill change in the build round (CT 121 as a third workplace).

## Rollback

Nothing is built in this round. After the build round: remove `admin` from `caddy_proxies`; remove user `phat`, its token and its rbw items from CT 121; remove `tag:terminal` from the tailnet policy and the device from Tailscale; revoke the GitHub PAT; remove the guest input rules for .21. CT 121 is back to ADR-026.
