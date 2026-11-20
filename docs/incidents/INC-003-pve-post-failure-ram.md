# INC-003: pve stopped at POST after a headless reboot (memory stage)

Blameless postmortem. Date: 2026-11-19. Handler: owner, at home (see [incident response](../incident-response.md)). Evidence: E-077, E-078, E-081 in the [evidence log](../evidence-log.md).

## Summary

During the home visit (B-18), a planned reboot without monitor and keyboard left pve stuck at POST: no display, no network, Dell power-LED code amber 2 / white 7 (memory stage). Every service was down for 76 minutes, including Pi-hole DNS for the owner's devices and Vaultwarden. Every RAM stick passed POST on its own; a different layout of the same four sticks booted. No data loss: the data disk is not touched during POST.

## Timeline (2026-11-19, Asia/Bangkok)

| Time | Event |
|---|---|
| 18:57 | Power-on after cable work stops at POST "Time-of-day not set": the CMOS clock was lost while pve was unplugged |
| 19:26–19:35 | CMOS battery (CR2032) replaced; BIOS settings and clock set again (E-077) |
| 19:36, 19:56, 20:20 | Three boots with the old RAM layout pass POST, the last one after a plug-pull test (E-078) |
| 21:02 | Monitor and keyboard unplugged; `systemctl reboot` over the tailnet to test a boot without them |
| 21:11 | Agent: pve web UI, Caddy and VM 120 unreachable; router and internet fine. Owner saw the power light on and thought it was back |
| 21:18 | No ARP answer at .42 (the OS isn't up); owner sees no picture (monitor on another port) |
| 21:23 | Plug pull with monitor and keyboard attached: power LED amber 2 / white 7, still no picture |
| 21:45 | Wait, 15 s power drain and RAM reseat: no change |
| 21:57–22:02 | Each of the four sticks alone in DIMM1 passes POST |
| 22:15 | All four back in a different layout: POST passes |
| 22:18 | Gatus 18/18 with fresh results; 23 GiB seen, 7/7 guests running, no machine-check errors (E-081) |

## Impact

- 76 min outage of every service. The household was not affected (router DNS, R-032 / ADR-001)
- The owner's devices lost DNS while Pi-hole was down; break-glass `tailscale set --accept-dns=false` (ADR-001) on the ExpertBook
- No data loss: POST stops before any disk is used; the next boot showed no filesystem errors

## Root cause

Not proven. What is known:

- Dell's table reads 2/7 on a desktop as the memory stage of POST
- No stick is faulty (each passes alone); both layouts use the same four sticks. Which slots share a channel was not checked
- The battery swap at 19:31 reset the BIOS, including the memory settings it keeps between boots. Three boots with the old layout still worked; the failing one was the first warm reboot without monitor and keyboard

Most likely: memory setup with four mixed sticks (2 × 8 GB + 2 × 4 GB) is marginal after the BIOS reset, and the rearranged layout gets through it. A missing keyboard is ruled out: the failure stayed with the keyboard attached, and with the new layout pve boots without one (E-082).

## Corrective actions

| # | Action | Owner | Status |
|---|---|---|---|
| 1 | Keep the working RAM layout; note it in the inventory | Owner | Done 2026-11-19 (E-081) |
| 2 | Retest a reboot without monitor and keyboard while someone is at home | Owner | Done 2026-11-19 23:22–23:31: warm reboot and power cut both boot (E-082) |
| 3 | Home-helper card: what a non-technical person at home may do (power cycle, read the LED code, report the screen), no credentials | Owner | Done 2026-11-20 (E-084); card written 2026-11-19 ([home-helper.md](../runbooks/home-helper.md)) |
| 4 | New risk [R-036](../risk-register.md#r-036): pve can need hands-on recovery while the owner is off-site | Owner | Added and accepted 2026-11-19 |
| 5 | Later: two matched sticks (2 × 16 GB) instead of four mixed ones | Owner | Open, optional |

## What went well

- Monitoring and the agent's watcher showed at once that pve wasn't back, although the power light was on
- The fault was narrowed down step by step (one stick, every stick, layout) without opening anything near the data disk
- The test ran while the owner was at home; off-site, pve would have stayed down until the next visit

## What to do differently

- One change per boot: on the same evening the battery, BIOS settings, cables and peripherals changed, which made the cause harder to find
- Judge recovery by results newer than the boot, not by the power light or the first "all green"
