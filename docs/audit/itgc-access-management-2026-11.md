# ITGC workpaper ITGC-AM-01: Logical access management

| | |
|---|---|
| Workpaper ref | ITGC-AM-01 |
| Entity | homelab-iac: Proxmox host `pve`, its guests and the services they run, managed as code from this repo |
| Period under review | 2026-11-13 (first dated evidence, E-001) to 2026-11-27 |
| Prepared by / date | Phat (owner), 2026-11-27; repo inspection and re-performance by the AI coding agent, live commands run by the owner (R-028) |
| Reviewed by / date | |
| Sources | Code at `fd2bbb0` (`ansible/`, `terraform/`, `.github/`, `hooks/`, `scripts/pre-push-check.sh`); [inventory.md](../inventories/asset-inventory.md) (5.1 accounts, 6.1/6.2, review log); [risk register](../risk-register.md); [evidence log](../evidence-log.md); [CIS IG1 assessment](../cis-ig1-assessment.md); [ISO 27001 SoA](../compliance/iso27001-soa.md); live population [access-population-2026-11-27.txt](../evidence/access-population-2026-11-27.txt) (E-134); owner screenshots of GitHub, Tailscale, healthchecks.io and Discord settings, 2026-11-27 00:17–00:27 (not stored: they show e-mail addresses) |

Next review: 2027-02-15, with the quarterly account review in [inventory.md](../inventories/asset-inventory.md#53-dormant-accounts-quarterly).

## 1. Objective and scope

**Objective**: conclude whether logical access to the homelab is granted, reviewed, restricted and revoked as designed, and whether those controls operated during the period.

**In scope**

| System | Accounts and credentials tested |
|---|---|
| pve | Linux logins, sudo, `phat@pam`, `root@pam`, PVE API users, tokens and ACLs (`tofu@pve`, `prometheus@pve`) |
| CTs 113–118, VM 120 | OS logins, sudo, `authorized_keys` |
| Authelia (CT 118) and its OIDC apps | Users file, policies, sessions; Grafana, Immich ×2, ezBookkeeping, forward_auth sites |
| Vaultwarden `ops` account and rbw | Admin secrets on the two admin PCs (ADR-005) |
| GitHub repo and CI | Collaborators, deploy keys, Actions secrets and permissions, owner account 2FA, keys, tokens, third-party authorizations |
| Tailscale tailnet | Users, machines, auth keys, policy file |
| Admin PCs | Their SSH keys (as credentials on the servers), screen lock; not the PCs' own accounts |

**Out of scope**

| Item | Reason |
|---|---|
| Router | ISP-managed CPE; admin access and its default password are covered by R-026 and R-034 |
| Admin PCs' local accounts and OS hardening | Covered by the PC baselines (E-009, E-126) and the CIS assessment, not by this workpaper |
| App-internal user lists (Immich, ezBookkeeping, Vaultwarden main, Grafana) | Not re-performed tonight; last checked in the 2026-11-15 review (E-016). Their sign-up controls are inspected in AM-01 |
| Cloudflare, healthchecks.io, Discord beyond account MFA | SaaS internals; only the owner's sign-in strength is tested (AM-05) |
| Household devices | No accounts or admin access (CIS assessment scope) |

## 2. Independence and limitations

This is a **self-assessment**. The owner designs, operates and tests every control, and is the only user of every system; there is no segregation of duties (R-012, accepted; ISO 5.3 and 5.35 not implemented). An AI coding agent inspected the repo and re-performed the checks it can run read-only; it runs as the owner's user, so it is not independent either (R-028). Live populations were produced by the owner running a command the agent wrote; the agent saw the output, not the systems.

Effect on assurance: the results give **limited assurance** only. They show that the controls exist and match the code on the test date. They do not show independent review or sustained operation, because the period is two weeks and most controls ran once in it. "Owner-observed" evidence rests on the owner's report. This workpaper changes no CIS, NIST or ISO rating.

## 3. Control matrix

Mappings are only those already in the [CIS assessment](../cis-ig1-assessment.md) and the [ISO SoA](../compliance/iso27001-soa.md); "—" = the SoA links no Annex A control to that safeguard.

| ID | Control | Risk addressed | Type | Frequency | CIS IG1 | ISO 27001 Annex A | Evidence |
|---|---|---|---|---|---|---|---|
| AM-01 | Provisioning: accounts, tokens and keys are created only by code (`host.yml`, `roles/base`, `roles/authelia`, OpenTofu) or by the owner by hand where documented in inventory 5.1; self-signup is off in every app | Unauthorized or unknown accounts | Preventive, automated | Each playbook run | 5.1, 6.1 | 5.16, 5.18 | E-016, E-134 |
| AM-02 | Deprovisioning: a credential that is no longer needed is removed the same day (SSH keys via `exclusive`, tokens in the GUI or `pveum`, apps by hand; inventory 6.2) | Former credentials still work | Preventive, manual + automated | Event-driven | 6.2 | 5.16, 5.18 | E-035, E-056, E-085, E-134 |
| AM-03 | Periodic access review: every row of inventory 5.1 and each app's user list, unused or unneeded accounts removed | Accumulated, dormant access | Detective, manual | Quarterly | 5.3 | — | E-016, E-134 |
| AM-04 | Privileged access: root SSH off on pve, sudo only for `phat`, PVE Administrator only for `phat@pam`, service tokens least privilege, Ansible `become` with a password on pve | Misuse of admin rights | Preventive, automated | Continuous | 5.4 | 5.15, 8.2 | E-024, E-055, E-056, E-111, E-134 |
| AM-05 | Authentication strength: MFA on pve (TOTP), Authelia (`two_factor`, passkey first), Pi-hole (TOTP), GitHub (and thereby Tailscale), Vaultwarden, alerting SaaS; key-only SSH | Password guessing or theft | Preventive, automated | Every login | 6.4, 6.5 | 6.7, 8.2 | E-001, E-002, E-004, E-006, E-007, E-072, E-097, E-134 |
| AM-06 | Shared, service and break-glass accounts: no shared logins; each service has its own least-privilege token; break-glass paths are off in code and turned on only with an explicit `-e` flag | Untraceable or over-privileged non-personal access | Preventive, automated | Continuous | 4.7, 5.4 | 8.2 | E-014, E-033, E-038, E-063, E-134 |
| AM-07 | Secrets management: secrets only in ansible-vault and Vaultwarden (`ops` via rbw); none in git (gitleaks in the pre-push gate and CI; vault header check) | Credential disclosure | Preventive + detective, automated | Each push | 5.2 | 5.17 | E-069, E-087, E-122, E-134 |
| AM-08 | Remote access paths: pve admin (22/443/8006) only over the tailnet from the two PCs; pve firewall `policy_in: DROP`; LAN exception only CT 116 → 8006/9100; Tailscale policy kept in the repo | Network path to admin interfaces | Preventive, automated | Continuous | 4.4, 6.4 | 6.7 | E-021, E-022, E-024, E-134 |
| AM-09 | Session management: Authelia 5 min idle / 1 h max, no remember-me; Grafana 1 d / 7 d; shell `TMOUT=900` everywhere; admin PCs lock | Unattended or long-lived sessions | Preventive, automated | Continuous | 4.3 | 8.5 | E-038, E-050, E-095, E-097, E-112, E-130 |
| AM-10 | Access logging and monitoring: auth logs to Loki; alerts AutheliaLoginFailures, PveSshNotFromTailnet, SudoUnexpected, AuthFailures, AuthBanned; daily firewall-drift check (B-43) | Undetected misuse | Detective, automated | Continuous / daily | 8.2 | 8.15, 8.20 | E-094, E-096, E-113, E-119 |

## 4. Test procedures

Population: one operator and a small, fully listed system set, so **the whole population was tested, not a sample**, for every control below.

| ID | Procedure | Expected result |
|---|---|---|
| AM-01 | Inspection of the provisioning code; re-performance: compare the live pve users, ACLs, Linux logins, `authorized_keys` and Authelia users (E-134) with what the code creates | Every live account and key is created by code or listed in inventory 5.1; signups off |
| AM-02 | Inspection of revocation steps and code; re-performance: look for any revoked credential (old ExpertBook key, E-085; old `opentofu` token, E-056) in the live population | No revoked credential present anywhere |
| AM-03 | Inspection of the review log in [inventory.md](../inventories/asset-inventory.md#review-log); compare its coverage with the in-scope systems | A review within the last quarter that covers every in-scope account type, with retained evidence |
| AM-04 | Inspection of `sshd`, sudo and ACL code; re-performance on the live population (sudo members, sudoers.d, `sshd -T`, ACL) | Privileged rights only as designed |
| AM-05 | Inspection of Authelia policy; observation of the owner's settings pages; live 2FA list on pve | MFA on every human login listed in the control |
| AM-06 | Inspection of service-token code and break-glass defaults; Tailscale and GitHub key/token pages | Each non-personal credential named, scoped and owned; break-glass off by default |
| AM-07 | Re-performance: gitleaks 8.30.1 over the full history; vault header; tracked files for key or tfvars files; GitHub Actions secrets | No secret in git; vault encrypted |
| AM-08 | Re-performance: TCP connects from the ExpertBook to pve on the LAN address and the tailnet name; inspection of `host.yml` firewall and the policy file; observation of the live policy and machine list | Only the tailnet path reaches pve; live policy = repo copy |
| AM-09 | Inspection of session settings in code; prior end-to-end tests | Timeouts as designed |
| AM-10 | Inspection of alert rules; prior end-to-end test evidence | Alerts exist and fired end to end at least once |

## 5. Results

| ID | What was tested and evidence | Result |
|---|---|---|
| AM-01 | Code: `ansible/host.yml:572-697` creates `phat` (Linux and `phat@pam`), `tofu@pve` (roles TofuLXC, TofuVM on `tofu_vm_ids` = [120], PVEMappingUser on both mappings) and `prometheus@pve` (PVEAuditor, privsep token); `roles/authelia/templates/users.yml.j2` defines one user `phat`, group `admins`; Vaultwarden `SIGNUPS_ALLOWED` false (`roles/vaultwarden/defaults/main.yml:7`), Immich/ezBookkeeping password login off and no auto-register. Live (E-134): pve users `phat@pam`, `prometheus@pve`, `root@pam` (built-in), `tofu@pve`; the 8 ACL rows equal what `host.yml` grants, nothing else; Linux logins only `root` everywhere plus `phat` on pve, CT 117 and VM 120 (as designed: `base_sudo_user` on CT 117, cloud-init on VM 120); Authelia users file holds only `phat` [admins]; GitHub: one collaborator (owner, admin), no deploy keys; Tailscale: one user (Owner), 6 machines = the 6 in inventory 1.1 | **Effective** (app-internal user lists not re-performed, see scope) |
| AM-02 | pve `phat` and every CT `root` hold only the two current keys (FED, EB). **VM 120 still holds the old ExpertBook key `SHA256:zpQHLp5n…`**, revoked 2026-11-20; E-085 states it was removed from every host. Design: `roles/base` manages keys only for `base_login_users` (`roles/base/defaults/main.yml:7`), so root's file on VM 120 (seeded by cloud-init at creation) is outside management, and E-085's host list covered VM 120 `phat` only. Also by design: `host.yml` only adds PVE tokens (`host.yml:654-659`), it never removes one that left `tofu_token_ids`; revoking the Authelia user does not end sessions the apps hold themselves (ezBookkeeping token 30 days; Immich), and inventory 6.2 does not list that step Follow-up F1 (E-134): the old key is in **root's** file on VM 120 (one line, cloud-init forced command) and VM 120 has `PermitRootLogin no`, so it cannot log in; phat's file there holds only FED, EB. pve root's one key is pve's own node key | **Effective with exception** (AM-02-E1, AM-02-E2) |
| AM-03 | One review in the period, 2026-11-15 (E-016, inventory review log): "every app has only the owner's account; pve users and tokens match `host.yml`". No output retained, only that summary. Coverage gaps: GitHub third-party authorizations are not in inventory 5.1 or the review; observed tonight: 9 authorized GitHub Apps and 15 authorized OAuth Apps, 16 of the 24 marked "Never used"; unmanaged `authorized_keys` files (root on VM 120, root on pve) not in the review. Next review is due 2027-02-15, so the frequency itself was met | **Effective with exception** (AM-03-E1) |
| AM-04 | Live (E-134): pve sudo group = `phat` only, sudoers.d holds only the package files, `sshd -T` `permitrootlogin no`, `passwordauthentication no`; `Administrator` on / only for `phat@pam`; CTs: sudo group empty, `phat` on CT 117 via `/etc/sudoers.d/90-phat` (E-111, ADR-007); VM 120: `phat` in sudo with passwordless sudo (`90-cloud-init-users`, documented design). `prometheus@pve!exporter` is privsep with PVEAuditor; tofu tokens are not privsep (full `tofu@pve` rights, which are scoped by role). Ansible `become` on pve needs the sudo password (`--become-password-file`, ADR-005) | **Effective**. Observation: passwordless sudo on VM 120 and CT 117 means an SSH key alone gives root there, same as root key login on the other CTs |
| AM-05 | Live pve 2FA: `phat@pam` and `root@pam` each have TOTP + recovery. Authelia: `default_policy: deny`, sites `two_factor`, `default_2fa_method: webauthn` (`roles/authelia/templates/configuration.yml.j2:3,36,47`). Owner-observed 2026-11-27: GitHub authenticator app and GitHub Mobile configured, preferred method passkeys, recovery codes viewed; Tailscale signs in with that GitHub identity (E-006); healthchecks.io security key and authenticator app (both 2026-11-20); Discord security key and authenticator app. Pi-hole TOTP (E-072), Vaultwarden TOTP (E-004) not re-observed tonight. Known gap: break-glass logins without MFA (Grafana `admin`, Vaultwarden `/admin`), R-023 accepted | **Effective with exception** (R-023, accepted; no new exception) |
| AM-06 | No shared logins: one human identity everywhere (Tailscale 1 user, GitHub 1 collaborator, Authelia 1 user). Service credentials: `tofu@pve` tokens (one per PC, E-055, E-056), `prometheus@pve!exporter`, Grafana service account `homepage` (Viewer, expiry 2027-11-16 checked daily by homelab-check), Immich `homepage` keys (`server.statistics`), Cloudflare token; Tailscale: no auth keys, no API tokens; GitHub: no PATs (classic or fine-grained), no SSH or GPG keys. Break-glass defaults all off: `vaultwarden_admin_enabled: false`, `immich_password_login: false`, `ezbookkeeping_password_login: false`, `authelia_forward_auth: true` (`group_vars/all/main.yml:73`); forward_auth break-glass tested in E-038. PVE tokens (F1): `tofu@pve!expertbook`, `tofu@pve!fedora` (privsep 0), `prometheus@pve!exporter` (privsep 1), none on `phat@pam` or `root@pam`: exactly `tofu_token_ids` plus the exporter. Observation: no PVE token has an expiry date; they are revoked per PC instead (E-056) | **Effective** |
| AM-07 | Re-performed 00:11: gitleaks 8.30.1 `git` mode over all 497 commits, "no leaks found"; `vault.yml` starts with `$ANSIBLE_VAULT`; the only tracked key-like file is `roles/monitoring/files/pve-root-ca.pem` (public CA); GitHub Actions secrets: none; workflow token default `read`. Gate: `scripts/pre-push-check.sh:22,37` (vault header, gitleaks), CI `security.yml` (E-122). Observation: the `gh` CLI token on the ExpertBook has `repo` and `workflow` scope and sits in `~/.config/gh/hosts.yml` (agent read is denied by settings), covered by R-028 | **Effective** |
| AM-08 | Re-performed 00:12 from the ExpertBook: 192.168.1.42 ports 22, 443, 8006 no connect while 192.168.1.15:443 and 192.168.1.14:53 connect (route exists, pve drops); pve's tailnet name: 443 returns HTTP 200, 22 connects. Code: `host.yml:736-755` (`policy_in: DROP`, 22/443/8006 only on `tailscale0`, .16 → 8006/9100). LAN exception for .16 not re-performed (E-024). Owner-observed: Tailscale machines 6, `tag:pve` on pve, key expiry disabled only on the two servers, no node shows Tailscale SSH. Live policy file (all 54 console lines, two screenshots): every grant, the `ssh` block and all tests equal `docs/tailscale-policy.hujson` | **Effective**. Observation: the console lacks the repo's B-30 comment line (comment only; the repo file asks to keep both in sync) |
| AM-09 | Inspection: Authelia `inactivity: 5m`, `expiration: 1h`, `remember_me: -1` (`configuration.yml.j2:52-54`); Grafana 1 d inactive / 7 d max (`roles/monitoring/tasks/main.yml:351-352`); `readonly TMOUT=900` (`roles/base/files/idle-timeout.sh:6`); PCs lock (E-009, E-050, E-130). Prior tests: E-038, E-095, E-097, E-112. No SSH idle timeout for non-shell sessions, R-045 accepted. Long app sessions: see AM-02-E2 | **Effective** (R-045 accepted) |
| AM-10 | Inspection: Loki rules `roles/monitoring/templates/loki-rules.yml.j2:7,19,32`, Prometheus rules `roles/monitoring/files/rules.yml:78,90`; end to end: SudoUnexpected fired and resolved to Discord (E-096), Loki ruler live (E-094), firewall drift check (E-119). Design gap: nothing alerts on a change to pve users, tokens or ACLs, or to any `authorized_keys` file; such a check would have caught AM-02-E1 | **Effective with exception** (AM-10-E1) |

## 6. Exceptions

Severity: High = access by someone else is likely; Medium = a control failed or a material gap, but a second control blocks use; Low = record or design gap with no access impact.

| Exception | Control | Root cause | Severity | Link / proposal (not created) |
|---|---|---|---|---|
| AM-02-E1: revoked key `SHA256:zpQHLp5n…` still present on VM 120 | AM-02 | Root's `authorized_keys` on VM 120 comes from cloud-init and is not managed by `roles/base`; the 2026-11-20 revocation (E-085) checked managed files and pve root by hand, not this one | Medium (use blocked by `PermitRootLogin no` and the forced command, F1; the evidence claim "every host" was wrong) | **Proposed B-50**: remove the key, manage root's `authorized_keys` on VM 120 in code. Correction appended to E-085 |
| AM-02-E2: app sessions outlive the SSO account (ezBookkeeping 30 days, Immich), not in the revoke steps | AM-02, AM-09 | Apps keep their own tokens after OIDC login; inventory 6.2 and incident-response list only GitHub, Cloudflare and Vaultwarden sessions | Low (single user) | **Proposed R-049** (accept), plus one line in inventory 6.2 |
| AM-03-E1: review population incomplete; review result not retained | AM-03 | Inventory 5.1 lists GitHub only as account, keys and tokens, not third-party app grants; unmanaged key files not listed; review log keeps a summary only | Medium (16 never-used grants may hold repo access to the private IaC repo) | **Proposed B-51**: revoke unused GitHub grants, add grants and every `authorized_keys` file to the quarterly review, keep the review output under `docs/evidence/` |
| AM-10-E1: no alert on access changes (pve users, tokens, ACLs, `authorized_keys`) | AM-10 | Not designed; drift checks cover firewall and software only | Medium (it would have caught AM-02-E1) | **Proposed B-52**: daily `homelab-check` compare of those lists with the repo, Discord alert on difference |

Existing risks that stay as they are: R-012 (no segregation of duties), R-023 (break-glass without MFA), R-028 (agent and `gh` token on the admin PC), R-039 (no branch protection), R-045 (SSH idle).

## 7. Follow-up

- **F1** (done 00:37, E-134): PVE tokens match the code; the old key is in VM 120 root's file, root login is off there; pve root's key is the node's own. Results are in sections 5 and 6.
- Open, outside this workpaper: the proposals in section 6 wait for the owner's decision.

## 8. Conclusion

Within the limits in section 2, logical access controls over the homelab were **effective with exceptions** for the period 2026-11-13 to 2026-11-27. Every live account, ACL and key matched the code, MFA covered every human login except the accepted break-glass paths, and the admin network path was tailnet-only. One revoked credential was still present on one host, and the review and monitoring controls did not cover it. Exceptions AM-02-E1, AM-03-E1 and AM-10-E1 are Medium; none showed access by anyone other than the owner.

| Role | Name | Date | Signature |
|---|---|---|---|
| Prepared by | Phat | 2026-11-27 | |
| Reviewed by | | | |

## 9. Follow-up (2026-11-27, after advisor review)

Appended 2026-11-27; sections 1–8 are unchanged. Decisions by the advisor, recorded by the owner.

| Exception | Treatment |
|---|---|
| AM-02-E1 revoked key on VM 120 | B-50 opened ([CIS backlog](../cis-ig1-assessment.md#prioritized-backlog)): remove the key, manage root's `authorized_keys` on VM 120 in code |
| AM-03-E1 review coverage | B-51 opened: revoke unused GitHub grants; quarterly review adds GitHub grants, every `authorized_keys` file and the PVE token list, output kept under `docs/evidence/`. PVE tokens without expiry are accepted and reviewed there |
| AM-10-E1 no alert on access changes | B-52 opened (backlog only): daily access-drift check with a Discord alert |
| AM-02-E2 app sessions outlive the SSO account | Risk accepted as **R-050** (section 6 proposed it as R-049; that ID is reserved for another risk), review 2027-02-15; revoke step added to inventory 6.2 and the lost-PC playbook |

Other decisions:
- VM 120 passwordless sudo (cloud-init) stays an observation, no risk entry; revisit at the 2027-02-15 review.
- Screenshots stay out of the repo (owner-observed only).
- App-internal user lists (Immich, ezBookkeeping, Vaultwarden, Grafana) and the CT 116 → pve exception are re-tested at the 2027-02-15 review.
- healthchecks.io and Discord MFA marked verified in [inventory.md](../inventories/asset-inventory.md#51-accounts) 5.1 (E-134).

## 10. Update (2026-11-28, audit part 28, A-02)

Appended 2026-11-28; sections 1–9 are unchanged.

| | |
|---|---|
| Finding | Audit part 28, A-02 (High): AM-07 says agent read of the `gh` token "is denied by settings". Only `gh auth token` was denied for Bash and `~/.config/gh` only for the Read tool; `gh auth status -t` / `--show-token` printed the token (`repo` + `workflow` scope), and the guard hook protected only `~/.ssh` |
| Change | `.claude/hooks/guard-bash.py` and `.claude/settings.json` deny `gh auth` with `token`, `-t`, `--show-token` or `git-credential` (also through wrappers and full paths), `git credential`, and Bash access to `~/.config/gh`, rbw's folders and `*.tfvars`; 30 new fixture cases (`.claude/hooks/guard-bash.cases`, run in CI). Tested only through the cases file; no token was printed |
| Rating | AM-07: **Partially effective** until 2026-11-28 (the stated deny did not hold for Bash); **Effective after the 2026-11-28 fix** (E-154). The vault, gitleaks and Actions-secret tests of AM-07 are unaffected |
| Known limits (accepted, R-028) | gh aliases, `GH_CONFIG_DIR` and deliberate evasion pass the hook (scope: accidental forms) |

## 11. Update (2026-11-28, audit part 28, A-41)

Appended 2026-11-28; line references only, no rating change. `ansible/host.yml` grew since sections 1–9 were written; the same code is now at (HEAD `fd72df6`):

| Was | Now | Code |
|---|---|---|
| AM-01 `host.yml:572-697` | `host.yml:623-755` | Step 5: `phat`, `phat@pam`, TofuLXC/TofuVM roles, `tofu@pve` and its tokens, `prometheus@pve` and its token |
| AM-02 `host.yml:654-659` | `host.yml:709-715` | "Create tofu@pve tokens" (adds, never removes) |
| AM-08 `host.yml:736-755` | `host.yml:781-813` | "Firewall config (staged)": `policy_in: DROP`, 22/443/8006 on `tailscale0`, .16 → 8006/9100 |

## 12. Update (2026-12-28, B-52)

Appended 2026-12-28; sections 1–11 are unchanged. AM-10-E1 is closed (E-246): the daily access check is live and tested. Details and limits are in the [December paper](itgc-full-2026-12.md#10-update-2026-12-28-b-52).
