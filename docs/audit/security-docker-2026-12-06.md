# Security audit: Docker on VM 120 (2026-12-06)

Round part 49 of the [audit method](method.md) (ADR-018): L1 docker-bench-security, L2 review of `roles/docker` and the compose templates against the CIS Docker Benchmark, disprove pass, L3 mapping.

| | |
|---|---|
| Scope | VM 120 Docker: `ansible/roles/docker`, the compose templates of `roles/{vaultwarden,immich,syncthing,ezbookkeeping,homepage}`, and what they depend on (inventory, DOCKER-USER, `software-drift.yml`, `terraform/docker.tf`). Out of scope: the apps' own code and settings, Vaultwarden data, the host OS beyond Docker |
| Layers run | L1 docker-bench-security (owner), CI scanners and the image scan (agent); L2; L3. L4 none |
| Baseline | HEAD `f9b9942` (local; last CI run 47619112943 green on `3d2efe1`); CIS Docker Benchmark 1.6.0 (CIS, June 2023, written for Docker Engine 20.10) as checked by docker-bench-security v1.6.1; VM 120 runs Docker 29.9.3 |
| Method | [method.md](method.md); [rules of engagement](../security/rules-of-engagement.md) signed 2026-12-06 14:04 +07 (see the engagement below) |
| Cost | L1 run 15 s. Disprove pass: one `disprover` subagent for DS-1–DS-15, 73,885 tokens, 39 tool calls, 141 s, 29 files read; a second for DS-16 and DS-4 after the owner's follow-up, 39,238 tokens, 14 tool calls, 63 s, 10 files read; a third on the owner's request to re-rate DS-16 (data access through the shared uid), 33,255 tokens, 7 tool calls, 46 s, 5 files read, severity unchanged. Main agent's review not metered |
| Result | 16 candidates: 8 confirmed (6 Low, 2 Info), 1 unverified, 7 disproved |

Finding IDs are local to this report (`DS-<n>`, Docker; the TLS report of the same round uses `TS-<n>`). CIS IDs below are the benchmark's recommendation numbers; the benchmark's text is CIS's and is paraphrased, never quoted. Check 5.7 (no SSH daemon in containers) was excluded from the L1 run because docker-bench tests it with `docker exec … ps` in every running container, which the owner ruled out (no changes to containers); its intent is covered in L2 by DS-15.

## Findings (confirmed)

| ID | Sev | Position | File:line | Finding | Impact | Fix | CIS / CSF / ISO | Proposal |
|---|---|---|---|---|---|---|---|---|
| DS-1 | Low | P3 or app fault | `roles/immich/templates/compose.yml.j2:32`; `terraform/docker.tf:22-24` | CIS Docker 5.11, 5.12, 5.29: only the two Immich ML containers have a memory limit; no container has a PIDs or CPU limit, on a 12 GiB VM shared by every app | A compromised app or a runaway job can exhaust RAM or PIDs; the OOM killer may then stop Vaultwarden or Postgres. Availability only; SiteDown and Gatus would report it. Partly R-011 | `mem_limit` and `pids_limit` per service, sized from `docker stats` | 4.1 / PR.PS-01 / 8.9 | B-92 |
| DS-2 | Low | P3 | `roles/immich/templates/compose.yml.j2:8,25-35`; `docs/zero-trust-gap-assessment.md:114` | CIS Docker 4.1: both `immich-machine-learning` containers run as root (no `user:`); only `immich-server` runs as the instance uid. The zero-trust assessment states Immich runs as uid 1101/1102, which overstates least privilege | An RCE in the ML service (reachable only through an authenticated upload) gets root in the container; `no-new-privileges` is on daemon-wide. Not covered by B-60 (Vaultwarden only) | `user:` for the ML service if the image allows it; correct the zero-trust row | 5.4 / PR.AA-05 / 8.2 | B-93 |
| DS-16 | Low | P3 + second fault | `roles/immich/templates/compose.yml.j2:37-55`; `roles/alloy/tasks/main.yml:42-46,76-84` | CIS Docker 4.1, found from the DS-4 follow-up: the Immich Postgres and Valkey processes run as a uid that is the VM's `alloy` system user (owner's `docker top`, which names the uid from the VM's user list); no `user:` and no user-namespace remap (DS-5) | A container escape from Postgres or Valkey lands as host `alloy`: it can read the whole unredacted VM 120 journal (container logs included) and kill Alloy (LogsMissing alerts after 1 h). The reverse path does not hold (re-checked by a third disprove run): host `alloy` owns the Postgres data folder `/opt/immich-<inst>/postgres` through the shared uid, but its parent `/opt/immich-<inst>` is created by Ansible as root with mode 0700 (`roles/immich/tasks/instance.yml:34-38`), Valkey has no host bind mount (Docker-managed volume under root-only `/var/lib/docker`), and `alloy` is only in `systemd-journal` (`roles/alloy/tasks/main.yml:45-46`); so it cannot read or write either instance's database. Alloy runs with `ProtectSystem=strict` and holds no secrets on VM 120. Live confirmation, not needed for the rating: `stat -c '%U:%G %a %n'` on `/opt/immich-*`, their `postgres` folders and `/var/lib/docker/volumes`. R-011's "one uid per app" control is what this breaks | Own uid for the Immich database and redis services if the images allow it, or a fixed `alloy` uid outside the images' range | 5.4 / PR.AA-05 / 8.2 | B-93 |
| DS-5 | Low | P3 + second fault | `roles/docker/templates/daemon.json.j2:4-19` | CIS Docker 2.9: no user-namespace remapping, so root in a container is uid 0 on the VM | A container escape (second fault) from a root container (Vaultwarden, B-60; DS-2) is root on VM 120: every app's data. VM-wide compromise is the accepted R-011 scenario | `userns-remap` (changes ownership of every volume) or accept | 4.1 / PR.PS-01 / 8.9 | R-058 |
| DS-6 | Low | P3, P4 | `roles/docker/tasks/main.yml:1-165` | CIS Docker 1.1.3–1.1.18: no auditd and no audit rules for dockerd, containerd, runc, `/etc/docker`, `daemon.json` or the Docker units | A change by a root process that bypasses sudo leaves no record; sudo use reaches Loki through Alloy, and a `daemon.json` change shows in the next Ansible `--check` | auditd with watch rules, or accept | 8.2 / PR.PS-04 / 8.15 | R-058 |
| DS-12 | Low | P4, change management | `ansible/software-drift.yml:22-35`; `roles/immich/tasks/instance.yml:66-68` | CIS Docker 6.1: superseded images stay on the VM (Immich server and ML v3.4.1, an older ezBookkeeping digest), and `ghcr.io/immich-app/immich-cli:latest` is present though no role or doc references it (pulled 2026-11-13 20:31:45 +07, 41 min after the Immich role was first committed, `403fa45`; no container uses it; origin not recorded). Nothing prunes images; the drift check compares running container names only | Unmanaged, unpinned and unscanned images on the host; running one needs Docker (root) access, which could pull any image anyway | Prune after app updates; list images in the drift check; remove or pin `immich-cli` once its origin is known | 2.1 / ID.AM-02 / 5.9 | B-94 |
| DS-7 | Info | P3 | `roles/vaultwarden/templates/compose.yml.j2:2-11`; `roles/immich/templates/compose.yml.j2:5-55`; `roles/syncthing/templates/compose.yml.j2:2-24`; `roles/ezbookkeeping/templates/compose.yml.j2:2-13`; `roles/homepage/templates/compose.yml.j2:2-13` (no `read_only:`) | CIS Docker 5.13: every container's root filesystem is writable | Small: each app's data volume stays writable anyway, so a read-only root FS would not stop persistence. Within R-011 | Hygiene only | 4.1 / PR.PS-01 / 8.9 | R-058 |
| DS-8 | Info | fault | `roles/docker/templates/daemon.json.j2:4-19`; `roles/docker/tasks/main.yml:44-59,78` | CIS Docker 2.15: live restore is off, so a dockerd restart stops every container | Only on an owner-planned restart: Docker packages are held at the pinned versions and dockerd restarts only on a `daemon.json` change | Accept, or `live-restore: true` | 4.1 / PR.PS-01 / 8.9 | R-058 |

CIS IG1 first; CSF 2.0 and ISO 27001 through the CIS links in the [CSF profile](../compliance/nist-csf-2.0-profile.md) and the [SoA](../compliance/iso27001-soa.md). Severity is the disprover's: the Low findings that need P3 or a second fault are rated Low, not Med, because each is a hardening gap whose impact is availability or stays inside the VM-wide compromise R-011 already accepts.

## Unverified

| ID | Claim | Why not confirmed | What would confirm it |
|---|---|---|---|
| DS-9 | With userland-proxy on (CIS Docker 2.16), traffic from the VM itself to published ports does not pass DOCKER-USER | DOCKER-USER filters only `-i eth0` by design (`docker-user.rules.j2:13`), so local or hairpin traffic is never filtered by it whatever the proxy setting; LAN traffic still is. From P3 every app but Homepage has its own login. Live hairpin path needs a host test | A connection from a container to `192.168.1.20:<port>` on VM 120 (owner, L4 under an engagement) |

## Disproved

| ID | Claim | Disproved by |
|---|---|---|
| DS-3 | Homepage and Syncthing run as root (CIS Docker 4.1, empty `Config.User`) | Both images start as root only to drop to the PUID/PGID uid (`roles/homepage/templates/homepage.env.j2:3-4`, uid 1104; `roles/syncthing/templates/compose.yml.j2:9-10`, uid 1102); an empty `Config.User` is expected for this pattern |
| DS-4 | Immich `database` and `redis` run as root (CIS Docker 4.1; no `user:`, `compose.yml.j2:37-55`) | Owner's read-only `sudo docker top` on VM 120: every postgres process and `valkey-server` run as non-root; only `tini`, the init process in the redis container, is root and has no input surface. The uid they use is DS-16 |
| DS-10 | Inter-container traffic on the default bridge is allowed (CIS Docker 2.2) | It applies only to `docker0`; docker-bench 5.30 passed (no container on it) and each compose project has its own network |
| DS-11 | Published ports let LAN devices bypass Authelia (CIS Docker 5.9) | DOCKER-USER rejects every eth0 source except Caddy (`docker-user.rules.j2:13`); ports bind the VM's IP; 22000 is open to the LAN by design (Syncthing device-ID auth, `inventory.yml:83`); the Syncthing GUI binds 127.0.0.1. Spoofing Caddy's address is R-027 |
| DS-13 | Docker Content Trust is off (CIS Docker 4.5) | Every image is pinned by digest in its role defaults; a content-addressed pull refuses a substituted image |
| DS-14 | ezBookkeeping has no healthcheck (CIS Docker 5.27), so an unhealthy app goes unnoticed | It is in `caddy_proxies`, so Gatus and the blackbox probe (SiteDown) check it every minute, and `update.yml` waits for a 200 (`roles/ezbookkeeping/tasks/health.yml:3-9`); only Docker's own restart-on-unhealthy is missing |
| DS-15 | An SSH daemon runs inside a container (CIS Docker 5.7, excluded from L1) | No compose template publishes port 22 or overrides a command to start sshd |

## Evidence

- **docker-bench-security** v1.6.1 (pinned in [method.md](method.md#pinned-host-tools); its output names itself 1.6.0), run by the owner 2026-12-06 14:07:12–14:07:27 +07 on VM 120 as `phat` with sudo from a `mktemp -d` folder, removed on exit; the tarball's SHA-256 matched the pin (`dbs.tgz: OK`). Command: `sh docker-bench-security.sh -b -e check_5_7 -l <tmp>/dbs.log`. Result: 116 checks, score 14; 51 PASS, 29 WARN, 27 INFO, 9 NOTE. Output screened for secrets before reading: none.
- **Owner follow-up, read-only, after the scan** (VM 120 over ssh, sudo): `docker image inspect` of `immich-cli:latest` (created 2026-11-11, pulled 2026-11-13 20:31:45 +07) and `docker ps -a --filter ancestor=…` (no container); `docker top immich-family-database-1` and `immich-family-redis-1` with `-o pid,user,comm` (DS-4, DS-16; a first try without `pid` failed with "Couldn't find PID field").
- **Passed** (selection): no privileged containers (5.5), capabilities restricted (5.4), no sensitive host directories mounted (5.6), no host network namespace (5.10), ports bound to a host interface (5.14), AppArmor (5.2) and the default seccomp profile (5.22), no-new-privileges (5.26), no Docker socket in a container (5.32), Docker daemon files owned and permissioned correctly (3.1–3.6, 3.15–3.20), no daemon TCP listener (2.7 INFO), no doubtful users in the docker group (1.1.2).
- **WARNs not listed above**: 1.1.1 (no separate partition for `/var/lib/docker`; disk use is watched by syncthing-check's >85% alert), 2.12 (no authorization plugin; single user, root only), 2.16 (see DS-9), 4.6 (image without HEALTHCHECK; see DS-14), 5.3 (SELinux options; Debian uses AppArmor, 5.2 passed), 5.15 (restart policy not `on-failure:5`; apps use `unless-stopped`/`always` by design).
- **Image scan** (CI run 47619112943, grype as pinned in CI): gate passed (every fixable Critical has an unexpired row in `docs/vuln-triage/ignore.md`); the job warns of fixable Highs past the 30-day SLA in all eight pinned images. Tracked by [vulnerability management](../policies/vulnerability-management.md#remediation-slas) (counts are not findings one by one; the monthly check triages them, and a missed SLA becomes a risk-register entry there) and ADR-014's Monday CI; not re-triaged in this audit.
- **CI scanners on the area**: checkov 3.4.11 (CI's command) 88 passed, 0 failed; ansible-lint, gitleaks and `scripts/policy-check.sh` clean in the pre-push gate.

## Proposals for the owner

Owner decision 2026-12-11 (part 50b): all created as proposed, [B-92](../cis-ig1-assessment.md#prioritized-backlog), B-93, B-94 and [R-058](../risk-register.md#r-058) (not yet signed); the image scan's Highs past the SLA became B-96; DS-9 is the second L4 test candidate in [method.md](method.md#l4-test-candidates).

- **B-92** (DS-1): `mem_limit` and `pids_limit` for every compose service, sized from `docker stats` over a week.
- **B-93** (DS-2, DS-16): run Immich ML, database and redis under their own uids (ML as the instance uid; database and redis not sharing a uid with a host user such as `alloy`) where the images allow it, otherwise record why not; correct `docs/zero-trust-gap-assessment.md:114`.
- **B-94** (DS-12): prune superseded images after app updates, add an image list to `software-drift.yml`, and remove `immich-cli:latest` or pin it once its origin is known.
- **R-058** (DS-5, DS-6, DS-7, DS-8): accept Docker daemon defaults kept on VM 120 (no user-namespace remap, no auditd rules, writable root filesystems, no live restore), residual within R-011; review 2027-02-15.

## Engagement (rules of engagement section 8)

| | |
|---|---|
| Targets | VM 120 docker (192.168.1.20), local only: docker-bench reads the host and the Docker API on the VM; no network scan |
| Techniques | [Rules of engagement](../security/rules-of-engagement.md) section 3, read-only configuration benchmark: docker-bench-security v1.6.1 as pinned in [method.md](method.md#pinned-host-tools), check 5.7 excluded (it runs `docker exec … ps` in every container; L2 covers it) |
| Not targeted | CT 113, 114, 119 (B-84 watch until 2026-12-12 20:02); Vaultwarden data |
| Window | 2026-12-06, 14:07:12–14:07:27 +07 (actual run time, recorded instead of a planned window by owner decision); owner at the keyboard; outside the no-touch windows and scheduled jobs (rules of engagement section 4) |
| Stop conditions | Rules of engagement section 5, plus: a secret or environment value in the docker-bench output: stop, delete the raw output, tell the agent. None occurred |
| Rollback | None needed (no state change); a service that stops answering: rules of engagement section 6 |
| Raw output | `~/audit-out/2026-12-06/` on the ExpertBook, deleted once the owner accepts this report |

Sign-off: Phat (owner), entered by the agent on the owner's one-time written instruction in chat. Date and time 2026-12-06 14:04 +07

Amendment 2026-12-06, after the scan, by the agent on the owner's instruction: at sign-off the Window row was a placeholder (no planned window, a deviation from rules of engagement section 8); the owner chose to record the actual run time instead. Window, Stop conditions ("None occurred") and Raw output (date folder) were filled in after the scan; the other rows are as signed.
