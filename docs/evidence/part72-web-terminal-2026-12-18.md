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
