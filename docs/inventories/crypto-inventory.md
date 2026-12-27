# Cryptography inventory

Where the homelab uses encryption, what each use negotiates, and its post-quantum (PQ) status, checked by handshake where the admin PC can reach the service (B-88, [E-178](../evidence-log.md)). Inventory and measurement only: no crypto setting was changed. Owner of every row: Phat. Measured 2026-12-05; review with the [risk register](../risk-register.md) (next 2027-02-15) and after any change to a row.

## Measurements (2026-12-05, from the ExpertBook over the tailnet)

| Ref | What | Tool | Result |
|---|---|---|---|
| M1 | SSH key exchange, pve (`pve.tail35e118.ts.net`) and CT 115 | owner ran `ssh -vv` with every auth method off (no login), grep of the `kex:` and server-version lines only; client OpenSSH_10.5p1 on OpenSSL 4.0.3 | both: `mlkem768x25519-sha256`, host key `ssh-ed25519`, server OpenSSH_10.0p2 Debian-7+deb13u4 |
| M2 | Caddy, two names (`status`, `grafana`) with `--resolve` to 192.168.1.15 (no DNS query) | curl 8.21.0 / OpenSSL 4.0.3: default, `--curves X25519MLKEM768`, `--curves x25519`, `--tls-max 1.2` | default and forced hybrid: TLS 1.3, `TLS_AES_128_GCM_SHA256`, X25519MLKEM768, h2; x25519 also accepted; TLS 1.2 accepted (`ECDHE-ECDSA-AES128-GCM-SHA256`, x25519); cert Let's Encrypt YE1, `*.ixphat.xyz`, ECDSA P-256, expires 2027-02-11 |
| M3 | pve GUI and API (`tailscale serve`) | same four curl runs | same as M2: default TLS 1.3 X25519MLKEM768; x25519 and TLS 1.2 accepted; cert Let's Encrypt YE1, ECDSA P-256, expires 2027-02-13 |
| M4 | Certificate key curve for M2 and M3 | Python 3.15.2 `ssl` (OpenSSL 4.0.3), curve OID read from the DER, certificate not printed | both P-256 |
| M5 | Tailscale versions | owner read the admin console (Machines) | pve and CT 113: 1.106.4; ExpertBook, Fedora PC, iPhone, iPad: 1.104.7 |
| M6 | Tailscale PQ status | [Tailscale: Post-quantum cryptography](https://tailscale.com/docs/concepts/post-quantum-cryptography), read 2026-12-05, page "Last validated Dec 3, 2026" | data plane hybrid (ML-KEM-768 + X25519) only when both devices run 1.106 or later, otherwise the standard WireGuard handshake; control plane classical X25519 Noise (PQ in progress); no WireGuard PSK; `tailscale cert` certificates not PQ |
| M7 | Ansible Vault header | first line of `ansible/group_vars/all/vault.yml` only | `$ANSIBLE_VAULT;1.1;AES256` |

## Inventory

PQ status: **hybrid PQ measured** (handshake seen) · **hybrid PQ inferred** (from version, not measured) · **classical** (breakable by a future quantum computer) · **symmetric, not affected** (only Grover's square-root speed-up) · **none** (no encryption) · **unknown** (with the reason).

| Component | Purpose | Algorithm / protocol | Key type / size | PQ status | How verified | Owner action |
|---|---|---|---|---|---|---|
| SSH to pve | admin shell, Ansible | OpenSSH defaults (`10-hardening.conf` from `ansible/host.yml` sets auth and keepalive options, no crypto settings) | kex mlkem768x25519; host key Ed25519 | hybrid PQ measured (kex); host key classical signature | M1, 2026-12-05 | none |
| SSH to CTs and VM 120 | admin shell, Ansible | same Debian 13 OpenSSH package; `roles/base` drop-in with the same options as pve's | kex mlkem768x25519; host key Ed25519 | hybrid PQ measured on CT 115; other guests inferred (same package and config) | M1, 2026-12-05 | none |
| Caddy, `*.ixphat.xyz` | TLS for every web app (Vaultwarden, Immich, Grafana, …) | TLS 1.3 and 1.2, Caddy v2.11.9 built with go1.27.5 (ADR-008), h1/h2 | X25519MLKEM768 preferred; Let's Encrypt wildcard, ECDSA P-256 | hybrid PQ measured; TLS 1.2 and x25519 fallback classical for clients that do not offer the hybrid group; certificate classical signature | M2, M4, 2026-12-05; Go version repo read 2026-12-13 (E-200) | none |
| pve GUI and API (tofu provider) | `https://pve.tail35e118.ts.net/` via `tailscale serve` | TLS 1.3 and 1.2 by tailscaled; then `https+insecure://localhost:8006`, local to pve | X25519MLKEM768 preferred; Let's Encrypt ECDSA P-256 | hybrid PQ measured (outer leg); local leg never leaves pve | M3, M4, 2026-12-05 | none |
| Caddy → Authelia | portal and forward-auth | TLS, self-signed cert pinned by `backend_cert` (B-79) | EC P-256, 10 years | hybrid PQ inferred from version, not measured: only Caddy may connect. Both ends are Go; Go's default TLS config offers X25519MLKEM768 since Go 1.24. Caddy go1.27.5; Authelia 4.39.28-1 (apt), Go version not recorded in the repo | repo read 2026-12-05; Caddy Go version 2026-12-13 (E-200) | none ([R-056](../risk-register.md#r-056)) |
| Alloy → Loki push relay (CT 116:3100) | log shipping from pve and every guest | TLS, self-signed cert, senders trust only it (R-035, B-79) | EC P-256, 10 years | hybrid PQ inferred from version, not measured: only the senders may connect. Server and senders are Alloy 1.21.3-1 (apt, Go); Go version not recorded in the repo | repo read 2026-12-05 | none ([R-056](../risk-register.md#r-056)) |
| Caddy → other backends, Prometheus scrapes | app traffic on the LAN, metrics | plain HTTP | — | none (B-21, zero-trust gap list) | repo read 2026-12-05 | B-21 |
| Tailscale data plane (WireGuard) | every owner-device path into the homelab | WireGuard Noise IK; hybrid ML-KEM-768 only when both ends run 1.106+ | X25519, ChaCha20-Poly1305 | hybrid by version since 2026-12-09: all six nodes run 1.106.4 (E-183) | M5, M6, 2026-12-09 | ~~B-89~~ |
| Tailscale control plane | node keys and network map to the coordination server | Noise, X25519 | X25519 | classical (vendor; PQ in progress) | M6, 2026-12-05 | none ([R-056](../risk-register.md#r-056)) |
| Tailnet DNS | owner devices → AdGuard Home (.19) through CT 113 | plain DNS inside WireGuard; LAN leg plain (ADR-001) | — | hybrid by version since 2026-12-09 (WireGuard only, E-183) | M5, M6 | ~~B-89~~ |
| AdGuard Home DoT upstream | DNS to Cloudflare `tls://1.1.1.1`, `tls://1.0.0.1` | DNS over TLS, AdGuard Home v0.107.80 (Go) | — | unknown: third party, not handshaken by rule | — | none |
| vzdump → rest-server on the Fedora PC | guest backups off pve (ADR-006) | designed: restic over plain HTTP with basic auth inside WireGuard | — | not in use: ADR-006 is design only, not built (`offsite_copy_enabled: false`, B-29); its login and transport would have only WireGuard | repo read 2026-12-05 | recheck when B-29 is built |
| restic repositories (B2, USB copy) | backup content | restic 0.20.0: AES-256-CTR + Poly1305-AES, scrypt key derivation | 256-bit | symmetric, not affected | restic design, repo read | none |
| restic → Backblaze B2 transport | off-site copy (ADR-012) | HTTPS | — | unknown: third party, not handshaken by rule; content encrypted as above | — | none |
| USB offline copy (ADR-013) | offline backup disk | LUKS2 | not measured (`cryptsetup` is owner-only) | symmetric, not affected (parameters unknown) | ADR-013 | none |
| Vaultwarden vault data | passwords | Bitwarden client-side encryption (AES-256 + HMAC); key derivation set per account | 256-bit | symmetric, not affected; in transit see Caddy, then a plain LAN hop carrying ciphertext (B-21) | protocol design | none |
| Vaultwarden server keys | login tokens (`rsa_key*`), sharing key pairs | RS256 JWT; per-user RSA key pair used only for sharing (organisations, emergency access) | RSA-2048 | classical signature / key wrap | repo read | none |
| Authelia passwords and secrets | login, sessions, storage encryption, OIDC client digests | argon2id user hash; 64+ character random secrets; pbkdf2-sha512 client digests; TOTP HMAC-SHA1 | — | symmetric, not affected | repo read (`roles/authelia` asserts the formats) | none |
| Authelia OIDC signing key | ID tokens for the OIDC clients (Grafana, both Immich, ezBookkeeping) | RS256 | RSA-2048, made on CT 118 | classical signature | repo read | none |
| n8n | stored webhook address; answers of Prometheus | the vendor's encryption with our 64-character random key (`vault_n8n_encryption_key`); Caddy and Prometheus are reached over plain HTTP (B-21) | — | symmetric, not affected; LAN hops: none | repo read | B-21 |
| authentik (trial) | tokens for Grafana, sessions, passkeys | RS256 tokens; 64-character random secrets; passkeys as below; Caddy reaches it over plain HTTP (B-21) | RSA certificate made on VM 123 | classical signature | repo read | none |
| WebAuthn / passkeys | second factor | authenticator signatures | per authenticator (typically ECDSA P-256) | classical signature | — | none |
| Ansible Vault | secrets in git | AES-256-CTR, HMAC-SHA256, PBKDF2 | 256-bit | symmetric, not affected | M7, 2026-12-05 | none |
| OpenTofu state | committed state file | `encryption` block: pbkdf2 key provider, aes_gcm, `enforced = true` | 256-bit | symmetric, not affected | repo read (`terraform/versions.tf`) | none |
| Outbound webhooks and APIs | Discord alerts, healthchecks pings, ACME (Let's Encrypt), Cloudflare DNS API | HTTPS | — | unknown: third party, not handshaken by rule | — | none |
| Syncthing (VM 120) | file sync with the owner's devices | Syncthing TLS 1.3 (Go), device certificates | — | unknown: peers only, not handshaken this round | — | none |

## Quantum risk

**Harvest now, decrypt later** applies to key exchange: traffic recorded today can be decrypted once a large quantum computer breaks X25519 or ECDH, so key exchange is migrated first. **Signatures** (Ed25519 host keys, ECDSA certificates, RS256 tokens) only need to hold at the moment they are checked; a future break does not reopen old sessions, so they move later, when PQ certificates and keys are available in the tools. **Symmetric** crypto (AES, ChaCha20, HMAC, argon2id, scrypt, PBKDF2) only faces Grover's square-root speed-up; 256-bit keys keep a wide margin, and the AES-128 suite TLS negotiated here is not the weak point.

**Why the 2026 lattice news needs no action here.** The hybrid groups measured above (X25519MLKEM768, mlkem768x25519-sha256) derive the session key from both X25519 and ML-KEM-768: an attacker must break both. Per the trigger recorded in B-88 (RSA's blog of 2026-12-03, CIRG assessment of 2026-11-30), the new lattice attack falls short of ML-KEM and ML-DSA, and the advice is to continue the PQ migration without rushing configuration changes. Even if ML-KEM were weakened, a hybrid session is no weaker than today's classical one, so the right response is to keep the defaults and keep measuring.

**What stays classical, and the residual risk** ([R-056](../risk-register.md#r-056)):
- ~~Tailscale's WireGuard tunnels from the four owner devices until they run 1.106 or later (B-89).~~ Done 2026-12-09 (E-183): all six nodes run 1.106.4; the console shows versions, not the handshake. Inside them, SSH and HTTPS are hybrid already; what has no other layer is tailnet DNS (and the rest-server login once B-29 is built).
- Tailscale's control plane (vendor work in progress).
- The Caddy → Authelia and Alloy → Loki legs on the LAN, hybrid only by inference; the first carries the Authelia password, which alone does not log in (two factors everywhere).
- All signatures (host keys, certificates, OIDC and Vaultwarden tokens, passkeys): no PQ option in the tools used.
- Third-party legs (Cloudflare DoT, B2, webhooks, ACME), not measured by rule.

## Control mapping

- **CIS Controls v8.1** 3.10 (encrypt sensitive data in transit) and 3.11 (encrypt sensitive data at rest): IG2 safeguards, outside the [IG1 assessment](../cis-ig1-assessment.md), so no rating changes.
- **NIST CSF 2.0** PR.DS-02 (data in transit: SSH, TLS, WireGuard rows) and PR.DS-01 (data at rest: restic, LUKS2, Ansible Vault, tofu state, Vaultwarden rows).
- **ISO/IEC 27001:2022** A.8.24 Use of cryptography: this inventory is supporting evidence; the [SoA](../compliance/iso27001-soa.md) keeps its rating, which is derived only from CIS links (owner decision 2026-11-23).
