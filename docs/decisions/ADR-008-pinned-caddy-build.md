# ADR-008: Caddy with the Cloudflare plugin, built in CI from pinned modules

- Status: accepted and rolled out to CT 115 on 2026-11-27 (E-141); proposed 2026-11-21 (history below)
- Date: 2026-11-21
- Related: R-004, B-12, R-031 (Gatus, same pattern), CIS 2.1, 2.2, 16.x

## Context

- CT 115 runs a Caddy binary with `github.com/caddy-dns/cloudflare`, needed for the wildcard cert by DNS-01. Today `roles/caddy` gets it with `caddy add-package` (install) and `caddy upgrade` (update.yml). Both download a build made on demand by caddyserver.com's build service. It has no checksum or signature, and the version is whatever is newest at run time (R-004, L2 × I5 = 10, the highest residual score in the register).
- This binary terminates TLS for every site, Vaultwarden included, and holds the Cloudflare DNS token.
- Gatus already runs the "build from source, pin the SHA-256, Ansible refuses any other binary" pattern (R-031, `scripts/build-gatus.sh`).

## Decision

1. **Source in the repo**: `caddy/main.go` (the same 10-line main that xcaddy generates), `caddy/go.mod` with the two direct pins (Caddy v2.11.9, caddy-dns/cloudflare v0.2.4), and `caddy/go.sum`, which pins every module by hash.
2. **No xcaddy.** xcaddy writes the same main.go and go.mod, then runs `go get`, so the full dependency set is fixed only at build time. With go.mod/go.sum committed, `go build -mod=readonly` checks every module against go.sum and sum.golang.org and cannot change any version. That pin is stronger, and it drops one tool from the trust chain. xcaddy stays useful once per bump, to see what it would pick.
3. **Build**: `scripts/build-caddy.sh`, the same flags as Gatus (`CGO_ENABLED=0 -trimpath -ldflags='-s -w -buildid='`, `GOTOOLCHAIN=local`) plus `-buildvcs=false`, so a repo commit does not change the hash. It uses Go `caddy_go_version`, checked against go.dev's SHA-256. Outputs: `build/caddy`, its SHA-256, and `build/caddy.modules.txt` (`go version -m`: every module with its version and h1 hash; the SBOM).
4. **CI** (`caddy-build` job): runs the same script on a clean GitHub runner, compares the SHA-256 with `caddy_sha256` and uploads the binary + module list as an artifact (30 days). That gives B-12's rebuild-and-compare for Caddy. The compare starts **report-only** (`continue-on-error`: a mismatch shows as a failed step, main stays green). Once two CI runs on GitHub runners give the same hash as `caddy_sha256`, a one-line follow-up commit removes `continue-on-error`, so a mismatch fails CI.
5. **Ansible** (`roles/caddy/tasks/pinned.yml`, only when `caddy_pinned_build: true`): checks that `build/caddy` on the controller has `caddy_sha256`, copies it to `/usr/bin/caddy.custom` (the existing alternatives slot) and restarts Caddy. With the flag on, `add-package` and `caddy upgrade` are skipped. The apt package, dpkg-divert and alternatives stay as they are, so rollback = flag off + `caddy add-package` as before, or `update-alternatives` to `caddy.default` (no DNS plugin: certs keep working until renewal). Since 2026-12-24 the local file is needed only when the host does not have the pinned build yet (ADR-027 A13).
6. **Update**: bump in `caddy/go.mod`, `go mod tidy`, run `scripts/build-caddy.sh`, put the hash in `caddy_sha256`, push, and check that CI got the same hash. Then `update.yml --limit caddy`.

## Reproducibility

- 2026-11-21, ExpertBook (WSL), go1.27.4: two builds with empty, separate build caches gave the same SHA-256 `b3d20b74c6dd551e742e3a69c982a29ced325e38cfa8306c9e0c621b0c444607`. It is pinned in `caddy_sha256`.
- CI on a GitHub runner: the `caddy-build` job compares its hash with this pin. If CI matches, the build is reproducible across machines. If it does not, both hashes are reported to the owner and nothing is re-pinned without the owner's OK; the fallback is "CI-built + checksum pinned" (pin = CI's hash, binary from the CI artifact, local build only a cross-check). CI results go in the evidence log.
- Update 2026-11-21: three GitHub runner builds (runs 44868367411, 44868991418, 44869318226) gave the same SHA-256 as `caddy_sha256` (E-090), so the build is reproducible across machines and the compare now gates: `continue-on-error` removed, a mismatch fails CI
- Update 2026-12-13 (B-103): the job still builds and compares on every run, but uploads the `caddy` artifact only on a manual run (`workflow_dispatch`), kept 1 day; per-push artifacts had filled the account's Actions storage. "The CI artifact" above means the artifact of such a manual run

## Rollout (owner, next on-site session after Thu 2026-11-26)

~~Same session: **B-34** (strip query values from the Caddy access log) also changes CT 115; deploy it in this window under the same `pre-adr008` snapshot, after step 5 passes, then repeat step 5.~~ Update 2026-11-23: B-34 was deployed on its own (E-107), so it is no longer part of this rollout; the step 3 check should show no Caddyfile change.

Not while off-site: Caddy fronts every web service, Vaultwarden included, so a failed flip means no rbw sync and no web UIs until it is fixed. pve and SSH stay reachable over the tailnet without Caddy, so the rollback below works from the home LAN or the tailnet.

1. **Before**: CI `caddy-build` green on the commit to deploy. `scripts/build-caddy.sh` locally prints "matches pinned caddy_sha256" (or take the run's `caddy` artifact into `build/` and check `sha256sum build/caddy`).
2. **Snapshot CT 115** (from repo root): `rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "pct snapshot 115 pre-adr008"'; rbw lock`
3. **Check** (from ansible/): `rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit caddy -e caddy_pinned_build=true --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock`. Expected: `Pinned Caddy binary` changed, `Add Cloudflare DNS plugin` skipped, nothing else beyond normal.
4. **Real run**: the same command without `--check --diff`. The role's health check `HTTPS via Caddy works` must pass.
5. **Health checks**:
   - Gatus (status page): every site green within 5 min
   - Each vhost from the admin PC: `for n in pihole vault immich camellia grafana ezb status home auth; do curl -s -o /dev/null -w "%{http_code} $n\n" https://$n.ixphat.xyz/; done`. Every line 200, 302 or 401, none 000/502
   - On CT 115: `caddy version` shows v2.11.9, `caddy list-modules | grep dns.providers.cloudflare` shows the module
   - rbw: `rbw sync` works (the Vaultwarden path)
6. **Rollback** if any check fails: `rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "pct rollback 115 pre-adr008 --start 1"'; rbw lock`, then re-run the step 5 checks. "Flag off + rerun" alone is **not** a rollback: the pinned binary stays in `/usr/bin/caddy.custom`, and with the flag off `add-package` is skipped because the module is already there. After a snapshot rollback, flag off + rerun brings the repo and CT back in line.
7. **After a pass**: `pct delsnapshot 115 pre-adr008`; set `caddy_pinned_build: true` in defaults; update CLAUDE.md's Caddy line ("updated by caddy upgrade" no longer holds) and R-004's rating; add an evidence entry.

## Consequences

- R-004 drops in likelihood once deployed: the binary is built from public, hash-pinned source, the same on two machines, and Ansible won't install anything else. That is rated at deploy time, not now.
- Caddy updates become deliberate pin bumps, like everything else. A Caddy security release then needs a bump within the SLA in [vulnerability-management.md](../policies/vulnerability-management.md).
- CI is about 1–2 min longer, in a parallel job.

## Rollout result (2026-11-27)

- Status before this date: proposed 2026-11-21, code in the repo with `caddy_pinned_build` off, CI building it on every push
- Hash cross-checked the same day from three sources: clean-cache rebuild on the ExpertBook, CI artifact of run 45976763366, and sum.golang.org for the two direct modules (all match `caddy_sha256`; `go mod verify` clean)
- Two safety additions before the run: a `Validate caddy config` handler runs `caddy validate` before every restart, and the binary copy keeps the old one (`backup: true`)
- Steps 1–5 done from the ExpertBook at home, 17:04–17:07: snapshot `pre-adr008`, check run, real run, health checks all passed; rollback not needed (E-141)
- Step 7: `caddy_pinned_build: true` in defaults, CLAUDE.md's Caddy line updated, R-004 rescored with the owner's sign-off, snapshot `pre-adr008` deleted 17:10:49
- Rollback when `Validate caddy config` fails (audit part 12, F-12, E-144): the play stops before the restart and the old process keeps serving, but `/usr/bin/caddy.custom` is already the new binary, so before anything restarts Caddy or reboots CT 115, as root on CT 115 copy the newest `/usr/bin/caddy.custom.*~` (`ls -t`) back over `/usr/bin/caddy.custom` and run the handler's `caddy validate` command; then fix the cause and re-run the role

## Follow-up: first DNS-01 renewal with the pinned binary

- The wildcard cert now expires 2027-02-11, so Caddy renews it with the pinned build about 30 days before. Check the renewal (new cert's notBefore after 2027-01-10, Caddy journal shows a DNS-01 success, no `CertExpiringSoon` alert): first by 2027-01-15. Then B-55
