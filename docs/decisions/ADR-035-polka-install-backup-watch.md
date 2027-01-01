# ADR-035: how Polka is installed, backed up and watched on VM 124

- Status: accepted (owner, 2027-01-01, before the code); not run on any host yet
- Date: 2027-01-01
- Related: ADR-002, ADR-012, ADR-015, [ADR-034](ADR-034-polka-own-vm-lan-block.md), R-064, R-082, R-083, B-62; CIS 3.1, 3.4, 11.1–11.4, 4.1; CSF PR.DS-11, DE.CM-09; ISO 27001 A.8.13, A.8.16

## Context

VM 124 is empty and its containers cannot reach the home network (ADR-034). Next comes the bot itself: three containers (bot, PostgreSQL, Cloudflare Tunnel), a token that can act on a Discord server, and a small database with the IDs of its members.

Polka's source and docs stay private. Only the three files that a server needs come into this public repo: the compose file, `backup.sh` and `restore.sh`.

## Decision

| # | Decision | Reason |
|---|---|---|
| 1 | `polka_start` is off by default. A run then places the files and starts nothing, no timer either. It also leaves a bot alone that already runs | Two bots with one token act twice. The owner decides when the old one is off |
| 2 | The owner builds the image and sends it over SSH. Its tag is the git commit. The repo also names the image ID, as Docker on VM 124 shows it, and a run with another ID stops before it changes a file. PostgreSQL and the tunnel are pinned by digest and scanned in CI | No registry holds Polka's image, so it has no digest to pin and CI cannot scan it: an exception to HL-01 until 2027-02-15. Before the first customer it goes to a private registry with a digest (B-145) |
| 3 | All values, the domain too, are in `vault.yml`. The first task checks the form of each one, and stops with the names of what is missing. The domain is not under `ixphat.xyz` | Never a start with an empty token. The login cookie of the homelab covers every name under `ixphat.xyz` |
| 4 | A changed database password is first tried over the container's network address, where a wrong one must be refused. If it does not fit, or the database does not run, the run stops before `.env` changes | PostgreSQL reads `POSTGRES_PASSWORD` only on an empty volume, and the image trusts every local connection, so a test from there accepts anything |
| 5 | A dump every night at 02:20, kept 14 days. The newest good one is copied to `latest/` | A failed dump leaves the old copy there |
| 6 | Off-site at 04:30 with the role of ADR-012, which now takes its values per host: only `latest/`, encrypted, to a bucket and with a key of its own that cannot delete files. 14 daily copies, pruned on Sundays; B2 keeps hidden files 7 more days. The backup user has the fixed number 10124, and the firewall lets only that number out, on port 443 | The last copy of old data is gone after about 28 days. VM 120's rendered files did not change by one byte. Backblaze's published address list is old, so the rule names no address |
| 7 | Watched four ways: Polka's page through Cloudflare from CT 116 (down for 5 minutes), the health of the three containers every 5 minutes, failed jobs, and jobs that did not run. Each job has a ping address of its own | VM 124 never gets the shared ping key, which could silence every other job |
| 8 | `scripts/polka-isolation-proof.sh live` repeats the proof of ADR-034 on Polka's own network, without a restart, and looks for an IPv6 route | The proof of 2027-01-01 was made on a test network |
| 9 | `polka_emergency_stop` writes the stop into `.env`. A stop that was typed on the VM is never lifted by a run | The normal run must not start a bot that the owner stopped in a hurry |

## Consequences

- **Lifting a typed stop takes two steps**, in the repo and on the VM ([runbook](../runbooks/polka.md#stop-all-actions)).
- **The image ID depends on the program that shows it.** Podman on the PC and Docker on the VM can show different numbers for one image ([moby issue 51779](https://github.com/moby/moby/issues/51779)). Only the one from the VM counts.
- **Nobody scans Polka's own image** in the time of the exception.
- **The dump is not encrypted on the VM.** Root on VM 124 reads it, as it reads the database.
- **The page check says nothing when the whole house is offline.** The ping addresses then report the missing jobs, hours later.
- **The firewall line for 10124 is open to every address on port 443**, for that user only.

## Alternatives

- **A registry now** (GHCR, private): a digest and a scan, but a registry token on the VM and one more service for a test phase. It comes before the first customer.
- **Keep VM 124 in the nightly images**: simpler, but it keeps the token and user IDs unencrypted for up to 3 months (ADR-034 #6).
- **A second off-site role**: VM 120 could not be hit by a mistake, but two copies of the same code drift apart.
- **The page in `caddy_proxies`**: one line, but it would test Caddy, which Polka does not use.

## Proof

- `.github/workflows/polka.yml` runs the real roles on a throwaway machine with real Docker and the real PostgreSQL image, stand-ins for the bot and the tunnel, and made-up values. It tests the points 1 to 5, 7 and 9, and a restore on a rebuilt VM.
- `roles/polka/tests/render.yml`: no open port, pins, no secret in the compose file, the firewall number.
- Not tested in CI: the real bot, the tunnel, the off-site copy to B2, and the page check through Cloudflare.
