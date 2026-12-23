# Image scan gate: accepted fixable Criticals (B-61 C3)

Read by `scripts/scan-images.sh --gate` (Monday CI run, ADR-014 C3). The run fails on any Critical with a fix available that has no row here, and on any row whose expiry has passed. Push and PR runs only report. One row per vulnerability ID and image (the image as `software-inventory.py --images` prints it, without the digest), so a tag bump drops the row's effect by itself; remove the row then.

Basis, one of:
- **R-nnn**: an accepted exception in the [risk register](../risk-register.md); expiry = the risk's expiry
- **N/A**: not applicable (code not loaded or run, false match), proof in the triage note, which the Note must link (`[date](date.md)`, the gate fails without it); expiry = the next quarterly risk review, re-check then
- **SLA**: internal component, fix due inside its SLA ([vulnerability-management.md](../policies/vulnerability-management.md)); expiry = the SLA due date. Not an exception: once due, the gate fails unless it is fixed or an R-nnn is opened

| Vulnerability | Image | Basis | Expires | Note |
|---|---|---|---|---|
| CVE-2026-4738 | docker.io/mayswind/ezbookkeeping:2.2.0 | N/A | 2027-02-15 | zlib `contrib/infback9`, not in libz ([2026-11-21](2026-11-21.md)); re-keyed from 2.1.1 2026-11-30, package verified 2026-12-13 (grype 0.122.1): zlib 1.3.2-r1 |
| CVE-2026-4738 | ghcr.io/gethomepage/homepage:v2.9.1 | N/A | 2027-02-15 | same zlib false match ([2026-11-21](2026-11-21.md)); re-keyed from v2.8.0 2026-12-11 (B-96), package verified 2026-12-13 (grype 0.122.1): zlib 1.3.2-r1 |
| CVE-2026-42216 | ghcr.io/immich-app/immich-server:v3.4.3 | R-041 | 2027-02-15 | libopenexr; re-keyed from v3.4.2 2026-12-23, package verified: libopenexr-3-1-30 3.1.13-2 in the pinned v3.4.3 digest (grype 0.122.1); extended from 2026-12-21 on 2026-12-11 ([2026-12-11](2026-12-11.md)) |
| CVE-2026-42217 | ghcr.io/immich-app/immich-server:v3.4.3 | R-041 | 2027-02-15 | libopenexr; re-keyed from v3.4.2 2026-12-23, package verified: libopenexr-3-1-30 3.1.13-2 in the pinned v3.4.3 digest (grype 0.122.1); extended from 2026-12-21 on 2026-12-11 ([2026-12-11](2026-12-11.md)) |
| GO-2026-6612 | ghcr.io/immich-app/immich-server:v3.4.3 | N/A | 2027-02-15 | x/net in restic, an HTTP/2 client here ([2026-11-21](2026-11-21.md)); re-keyed from v3.4.2, package verified 2026-12-23 (grype 0.122.1): golang.org/x/net v0.55.0 |
| CVE-2026-115557 | ghcr.io/immich-app/immich-machine-learning:v3.4.3 | R-059 | 2027-02-15 | python ssl denylist, internal; re-keyed from v3.4.2, package verified 2026-12-23 (grype 0.122.1): python 3.13.16; SLA → R-059 2026-12-11 ([2026-12-11](2026-12-11.md)) |
| GHSA-82r6-8w77-94w6 | ghcr.io/immich-app/immich-machine-learning:v3.4.3 | R-059 | 2027-02-15 | anyio, internal; re-keyed from v3.4.2, package verified 2026-12-23 (grype 0.122.1): anyio 4.2.0; SLA → R-059 2026-12-11 |
| CVE-2026-135736 | ghcr.io/immich-app/immich-machine-learning:v3.4.3 | R-059 | 2027-02-15 | ffmpeg, first seen 2026-11-28 (not in the 2026-11-21 triage), internal 30 days; re-keyed from v3.4.2, package verified 2026-12-23 (grype 0.122.1): ffmpeg 8.1.2; SLA → R-059 2026-12-11 |
| CVE-2026-135743 | ghcr.io/immich-app/immich-machine-learning:v3.4.3 | R-059 | 2027-02-15 | ffmpeg, first seen 2026-11-28, internal 30 days; re-keyed from v3.4.2, package verified 2026-12-23 (grype 0.122.1): ffmpeg 8.1.2; SLA → R-059 2026-12-11 |
| CVE-2025-9230 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | openssl, internal; SLA → R-059 2026-12-11 ([2026-12-11](2026-12-11.md)) |
| CVE-2025-15467 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | openssl; SLA → R-059 2026-12-11 |
| CVE-2026-31789 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | openssl; SLA → R-059 2026-12-11 |
| CVE-2026-34182 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | openssl; SLA → R-059 2026-12-11 |
| CVE-2026-75803 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | openssl; SLA → R-059 2026-12-11 |
| CVE-2026-12087 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | perl; SLA → R-059 2026-12-11 |
| CVE-2026-13221 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | perl; SLA → R-059 2026-12-11 |
| CVE-2026-42496 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | perl; SLA → R-059 2026-12-11 |
| CVE-2026-57433 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | perl; SLA → R-059 2026-12-11 |
| CVE-2026-8376 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | perl; SLA → R-059 2026-12-11 |
| CVE-2026-33845 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | gnutls; SLA → R-059 2026-12-11 |
| CVE-2026-42010 | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | R-059 | 2027-02-15 | gnutls; SLA → R-059 2026-12-11 |
| CVE-2026-44172 | docker.io/vaultwarden/server:1.37.5 | N/A | 2027-02-15 | libmariadb, unused (SQLite); Debian fix appeared after the triage ([2026-11-21](2026-11-21.md)) |
| CVE-2026-49261 | docker.io/vaultwarden/server:1.37.5 | N/A | 2027-02-15 | libmariadb, unused ([2026-11-21](2026-11-21.md)) |
| CVE-2026-85746 | docker.io/vaultwarden/server:1.37.5 | N/A | 2027-02-15 | MariaDB server code, unused ([2026-11-21](2026-11-21.md)) |
| CVE-2026-92262 | docker.io/vaultwarden/server:1.37.5 | N/A | 2027-02-15 | libmariadb, unused ([2026-11-21](2026-11-21.md)) |
| CVE-2026-115557 | docker.io/nousresearch/hermes-agent:v1.0.7 | R-074 | 2027-01-31 | python 3.14.9 ssl denylist; the CA lists Hermes uses no longer trust the affected roots |
| CVE-2026-135736 | docker.io/nousresearch/hermes-agent:v1.0.7 | R-074 | 2027-01-31 | ffmpeg in PyAV (voice transcription); needs filter commands Hermes does not use |
| CVE-2026-135743 | docker.io/nousresearch/hermes-agent:v1.0.7 | R-074 | 2027-01-31 | ffmpeg in PyAV, as above |
| GO-2026-4337 | docker.io/nousresearch/hermes-agent:v1.0.7 | R-074 | 2027-01-31 | Go in `/usr/bin/docker`, TLS client; no Docker socket |
| GO-2026-6604 | docker.io/nousresearch/hermes-agent:v1.0.7 | R-074 | 2027-01-31 | Go in `/usr/bin/docker`; Windows only |
| GO-2026-6612 | docker.io/nousresearch/hermes-agent:v1.0.7 | R-074 | 2027-01-31 | Go in `/usr/bin/docker`; affects servers only |
