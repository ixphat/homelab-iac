# Tailscale policy per device (B-57)

Applies the B-57 version of [tailscale-policy.hujson](../tailscale-policy.hujson): the PCs keep everything they have today; the iPhone and iPad reach only Caddy `192.168.1.15:443` and Pi-hole `192.168.1.14:53`; any other member device gets nothing. Then device approval goes on. Prepared 2026-11-28 (code only, CI checks that the file parses and keeps its tests).

- From the ExpertBook, at home or off-site (the policy does not touch the PCs' access). Keep the iPhone at hand with Wi-Fi **off** (mobile data), so its tests really go through the tailnet.
- Rollback: before saving, copy the current console policy into a text file on the ExpertBook; to undo, paste it back and Save.
- The repo file is the source; the console must end equal to it (no edits in the console only).

## Steps

1. https://login.tailscale.com/admin/machines: exactly 6 machines (ExpertBook, Fedora PC, iPhone, iPad, CT 113, pve). The tailnet IPs of `expertbook`, `fedora`, `iphone` and `ipad` must match the `hosts` block; any other device stops here (it would lose all access).
2. https://login.tailscale.com/admin/acls/file: copy the current policy to the rollback file, then replace it with the whole repo file and **Save**. The console runs the `tests` block on save; a failing test refuses the change, nothing is applied.
3. ExpertBook check (agent may run it): Gatus API all green, `https://pve.<tailnet>.ts.net/` 200, `vault.ixphat.xyz/alive` 200, and `ssh phat@192.168.1.20 true` (owner).
4. iPhone on mobile data, Tailscale on: open `https://vault.ixphat.xyz` (loads, so DNS + Caddy work); an SSH app (or `nc` in a shell app) to `192.168.1.20:22` must time out; `https://pve.<tailnet>.ts.net` must not load. iPad: one web app loads.
5. https://login.tailscale.com/admin/settings/device-management: turn **Device approval** on. Existing devices stay approved; a new sign-in waits for the owner.
6. Record: one evidence entry (next free E-number) with the save time, test result and steps 3–5; tick device approval in [inventory.md](../inventories/asset-inventory.md) 5.1 (Tailscale row); B-57 is done only after that entry.
