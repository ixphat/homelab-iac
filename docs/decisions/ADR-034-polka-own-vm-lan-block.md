# ADR-034: Polka gets its own VM, and its containers never reach the home network

- Status: accepted (owner, 2027-01-01, before the build); live since 2027-01-01, the block proven on the real VM for the tested LAN addresses, IPv4 only (E-249); how Polka is installed: [ADR-035](ADR-035-polka-install-backup-watch.md)
- Date: 2027-01-01
- Related: ADR-012, ADR-015, ADR-026, ADR-028, ADR-033, B-143, R-027, R-082; CIS 4.4, 12.2, 13.4; CSF PR.IR-01; ISO 27001 A.8.22

## Context

Polka is the owner's Discord bot, a private project. Later one page of it is public, through a Cloudflare Tunnel of its own. So a break-in is more likely than in the other apps, and it must end in the container. The home LAN is flat (R-027).

Today's `DOCKER-USER` rules load after Docker has started. After a restart a container could reach the LAN for a moment.

## Decision

| # | Decision | Reason |
|---|---|---|
| 1 | Own VM 124, 192.168.1.24, 2 cores, 2 GB memory, 16 GB disk | Memory and disk as VM 125, one core more. On VM 120 a hole in Polka would sit next to Vaultwarden |
| 2 | DNS of the VM and its containers is 1.1.1.1 and 1.0.0.1, not AdGuard | The LAN block needs no exception. Price: no DNS log for this VM |
| 3 | A forward chain in our own nftables table drops everything that leaves through the network card to a private or multicast address, and all IPv6, and logs it at most 6 times a minute (`firewall_forward_block`, off on every other host). Docker does not start without the loaded rules, and is installed after them | No moment without the block. Traffic between containers stays open |
| 4 | Containers may open any internet address over IPv4. The VM itself gets the list of VM 123: DNS, log shipping, apt, image pulls, time | Discord and Cloudflare change their addresses; the VM has no such need |
| 5 | In: SSH the usual way and node_exporter for CT 116. No published port, no site, no Gatus entry | The page goes out through the tunnel, later |
| 6 | VM 124 is left out of the nightly images | They would keep a Discord token and user IDs unencrypted for up to 3 months. Price: a lost VM is rebuilt from code and the last dump (later part) |
| 7 | The deploy files of Polka come into this public repo, its source code never does | One place for everything that runs here |

## How the block holds

- **Against Docker's own rules**: an accept ends only its own chain, a drop is final. Our chain has priority -10 and runs before Docker's at 0 ([nft](https://manpages.debian.org/trixie/nftables/nft.8.en.html), [Docker 29](https://docs.docker.com/engine/network/firewall-nftables/)).
- **Between two containers**: the packet leaves through the bridge, not through `eth0`, also when br_netfilter is on ([kernel source](https://raw.githubusercontent.com/torvalds/linux/master/net/bridge/br_netfilter_hooks.c)).
- **Rules that do not load at boot**: `docker.service` has `Requires=` and `After=nftables.service`, so Docker does not start (man systemd.unit). Prometheus on CT 116 uses the same pattern.
- **A restart of nftables**, also by a package update, stops Docker first and starts it again after.
- **A plain stop of nftables** stops Docker and leaves it down until someone starts it. That is the safe direction ([way back](../runbooks/alert-help.md#docker-is-down-on-polkas-machine)).
- **A reload** replaces the table in one step. nftables' own page on this could not be opened, only [Gentoo's](https://wiki.gentoo.org/wiki/Nftables/Configuration). So it got a test by hand, apart from the script: no ping from a container reached the LAN during 50 reloads (E-249).

`scripts/polka-isolation-proof.sh` shows the result from inside a container, before and after a restart of the VM. Each blocked LAN target needs the counter of our own rule to go up, so another firewall cannot pass for ours.

## Consequences

- **The VM's own address** is guarded by the input chain, not by the new one. The proof tests it on its own.
- **No IPv6 for containers.** Devices at home have public IPv6 addresses, so a list of private ranges would miss them. If Polka ever needs IPv6, this rule must change.
- **Root on VM 124 can remove the block.** Who breaks out of the container gets the home network (R-082, B-143).
- `nft delete table inet homelab`, the way back in from pve, also opens the block while Docker runs. Stop Docker first on this VM.
- No image exists for a quick restore. Until the dump exists, nothing on the VM is worth keeping.

## Alternatives

- **One line in `DOCKER-USER`**: shorter, but open for a moment after each restart.
- **Proxmox's firewall on the VM's network card**: holds even against root on the VM. It is a new mechanism on pve, so it is B-143, not this part.
- **A network of its own** (VLAN): the router cannot do it (B-20, B-25).

## Rollback

Take `polka` out of the inventory, `services.yml`, the monitoring lists and `tofu_vm_ids`, set `prevent_destroy = false`, then remove VM 124 with tofu. `firewall_forward_block` is off everywhere else, so no other host changes.
