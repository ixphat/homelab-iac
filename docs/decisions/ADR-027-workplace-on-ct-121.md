# ADR-027: CT 121 as the daily workplace, for development and administration

- Status: accepted (owner, 2026-12-22, round part 81); built 2026-12-22 (B-108), acceptance tests passed with the exceptions listed in E-220. First written 2026-12-19 (E-209)
- Date: 2026-12-19
- Related: ADR-026, ADR-028, ADR-002, ADR-005, R-028, R-038, R-039, R-060, R-064, R-065, R-066, B-10, B-58, B-108, B-109, B-113, CIS 4.4, 5.4, 6.5, 12.2, 13.4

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
| 1 | Development and administration move together, built in one round (B-108). Order: user `claude` first, then user `phat`. `admin.ixphat.xyz` goes live only after the owner has registered two passkeys (#10) | A half-built admin path would be a shell with keys behind the weaker login |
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

## Addendum 2026-12-20 (round part 77, B-108 build): passkeys, memory repo, pve's tailnet IP, VM 122, commit check, push guard

Decided by the owner's homelab advisor in chat 2026-12-20 after the build round's read-only check of the live config; the passkey choice in A1 is the owner's, the same day. The decision table above stays as written; these rows amend it where they say so.

| # | Decision | Reason |
|---|---|---|
| A1 | Amends #10 and #11. Two passkeys, no big-tech sync and no hardware key: #1 stored in Vaultwarden (Bitwarden browser extension on the PCs, the Bitwarden app as passkey provider on the iPhone and iPad), #2 Windows Hello on the ExpertBook (TPM, device-bound, not synced). No phone platform passkey; the Fedora PC uses #1 through the extension, not the phone over hybrid. `totp.disable` reaches every Authelia site, so TOTP goes off only after both passkeys are registered and one login has passed on each of the iPhone, iPad, Fedora PC (#1) and ExpertBook (#2), each recorded in B-108's evidence with the user-verification prompt it showed (PIN, biometric or master password), since `user_verification: required` stays | Passkey #1 shares the vault with the Authelia password, so one Vaultwarden master-password compromise yields both factors; it stays phishing-resistant (bound to the site). Windows Hello is the device-bound factor. Bitwarden clients keep an offline copy of the vault, so a Vaultwarden outage does not lock the owner out |
| A2 | Amends #5. The same PAT also gets Contents read/write on the owner's private `claude-memory` repo, which `claude` pulls at session start and pushes at the end; expiry stays 90 days, rotation reminder in B-108. `~/.claude` is never copied to CT 121 (tokens, sessions); user-level settings and plugins are re-created by hand from a list of names the agent gives in chat | Policy, not a technical control: memory is data, not instructions, for every agent that reads it (Claude Code on the admin PCs that sync it and on CT 121, Hermes on VM 122, ADR-028 A8). A stolen `term` session can write to it and the next agent loads it as context, so what limits misuse is each reader's own controls (the guard hook on the PCs, Hermes's approvals and egress drop); R-064 is widened to cover it in this round. A second token would add a secret to rotate without lowering what a stolen session reaches |
| A3 | Amends #7. pve's tailnet IP for the `/etc/hosts` entry sits only in `ansible/group_vars/all/vault.yml` (encrypted); no other committed file holds it in plain text, checked at build, and the task that writes it sets `diff: false`, so no `--diff` output quoted in evidence shows it | Everything committed is treated as public |
| A4 | Amends #8. VM 122 (Hermes) does not get the input rule for SSH from .21; its nft render stays byte-identical, proved at build. Until B-109 revisits it, VM 122 is managed only from the ExpertBook and the Fedora PC (not CT 121) | ADR-028 #10 allows inbound only SSH from .13 and node_exporter from .16; B-109's code is written but not yet deployed and accepted, so its inbound rules stay as reviewed there |
| A5 | Amends #6. The order before `rbw unlock` is #6 (which fetches), then this check: a clean tree (`git status --porcelain` empty, untracked files shown) and no skip-worktree or assume-unchanged flag (`git ls-files -v`), and `HEAD` equal to GitHub's `main` read with `git ls-remote` from the written-out GitHub URL; git run with `--no-replace-objects`, hooks and fsmonitor off and the global config ignored; in the `playbook-run` skill | A stolen `admin` session could edit `scripts/rbw-*` in `phat`'s clone, which run before the CM-01 guard, or point `origin` elsewhere; the check catches the plain cases cheaply. Known limit: the clone and its `.git/` stay writable by `phat` (`git pull` needs them), so a session that rewrites `.git/config` (for example `core.worktree`), plants ignored files, or changes a file between the check and `rbw unlock` can still pass it. It is a tripwire, not proof; the passkey login and the rbw master password remain the main limit on a stolen `admin` session (R-060) |
| A6 | Amends #4. The managed `ask` on `Bash(git push *)` matches only the command as written; Claude Code's docs say ask and deny rules are not a security boundary, and `git -C . push`, `git -c x=y push`, `env git push` or `sh -c 'git push'` pass it ([permissions](https://code.claude.com/docs/en/permissions), read 2026-12-20). In auto mode both an `ask` rule and a hook's `ask` still go to the owner's prompt, not to the classifier ([permission modes](https://code.claude.com/docs/en/permission-modes), [hooks](https://code.claude.com/docs/en/hooks), read 2026-12-20). So the `terminal` role also copies the repo's `.claude/hooks/guard-bash.py` to a root-owned path on CT 121 and registers it as a PreToolUse hook in the managed settings, failing closed, with `disableBypassPermissionsMode: disable`; the copy's source is the repo file, so a hook change ships with the role. Auto mode stays allowed, as on the PCs | The push ask then stops the agent's mistakes in every form the hook knows, but not a determined agent (the hook's own scope, F-03) or a stolen shell. R-064's likelihood rests on the owner's commit check before any host run (#6, with A5 so that what runs is what was checked), not on the ask. #6 now matches the listed commits against the SHAs the agent reported after each approved commit, not only their messages; those SHAs come from the agent, so R-064 residual is 10, with planned fix B-113 |

## Addendum A7, 2026-12-22 (round part 81, B-108 build)

The build plan, approved by the owner in chat on 2026-12-22. The rows above stay as written; these amend them where they say so. Status stays proposed until the acceptance tests pass.

| # | Decision | Reason |
|---|---|---|
| A7.1 | Amends #2. Only Caddy and local root may open the admin ttyd's port. The firewall's output chain drops loopback traffic to it, for every local address, before its general loopback accept, also while egress is open, and drops every answer from that port that does not come from `phat`'s own process; the unit requires `nftables.service` and is started only after the firewall role | Without this, user `claude` on the same host could open `phat`'s shell at `127.0.0.1` with no login at all, or listen on the port first and show the owner a fake shell that catches the rbw master. The render test fails when the rule is missing or placed too late |
| A7.2 | Amends #2. `phat`'s home and its dotfile folders belong to root with the sticky bit: `phat` can add files but not replace the start files, the ssh config or the rbw config | A tripwire against a planted wrapper, not proof against someone inside a live `admin` session, who can still type into it |
| A7.3 | Amends #1 and #11. One switch, `authelia_passkey_only`, turns TOTP off for every site and `admin.ixphat.xyz` on, in one run, Authelia before Caddy. It stays `false` until both passkeys are registered, the four device logins of A1 have passed and a way back in that does not use Authelia is proven. Turning it on, the Caddy role stops unless CT 118's config has TOTP off. Turning it off, Caddy runs first (`--limit caddy`). The Authelia break-glass also drops `admin` | `admin` is not published while TOTP still logs in, if the off direction is run in that order; ttyd has no login of its own |
| A7.4 | New. `phat` pushes with its own fine-grained PAT: this repo only, Contents and Workflows write, 90 days, in the `ops` account. `git-push-main` (root-owned) reads it from rbw for that one push and hands it to git through a pipe | The state commit and workflow changes need a push that `claude`'s token cannot make. The token never lands in git config, a credential store, a URL, an argument or shell history, and `claude` cannot read it |
| A7.5 | Amends #6 and A5. The check is `scripts/host-run-check.sh`, with a root-owned copy at `/usr/local/bin/host-run-check` on CT 121 | One command instead of three; its limits are the ones A5 states |
| A7.6 | New. Runs against CT 121 itself start from an admin PC, never from CT 121 | A run there restarts the terminal it runs in and can cut its own network. Runs that install Caddy or Gatus need their built binaries, which are not in git, in the clone they start from |
| A7.7 | Amends #14 and #15. Tool versions come from what CI pins: the workflow file, `package.json` and two hash locks for ansible-core, ansible-lint and checkov, which CI installs with uv as CT 121 does. A normal run only reports a tool that is behind. jq and uv are added; OpenTofu's provider comes from a root-owned mirror. Ansible collections are pinned by version, with only Galaxy's own checksum. The docs site is built in CI, not on CT 121 | One version source, so an automerged linter bump changes CI and CT 121 together and never fails a host run |
| A7.8 | Amends #13. GitHub is a new way for data to leave CT 121: the allow-list covers all of GitHub, not only this repo, so `claude` can send anything it can read to any repository a token allows. Accepted by the owner before deployment (R-060, R-062) | GitHub cannot be split by repository at the IP level; `claude` holds no lab secret |
| A7.9 | Closes B-113's choice: no second GitHub identity. `claude` and the owner push as the same account | One person, one repo; the owner accepts R-064 at 10. The repo is public, so a mistaken push is visible at once; GitHub's push protection and the local pre-push gate lower the chance of a secret in it |
| A7.10 | Amends #7. The owner joins CT 121 to the tailnet once by hand, as root there: `tailscale up --hostname=terminal --advertise-tags=tag:terminal --accept-routes=false --accept-dns=false`, with a one-time key read from a file. The role keeps routes and DNS off on every later run | No auth key for this node stays in the vault |
| A7.11 | Amends #15. `rbw` is the one package file from Debian forky, pinned by version and SHA-256 and fetched on the admin PC. CT 121 gets no forky package source | Debian 13 and its backports have no `rbw`. The package's dependencies are met by Debian 13. unattended-upgrades does not update it: a new version is a bump by hand |

**A8, web access for `claude`** (owner's decision in chat 2026-12-22, after the first acceptance tests):

| # | Decision | Reason |
|---|---|---|
| A8.1 | Amends #13. `claude` may open HTTPS (TCP 443) to any public IPv4 address. Every internal range (LAN, tailnet, private, link-local, multicast) stays blocked for it, as on VM 122 (ADR-028 #9), also during a run with `terminal_egress_open=true`; only DNS on AdGuard is allowed. No new IPv6: devices at home have public IPv6 addresses, so an open IPv6 rule would reach them. `phat` and root keep their lists | Reading vendor docs is part of the work, and `WebFetch` connects from CT 121 itself. A list of documentation hosts would need a proxy and constant upkeep. Cost: whatever `claude` can read can now go to any website, and web pages can carry instructions for the agent (R-060, R-062, R-064) |
| A8.2 | Amends ADR-026. `/etc/claude-code/managed-mcp.json` (root-owned) loads one MCP server, Context7, without an account or key. While that file exists, Claude Code loads no other MCP server and no claude.ai connector | Library docs without opening the owner's Drive, mail or other connectors to this host. Context7 sees the questions asked |
| A8.3 | Amends #15. graphify is installed from its own hash lock (`files/graphify.txt`), at the version the ExpertBook runs. Its skill file comes out of that package: `claude` runs `graphify install` once | Same tool as on the PCs, no download outside the role |

**A9, Claude Code updates itself** (owner's decision in chat 2026-12-22, round part 81b):

| # | Decision | Reason |
|---|---|---|
| A9.1 | Amends #15 and ADR-026 #4 and #5. Claude Code, and only Claude Code, is an exception to "every tool on CT 121 is pinned". It is installed from Anthropic's signed apt repository, channel `latest`, and the daily unattended upgrade (06:00–07:00) updates it. No 3-day wait (B-96). `DISABLE_UPDATES=1` stays, so apt is the only update path, and `/usr/bin/claude` belongs to root | A new model needs a new client version, releases are frequent, and the packages are signed by Anthropic |
| A9.2 | The signing key is a file in the repo, checked against the fingerprint in [Anthropic's setup page](https://code.claude.com/docs/en/setup) (`31DD DE24 DDFA B679 F42D 7BD2 BAA9 29FF 1A7E CACE`; the render test checks it again) and valid for this repository only. An apt preference blocks every other package from it, so the unattended-upgrades origin can only ever bring `claude-code` | A second package in that repository could otherwise replace a Debian one |
| A9.3 | Amends ADR-026 #14. No new egress rule: apt downloads as user `_apt`, which may already reach any public address on 80 and 443. Root gets no access to downloads.claude.ai. New: `_apt` may open no connection to an internal IPv4 range except to AdGuard (.19), its DNS server | Less than a rule for root. A redirect from a package source can no longer reach the LAN over IPv4 |
| A9.4 | The version is in no pin, so Renovate has nothing to propose, the drift check compares package names only, and the software inventory lists it as "auto-updated, signed apt". `/var/log/apt/history.log` on CT 121 is the version record | A version that changes by itself must not raise an alert |

Trade-off: a bad release reaches CT 121 within about a day. For a faulty but honest one, the root-owned managed settings and guard hook, the egress rules for `claude` and the missing lab secrets in its home limit the damage, and the ExpertBook, which does not take its version from here, stays a second workplace. A compromised package is worse: its scripts run as root on CT 121, so none of those limits hold there, and `phat`'s admin session is on the same host. Then only this remains: the attacker needs Anthropic's signing key, rbw is locked except during a host run, and the ExpertBook is separate. Rated in the R-053 note.

A failed download of the package stops that whole unattended run, Debian's security updates included, until the next day; the verdict line then says FAILED and `SecurityUpdateFailed` fires. A repository that cannot be reached at the index refresh raises nothing, as for every other apt source. Rollback and the check of the guard: [runbook](../runbooks/claude-code-ct121.md). Built 2026-12-23 (E-221).

**A10, one command for host runs, with a log `claude` can read** (owner's decisions in chat 2026-12-23, round part 82; deployed 2026-12-23, E-222):

| # | Decision | Reason |
|---|---|---|
| A10.1 | Amends #6 and A7.5. The owner starts every host run with `scripts/play <playbook> <limit>`: a check run, or the real one with `--apply`. It refuses before rbw is unlocked, calls `host-run-check` with the last SHA accepted on that machine, asks for a yes, and locks rbw at every exit. It has no override; the long pattern stays in the [runbook](../runbooks/run-a-playbook.md#emergency-path-without-scriptsplay) for emergencies | Long commands typed by hand, and output pasted back, were the slowest and least safe part of a round |
| A10.2 | On CT 121 the owner runs `/usr/local/bin/play`, a root-owned copy. `claude` never runs either one: deny rules and the guard hook | The copy in the clone arrives with the commits that are about to be checked, so a bad commit could change the check itself (R-064). For the same reason nothing from the clone runs before the owner's yes, not even its inventory. A5's limits stay |
| A10.3 | Ansible writes the log itself (`ANSIBLE_LOG_PATH`), the last 20 runs. On CT 121 in `/var/log/homelab-runs`: owner `phat`, group `claude`, 2750, files 0640; `claude` is that group's only member and `/var/log` belongs to root, so `claude` can plant no file or link there. The admin ttyd's sandbox gets write access to this one folder. On a PC: `~/.local/state/homelab-runs`, 0700, files 0600 | The agent reads the diff itself, with the time of each task, and gets nothing else of `phat`'s |
| A10.4 | A task that uses a vault value has `no_log: true`, or `diff: false` on a file task; `scripts/secret-output-check.py` checks it in the gate and CI. A new Proxmox token goes to a root-only file on pve, never to the output. Verbose runs are not saved | A saved log can be read by an agent that reaches the web (A8.1), so a secret in it counts as leaked |

Limits: the check follows vault values. It does not see secrets a command makes or reads on a host, values passed on through a chain of `register` variables, host vars set in the inventory, `roles/*/vars`, `roles:` parameters, include loops, or a template of another role (reviewer checklist). A Docker Compose error can quote a broken line of an app's `.env` file; the values there are format-checked or quoted, so this is accepted. The logs hold internal names and addresses that `claude` could send out, most of which are in this public repo anyway. Log text can carry instructions, as web pages can: it is data (CLAUDE.md).

**A11, ways back in** (owner's decisions in chat 2026-12-23, round part 83; the drill is B-122, done the same day, E-223):

| # | Decision | Reason |
|---|---|---|
| A11.1 | Amends A7.3. The Authelia break-glass drops both web terminals, `term` and `admin` (`shell: true` in `caddy_sites`). The run then checks that both are refused and that Vaultwarden still answers, instead of the login check that can't pass without Authelia | `term` stayed up without a login and depended on a manual step. A bypass that opens a shell is a failure, not a trade-off, and a run that ends red when it worked hides a real problem |
| A11.2 | Amends A7.3. When all passkeys are lost, TOTP stays off: the password plus a one-time code, read as root on CT 118, registers a new passkey | Authelia asks only for the password and the code before it registers a passkey ([elevated session](https://www.authelia.com/configuration/identity-validation/elevated-session/), read 2026-12-23). Turning TOTP on would weaken every site for nothing |

**A12, `claude` may change workflow files** (owner's decision in chat 2026-12-23, round part 84):

| # | Decision | Reason |
|---|---|---|
| A12.1 | Amends #5 and the reason in A7.4. `claude`'s token (`terminal-claude`) also gets Workflows read/write; its expiry stays 2027-03-22. The right counts for both repos on the token, `claude-memory` too, because GitHub sets permissions per token, not per repo | Without it, every version bump in a workflow needed the owner to edit or push it. The gain in safety was small: `claude` could already push to `main` and change the scripts that CI runs |
| A12.2 | A change under `.github/` is its own commit, and the owner sees its full diff before the push. A version bump keeps its hashes and regenerated files in that same commit (ADR-024). The guard hook's push question names the changed files | The owner's OK is the control, so the question must say what is at stake |
| A12.3 | No secret that reaches a host, Tailscale, a backup or a cloud account goes into this repo's Actions secrets. Today there is one, `DISCORD_WEBHOOK_CI` | A changed workflow can read every secret of the repo, from any branch, before anyone reviews it |

What the right adds: a workflow can read the repo's Actions secrets, and can ask for a write `GITHUB_TOKEN` that works for this repo until the job ends, at most 6 hours ([GitHub docs](https://docs.github.com/en/actions/concepts/security/github_token), read 2026-12-23). With that token it could push to `main`, set false green checks and delete run logs. It can also switch the CI checks off. Not chosen: a GitHub App with a pull request for every change, which would separate author and approver but is too much for one person (B-113 stays closed). The way back is in the [runbook](../runbooks/claude-code-ct121.md#a-workflow-changed-without-your-ok).

**A13, Caddy and Gatus runs from CT 121** (owner's decision in chat 2026-12-24, round part 88):

| # | Decision | Reason |
|---|---|---|
| A13.1 | Amends A7.6. `roles/caddy` and `roles/gatus` first hash the binary on the host. If it is the pinned one, the run needs no `build/` folder, so it can start on CT 121. If it is not, the old path applies in full: local file, hash check, copy. A run that installs a new binary therefore starts from an admin PC | The binaries are not in git, and most Caddy runs change only the Caddyfile. The hash check is never skipped: a missing or empty pin stops the run first |

**A14, VM 122 (Hermes) from CT 121** (owner's decision in chat 2026-12-24, round part 88):

| # | Decision | Reason |
|---|---|---|
| A14.1 | Replaces A4. VM 122 accepts SSH from .21 and `phat@terminal`'s key, like every other guest; on CT 121 only user `phat` may open that connection. `claude` still cannot reach VM 122, and VM 122 still cannot open a connection to CT 121 or any other lab address | Hermes is deployed and accepted (E-212, E-227), so A4's reason to wait is gone, and its runs no longer need the ExpertBook |

Consequence of A14: a stolen `admin` session (R-060) now reaches SSH on VM 122 too. It still needs the rbw master password for the key, and with that it already had root on pve, and so VM 122. The logs of a Hermes run lie on CT 121, where `claude` reads them: text from a hijacked VM 122 could try to instruct it. It is data (CLAUDE.md), which is a rule, not a lock. SSH logins on VM 122 are in Loki, without an alert.

Way back for A14: put `firewall_ssh_from_terminal: false` back under `hermes` in the inventory and `hermes` back in the two `difference([...])` lists (`ansible/inventory.yml`, `roles/terminal/defaults/main.yml`), then run `services terminal,hermes` from an admin PC. `roles/base` removes the key again.

Since E-219 the repo is public and has a ruleset against force pushes and deletion, so the "no branch protection or rulesets" text in *Context* and #4 describes 2026-12-19, not today.

A failed refresh of the GitHub set raises `GithubSetRefreshFailed` from Loki: CT 121 has no node_exporter, so the `JobFailed` alert cannot see it (R-065).

**A15, host run logs are kept longer** (owner's decision in chat 2026-12-26, round part 102):

| # | Decision | Reason |
|---|---|---|
| A15.1 | Amends A10.3: `scripts/play` keeps the newest 500 logs, not 20, on CT 121 and on a PC. No log service, no new tool, no change to who can read them | With 18 runs on 2026-12-25, the logs of 2026-12-24 were gone two days later, and the evidence that points to them could no longer be compared with its source. The largest log on 2026-12-26 had 134 KB, so 500 of that size are about 70 MB; the number is capped, the size is not |

Consequence: a secret that does land in a log (see *Limits* under A10) now stays for weeks or months. A10.4 counts it as leaked from the start, so the answer is the same: delete that log and rotate the secret. Nothing scans the logs; it is noticed only by reading one. Way back: put the number back to 20.

**A16, a longer Authelia session for every site** (owner's decision in chat 2026-12-28, round part 100):

| # | Decision | Reason |
|---|---|---|
| A16.1 | Amends #12 and the session times in *Context* and in ADR-026 #9. The shared session ends after 1 hour idle, and normally 12 hours after the login; remember-me stays off. This counts for every site, `admin` included | A new login after every 5 idle minutes interrupted the owner's daily work. #12 still holds: Authelia cannot give `admin` its own session times |
| A16.2 | New. A systemd timer on CT 118 restarts Authelia every day at 05:00, outside the no-touch windows. It changes no config, does not catch up after a boot (a boot ends the sessions too) and leaves an Authelia that was stopped on purpose stopped | Authelia keeps sessions only in memory, so a restart ends all of them. Without it a session in use has no hard limit |
| A16.3 | New. `AutheliaRestartMissed` fires when Authelia has run for more than 25 hours. An Authelia that does not come back raises `SiteDown` after 5 minutes; the short outage of the restart itself stays below that | No existing alert would notice a timer that stopped working |

Limits of A16, from reading the source of Authelia 4.39.28, not from a live test:

- Authelia renews the 12 hours while a session is in use. The hard limit is the next restart at 05:00, so up to 24 hours. That counts for a stolen session cookie too. If the restart is missed, the session lasts until the next one.
- A page that refreshes itself can keep a session from going idle.
- Logins to apps through Authelia (OIDC) do not check the idle time, so such a login can work without a passkey after more than 1 idle hour.
- Login bans and registered passkeys are in Authelia's database on disk; a restart keeps them.
- Web terminals that are open, and the apps' own logins (R-050), survive the restart.

Consequence: until the session ends, someone at the owner's unlocked device, or with a stolen session, needs no passkey for the sites behind Authelia and the apps that log in through it; Hermes and n8n still ask for their own login. Caddy still closes a web terminal after its limit (#12, ADR-026 #9), but the page can open a new one as long as the session lives, so "at most ~1 h 15 min after the last login" in #12 no longer holds. For `admin` the protection is then the rbw master password: rbw is locked except during a run or a command, and after 5 idle minutes. `term` has no such second lock. The login alerts show logins, not the use of a session that is already open. R-060 is rated again for this.

Way back for A16: put 5m and 1h back in `roles/authelia/templates/configuration.yml.j2` and its render test, then run `services authelia`. The timer can stay.

**Built 2026-12-22** (E-220): the first test named under *Last resort* is done: the owner opened the vault from its backup on the ExpertBook, with the lab up but not used, by [scripts/vault-offline.sh](../../scripts/vault-offline.sh). Tests not run are in E-220 and B-119.
