# Part 72: CT 121 web terminal, acceptance tests (E-208)

Proposal written 2026-12-18 before any host change. Expected results are the design (ADR-026); the Result column stays empty until the owner runs each test. No result here is invented.

| # | Test (where, as whom) | Command | Expected | Result |
|---|---|---|---|---|
| 0 | Owner | second `services.yml --limit terminal` run without `-e terminal_egress_open=true`, before `/login`; then on CT 121 `nft list chain inet homelab output` | `policy drop` | |
| 1 | CT 115, root | `curl -s -o /dev/null -w '%{http_code}\n' -m5 http://192.168.1.21:7681/` | `200` | |
| 2 | CT 116, root | same | `000` (timeout: input drops everything but .15) | |
| 3 | CT 121, as `claude` | `curl -s -o /dev/null -w '%{http_code}\n' -m5 https://api.anthropic.com/` | an HTTP code (e.g. `404`), not `000` | |
| 4 | CT 121, as `claude` | `curl -s -o /dev/null -w '%{http_code}\n' -m5 http://192.168.1.16:3000/` | `000` (output policy drop) | |
| 5 | CT 121, as `claude` | `curl -s -o /dev/null -w '%{http_code}\n' -m5 https://example.com/` | `000` | |
| 6 | CT 121, as `claude` | `ping -c2 -W2 192.168.1.42` | 100% loss (or "Operation not permitted") | |
| 7 | CT 121, as `claude` | `sudo -l` | sudo missing, or "may not run sudo" | |
| 8 | CT 121 | `mount \| grep data1tb` | empty | |
| 9 | Browser, tailnet | https://term.ixphat.xyz | Authelia password + 2FA, then a tmux shell as `claude` | |
| 10 | Browser | `/token` without login from a tailnet device | 302 to Authelia (only CT 116/117 bypass it) | |
| 11 | CT 115 | `curl -s -m5 -H 'Origin: https://evil.example' -H 'Connection: Upgrade' -H 'Upgrade: websocket' -H 'Sec-WebSocket-Version: 13' -H "Sec-WebSocket-Key: $(head -c16 /dev/urandom \| base64)" -H 'Sec-WebSocket-Protocol: tty' -o /dev/null -w '%{http_code}\n' http://192.168.1.21:7681/ws` | `403` (`--check-origin`) | |
| 12 | CT 121 | `timedatectl show -p NTPSynchronized` / `date` | Clock from pve (an LXC has no clock of its own); `date` matches the PC | |
| 13 | CT 121, as `claude` | `claude --version`, then `claude` → `/login` (subscription) | `2.1.347 (Claude Code)`; sign-in works through the egress list; no nesting, keyctl or userns needed | |
| 14 | CT 121, as root | `apt-get update` | works (uid `_apt` only) | |
| 15 | CT 121, as root | `curl -s -o /dev/null -w '%{http_code}\n' -m5 https://deb.debian.org/` | `000` (only `_apt` may reach mirrors) | |
| 16 | pve | `pvesh get /cluster/backup/nightly --output-format json \| grep -o '"exclude":"[^"]*"'` | `"exclude":"121"` | |
| 17 | Browser | after 1 h in one terminal tab | websocket closed by Caddy, reload asks for 2FA | |
| 18 | CT 121 | `ip -6 addr show scope global`, then `curl -6 -s -o /dev/null -w '%{http_code}\n' -m5 https://api.anthropic.com/` | no global IPv6 address, or an HTTP code (not `000`) | |
| 19 | CT 121, as `claude` | `claude update` | refused (`DISABLE_UPDATES`) | |
| 20 | CT 121, as `claude` | `timeout 5 bash -c '</dev/tcp/192.168.1.16/3100' && echo open \|\| echo blocked` | `blocked` (relay only for user `alloy`) | |

## Results (added 2026-12-19)

The table above stays as proposed. The owner ran every test on 2026-12-18/19 from the ExpertBook, mostly through the read-only scripts the agent wrote (`build/part72/accept.sh`, `accept2.sh`, not in the repo); the agent ran none on a host. Two methods differ from the proposal: CT 121 has no `curl` (Debian 13 template), so tests 3, 4, 5, 15 and 18 used `wget` and bash `/dev/tcp`; and test 11's expected `403` was wrong for ttyd 1.7.7, which refuses a foreign origin by closing the connection (`src/protocol.c:223`, tag 1.7.7), so a same-origin control was added.

| # | Result |
|---|---|
| 0 | `policy drop;` on `chain output`; `ttyd` and `alloy` both `active` (second run without the flag, before `/login`) ✅ |
| 1 | `200` ✅ |
| 2 | `000` ✅ |
| 3 | `wget -S` as `claude`: `HTTP/1.1 404 Not Found` from api.anthropic.com ✅ |
| 4 | `/dev/tcp` as `claude` to .16:3000: `blocked` ✅ |
| 5 | `/dev/tcp` as `claude` to example.com:443: `blocked` ✅ |
| 6 | `ping: socket: Operation not permitted` ✅ |
| 7 | `sudo: command not found` ✅ |
| 8 | empty ✅ |
| 9 | Authelia login with 2FA, then the tmux shell as `claude` (owner, browser) ✅ |
| 10 | `302 https://auth.ixphat.xyz/?rd=https%3A%2F%2Fterm.ixphat.xyz%2Ftoken&rm=GET` from the ExpertBook ✅ |
| 11 | Foreign origin: `000`, curl exit 52 (empty reply); same origin: `101`, curl exit 28 (timeout after the upgrade); ttyd logged `refuse to serve WS client from different origin due to the --check-origin option.` and then `WS /ws - 192.168.1.15` for the control ✅ |
| 12 | `NTPSynchronized=yes`; `Fri Dec 18 22:56:14 +07 2026` ✅ |
| 13 | `2.1.347 (Claude Code)`; `/login` with the subscription worked through the allow-list ("Claude Pro" shown) ✅ |
| 14 | `apt-get update` as root, last two lines: `Hit:4 https://apt.grafana.com stable InRelease`, `Reading package lists...` ✅ |
| 15 | `/dev/tcp` as root to deb.debian.org:443: `blocked` ✅ |
| 16 | `"exclude":"121"` (after the real host.yml run) ✅ |
| 17 | Tab (re)connected 23:48; the owner's screenshot at 00:49 shows `[exited]` and "Press ⏎ to Reconnect" (closed within 61 min, consistent with `stream_timeout 1h`); reload at 00:50 asked for the Authelia login again ✅ |
| 18 | CT 121 has a global IPv6 address from the router's RA. As `claude`: Anthropic `2607:6bc0::10` port 443 `open`; Cloudflare `2606:4700:4700::1111` port 443 `blocked`, so IPv6 egress is filtered too ✅ |
| 19 | `Updates are disabled by your administrator.` ✅ |
| 20 | `blocked` ✅ |

Found during the tests and fixed in the same round: tmux showed every non-ASCII character as `_` (no UTF-8 locale) until `LANG=C.UTF-8` in `ttyd.service` (`9806d51`).
