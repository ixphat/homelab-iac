# Rotating the two self-signed certs (B-79)

Two internal TLS hops use a self-signed EC P-256 cert made by Ansible, valid 10 years, trusted by exact pin (no CA, no skip-verify):

| Cert | Made by | Trusted by |
|---|---|---|
| CT 118 `/etc/authelia/tls.crt` (+ `tls.key`) | `roles/authelia` (`creates:`, so only when missing) | Caddy: `roles/caddy` copies it to `/etc/caddy/backend-certs/authelia.pem` (`caddy_proxies` `backend_cert`) |
| CT 116 `/etc/loki/tls.crt` (+ `tls.key`) | `roles/monitoring` (same) | every Alloy sender (`roles/alloy` copies it to `/etc/alloy/loki.crt`); blackbox `loki_ready` on CT 116; repo reference copy `ansible/roles/monitoring/files/loki-tls.crt` |

**Status: written, not exercised.** First real rotation: record it as evidence and fix this page where it was wrong.

**When**: homelab-check on pve posts to Discord 90 days before either cert expires (or when it cannot read one). Rotate also after a suspected key leak (then treat it as an incident, [incident-response.md](../incident-response.md)).

Rules:
- Never inside the no-touch windows ([backup-policy.md](../policies/backup-policy.md#no-touch-windows)); from a clean, pushed, CI-green main (CM-01).
- Delete both files (key and cert) together: the roles only make a new pair when the cert is missing.
- Each playbook: `--check --diff` first, then the real run.

## Authelia (Caddy → Authelia hop)

SSO logins fail from step 2 until step 3 ends; pve admin over the tailnet does not need Authelia.

1. On pve, as root: `pct exec 118 -- openssl x509 -enddate -noout -in /etc/authelia/tls.crt` (note the old date), then `pct exec 118 -- rm /etc/authelia/tls.key /etc/authelia/tls.crt`.
2. `services.yml --limit authelia`: makes the new pair and restarts Authelia.
3. `services.yml --limit caddy`: copies the new cert into `backend-certs` and reloads Caddy.
4. Check: an SSO login works (e.g. Grafana); the step-1 command shows a date 10 years ahead; the next homelab-check is silent.

## Loki push relay (Alloy senders → CT 116:3100)

Log lines from the senders may be lost from step 2 until each sender has the new pin (Alloy retries for a while, not forever).

1. On pve, as root: `pct exec 116 -- openssl x509 -enddate -noout -in /etc/loki/tls.crt`, then `pct exec 116 -- rm /etc/loki/tls.key /etc/loki/tls.crt`.
2. `services.yml --limit monitoring`: makes the new pair; its Alloy play gives the relay the new key and restarts it.
3. `services.yml --tags alloy`: every other guest pins the new cert and restarts Alloy.
4. `host.yml --limit pve --skip-tags upgrade`: pve's Alloy (host.yml runs the role there).
5. Refresh the repo copy: `pct exec 116 -- cat /etc/loki/tls.crt` (a public cert, no secret), replace `ansible/roles/monitoring/files/loki-tls.crt` with it, commit.
6. Check: Grafana Explore shows fresh lines from every host (or no LogsMissing alert after 1 h); `LokiNotReady` stays quiet; the next homelab-check is silent.
