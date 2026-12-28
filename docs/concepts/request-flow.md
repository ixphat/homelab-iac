# Request flow

How a request from an owner device reaches an app, using `https://ezb.ixphat.xyz` (ezBookkeeping on VM 120) as the example.

| Step | Component | Check at this step |
|---|---|---|
| 1. Connect | Tailscale, CT 113 | Device is in the tailnet; the tailnet policy grants it the destination |
| 2. Resolve | AdGuard Home, CT 119 | Name in `caddy_proxies` resolves to Caddy; others are filtered and forwarded |
| 3. TLS | Caddy, CT 115 | Wildcard certificate `*.ixphat.xyz`; unknown names are dropped |
| 4. Login | Authelia, CT 118 | Password + second factor, group `admins` |
| 5. Proxy | Caddy → backend | Backend accepts connections only from Caddy |

## 1. Tailscale

No port is open on the router. Owner devices join a Tailscale tailnet; CT 113 runs Tailscale in userspace mode and advertises the LAN:

```yaml
tailscale_hostname: tailscale-router
tailscale_routes: 192.168.1.0/24
tailscale_userspace: true
```

The tailnet policy ([tailscale-policy.hujson](../tailscale-policy.hujson)) limits each device: the admin PCs reach the whole LAN and pve; the phone and tablet reach only Caddy on `tcp:443` and the DNS servers on port 53. `homelab-check` on pve compares the live policy with this file every day ([ADR-014](../decisions/ADR-014-continuous-compliance-monitoring.md)).

In userspace mode, traffic from tailnet clients reaches the LAN with CT 113's address (.13) as its source. Guest firewalls that allow "the LAN" therefore also allow the tailnet, and Authelia bans per user, not per IP ([R-006](../risk-register.md#r-006)).

## 2. DNS

Tailscale sets AdGuard Home (192.168.1.19) as the device's only DNS server, with "Override DNS servers" on, and a split DNS route for `ixphat.xyz` to the same server ([ADR-001 update](../decisions/ADR-001-pihole-tailscale-dns.md#update-2026-12-05-adguard-home-is-the-global-nameserver-adr-017-b-83)). These settings are made in the Tailscale admin console.

AdGuard answers every `caddy_proxies` name with Caddy's address and forwards the rest to Cloudflare over DNS-over-TLS:

```yaml
rewrites:
{% for p in caddy_proxies if p.dns | default(true) %}
  - domain: {{ p.name }}.{{ proxy_domain }}
    answer: {{ adguard_caddy_ip }}
    enabled: true
{% endfor %}
```

AdGuard Home replaced Pi-hole, which was removed in B-85 ([ADR-017](../decisions/ADR-017-adguard-home-not-pihole.md)). Other LAN clients use the router's DNS and never reach the filter.

## 3. Caddy and TLS

Caddy holds one wildcard certificate, obtained by ACME DNS-01 through Cloudflare, so individual site names never appear in Certificate Transparency logs. The binary is a pinned build with the Cloudflare DNS plugin, verified by SHA-256 ([ADR-008](../decisions/ADR-008-pinned-caddy-build.md)).

Each `caddy_proxies` entry becomes one `handle` block; any other name under `*.ixphat.xyz` is aborted:

```text
*.{{ proxy_domain }} {
{% for p in caddy_proxies %}
	@{{ p.name }} host {{ p.name }}.{{ proxy_domain }}
	handle @{{ p.name }} {
		...
	}
{% endfor %}
	handle {
		abort
	}
}
```

The access log goes to journald with query-string values replaced by `REDACTED`, then to Loki ([log management](../log-management.md)). The Authelia portal (`auth.ixphat.xyz`) answers only tailnet clients (via CT 113), CT 116 (Grafana and probes), CT 117 (Gatus) and VM 120 (OIDC apps); any other source gets 403, so no LAN device can lock out the owner's account.

## 4. Authelia

Two ways in, both ending at the same policy: group `admins`, `two_factor`.

| Method | Sites | How |
|---|---|---|
| Forward auth | Homepage, AdGuard, `term`, `admin`, `hermes`, `n8n` (`auth: true`) | Caddy calls `/api/authz/forward-auth` before proxying; without a valid session the browser is sent to `auth.ixphat.xyz` |
| OIDC | Grafana, Immich (both), ezBookkeeping | The app redirects to Authelia; authorization code flow with PKCE (S256), client secrets stored as PBKDF2 digests |

```yaml
access_control:
  default_policy: deny
  rules:
    - domain: '*.{{ proxy_domain }}'
      subject: 'group:admins'
      policy: two_factor
```

A session ends after 1 hour idle, and normally 12 hours after the login, with no "remember me". Authelia renews those 12 hours for a session in use, so the hard limit is a restart of Authelia every day at 05:00, which ends every session. App logins through Authelia (OIDC) do not check the idle time ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A16). Five failed logins in 15 minutes ban the user for an hour. Forward-auth sites keep their probe path open for CT 116 and CT 117 only, so monitoring needs no credentials. OIDC clients: `authelia_oidc_clients` in [roles/authelia/defaults/main.yml](../../ansible/roles/authelia/defaults/main.yml).

Break-glass: `authelia_forward_auth: false` removes every forward-auth check and the sites `term`, `admin`, `hermes` and `n8n` from Caddy ([incident response](../incident-response.md#authelia-down-or-locked-out-break-glass)).

## 5. Backend

Caddy proxies to the address in `caddy_proxies` and strips Authelia's session cookie, so it never reaches the app. The backend accepts the connection only from Caddy:

| Backend | Rule |
|---|---|
| LXC guests | `firewall_rules` in the inventory, for example `tcp dport 8080 ip saddr {{ hostvars['caddy']['ansible_host'] }} accept` on CT 117 |
| VM 120 apps | `DOCKER-USER` chain: published ports reject every source but Caddy; only Syncthing's sync port (22000) is open to the LAN |
| Authelia | HTTPS with a self-signed certificate; Caddy trusts only that certificate (`backend_cert`) |
