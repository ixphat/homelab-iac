# ADR-031: Trap ports on VM 120 and VM 122

- Status: proposed (round part 94, 2026-12-24); accepted once the host runs and tests are in the evidence log
- Date: 2026-12-24
- Related: ADR-004, ADR-028, B-16, B-58, B-130, R-006, R-027, R-078, CIS 13.3; NIST CSF DE.CM-01; ISO 27001 A.8.16

## Context

- The home LAN is flat (R-027). The guest firewalls drop what they do not expect, but silently, so a hijacked TV, phone or guest that looks around leaves no trace.
- The owner wants one plain Discord message when that happens: which device, which service, when, and the first step. It must not become a way in, and needs close to no upkeep.

## Decision

**Five ports that nothing here uses are trap ports on VM 120 and VM 122: 22 (SSH), 23 (Telnet), 445 (Windows file sharing), 3389 (remote desktop), 5900 (screen sharing).** They stay closed. nftables logs the knock, the default drop ends it, and Loki turns it into the alert `TrapTouched`.

- **One rule, last in the input chain** (`trap_rule`, `ansible/group_vars/all/main.yml`). It only logs. Real SSH from CT 113 and CT 121 is accepted before it, so port 22 is a trap for everyone else.
- **What counts**: a new TCP connection to the VM's own address. Broadcast, multicast and late packets of old connections do not. IPv4 only: both VMs have IPv6 switched off on the LAN (B-16, ADR-028 #1).
- **Limit per visitor**: one line per source address and port in 10 minutes, so one noisy device cannot hide another. Each VM remembers 80 such pairs; Loki refuses a rule with more than 500 results. A device that fakes many addresses can fill that memory, but it has raised many alerts by then.
- **One message per visitor**: Alertmanager groups by source address, over both VMs. A slow scan can send another message every 5 minutes. The alert ends 25 minutes after the last log line; the same knock after that is a new message. No "is back" message. The knock shows in Discord after 2 to 3 minutes.
- **No passwords**: the connection never opens, so nothing a visitor types is received or stored.
- **Not trapped**: 80, 443 and app ports. A mistyped address, or Caddy during a container restart, would raise false alarms.
- **Docker** takes a published port before the input chain sees it, so a container must never publish a trap port; the firewall render test checks this.
- **Rules of engagement**: we log and drop, and never scan or attack back. Tests come from the owner's own devices only.

## Why not OpenCanary

Read 2026-12-24, version 0.9.10. It answers like a real service and also shows the login a visitor tries. For that it needs a guest of its own, 18 direct Python packages open to the LAN, and updates. A sweep of the network that finds a new guest finds VM 120 and VM 122 too, and the first step is the same: find that device. Its port scan module needs iptables, which our firewall does not use.

A log rule in an LXC guest would stay silent: by default the kernel drops nftables log lines from a container, and the switch for it is on pve for all guests. That is why the traps are on the two VMs.

Look at OpenCanary again when one of these is true:

- an alert came from a real intruder, and knowing what they typed would have changed what we did;
- the LAN gets segments (B-25), and a segment has no VM that can hold a trap port.

Decoy files and passwords catch someone who is already inside a PC or an app. That is another problem, not looked at here.

## Consequences

- **Seen**: a LAN device, CT 113 and CTs 115 to 119, VM 120, pve, or one of the owner's PCs that tries a trap port. The PCs come through CT 113 and show as .13, so the alert cannot say which one (R-006).
- **Not seen**: someone who uses only Caddy or DNS, only listens, or attacks pve or the router directly; CT 121, whose own firewall blocks it. VM 122 has `HermesLanDrop`.
- **The repo is public**, so a person who reads it can avoid these ports. Malware does not read it. Accepted, with R-078.
- **Is it alive?** `LogsMissing` reports a VM without logs after an hour. CI checks that the rule is there and comes last. The owner knocks once at each quarterly review.
- **A check run now tests the rules with nft**, on every guest. Before, Ansible skipped that test in `--check`. A file that nft refuses stops the run, and the old firewall keeps running.

## Rollback

Revert the commits and run `services` on `docker`, `hermes` and `monitoring`. Log lines leave Loki after 30 days.
