#!/usr/bin/env bash
# Fedora PC hardening for CIS 7.3 and 10.1/10.2 (B-02). Idempotent: safe to rerun.
#   7.3:  dnf5-automatic applies security updates daily, never reboots.
#   7.3:  fedora-browser-updates applies all updates from the browser repos only, daily, never reboots.
#   10.x: ClamAV, signatures updated daily (freshclam), weekly scan of ~/Downloads (report only, no on-access).
#   Each job pings healthchecks.io (<slug> or <slug>/fail) with HC_PING from root-only /etc/healthchecks.env (owner fills it).
# Run: sudo bash scripts/fedora-pc-hardening.sh
# Test without root: DRY_RUN=1 DESTDIR=<dir> bash scripts/fedora-pc-hardening.sh (writes files only)
set -euo pipefail

DESTDIR=${DESTDIR:-}
DRY_RUN=${DRY_RUN:-0}
# put() writes to $DESTDIR/etc/..., so a dry run without DESTDIR would change the real files
[[ $DRY_RUN != 1 || -n $DESTDIR ]] || { echo "DRY_RUN=1 needs DESTDIR" >&2; exit 1; }
user=${SUDO_USER:-}
if [[ $DRY_RUN != 1 ]]; then
  [[ $EUID -eq 0 ]] || { echo "run with sudo" >&2; exit 1; }
  [[ -n $user && $user != root ]] || { echo "run via sudo from your normal user" >&2; exit 1; }
fi
user=${user:-$(id -un)}
downloads=$(getent passwd "$user" | cut -d: -f6)/Downloads

# Write a file only when its content differs; prints what changed. Optional mode, default 0644.
put() {
  local path=$DESTDIR$1 mode=${2:-0644} tmp
  tmp=$(mktemp); cat >"$tmp"
  if cmp -s "$tmp" "$path" 2>/dev/null; then rm -f "$tmp"; echo "unchanged $1"
  else mkdir -p "$(dirname "$path")"; install -m "$mode" "$tmp" "$path"; rm -f "$tmp"; echo "written   $1"; fi
}
run() { if [[ $DRY_RUN == 1 ]]; then echo "skip: $*"; else "$@"; fi; }

run dnf install -y dnf5-plugin-automatic clamav clamav-freshclam

# Host override of /usr/share/dnf5/dnf5-plugins/automatic.conf (download only by default), per dnf5-automatic(8).
# Security filter relies on Fedora's advisory types: fixes not marked "security" wait for a manual upgrade.
put /etc/dnf/automatic.conf <<'EOF'
# Managed by homelab-iac scripts/fedora-pc-hardening.sh (CIS 7.3)
[commands]
upgrade_type = security
download_updates = yes
apply_updates = yes
reboot = never
EOF

# Browser repos (third party, no Fedora advisories): all updates, nothing else.
browser_repos=(brave-browser copr:copr.fedorainfracloud.org:imput:helium)

# Secret stays in root processes: this runs as root via ExecStopPost=+, never in the job's environment.
put /usr/local/sbin/hc-ping 0755 <<'EOF'
#!/bin/sh
# Managed by homelab-iac scripts/fedora-pc-hardening.sh. Usage (ExecStopPost=-+): hc-ping <slug>
# Pings <slug> after success, <slug>/fail otherwise; silent no-op until /etc/healthchecks.env holds HC_PING.
[ -r /etc/healthchecks.env ] || exit 0
# shellcheck source=/dev/null # root-only, filled by the owner
. /etc/healthchecks.env
[ -n "${HC_PING:-}" ] || exit 0
s=; [ "$SERVICE_RESULT" = success ] || s=/fail
exec curl -fsS -m 10 --retry 3 -o /dev/null "$HC_PING/$1$s"
EOF

put /etc/systemd/system/dnf5-automatic.service.d/healthchecks.conf <<'EOF'
# Managed by homelab-iac scripts/fedora-pc-hardening.sh (CIS 7.3)
[Service]
ExecStopPost=-+/usr/local/sbin/hc-ping fedora-dnf-automatic
EOF

put /etc/systemd/system/fedora-browser-updates.service <<EOF
# Managed by homelab-iac scripts/fedora-pc-hardening.sh (CIS 7.3)
[Unit]
Description=Apply all updates from the browser repos (${browser_repos[*]})
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/bin/dnf -y -q --refresh ${browser_repos[*]/#/--repo=} upgrade
ExecStopPost=-+/usr/local/sbin/hc-ping fedora-browser-updates
EOF

put /etc/systemd/system/fedora-browser-updates.timer <<'EOF'
# Managed by homelab-iac scripts/fedora-pc-hardening.sh (CIS 7.3)
[Unit]
Description=Daily browser repo updates

[Timer]
# after dnf5-automatic (06:00 + up to 60 min), so the two don't wait on dnf's lock
OnCalendar=*-*-* 07:30
RandomizedDelaySec=15m
Persistent=true

[Install]
WantedBy=timers.target
EOF

put /etc/systemd/system/clamscan-downloads.service <<EOF
# Managed by homelab-iac scripts/fedora-pc-hardening.sh (CIS 10.1)
[Unit]
Description=Weekly ClamAV scan of $downloads (report only)
After=clamav-freshclam-once.service

[Service]
Type=oneshot
User=$user
# Size limit accepted (E-131): files over it are skipped; log only their count, never names.
ExecStartPre=/bin/sh -c 'echo "Files over 100M, skipped (not scanned): \$\$(find "\$\$1" -type f -size +100M | wc -l)"' _ $downloads
# exit 1 = malware found: the unit fails and shows in systemctl --failed
ExecStart=/usr/bin/clamscan -r -i --no-summary --max-filesize=100M $downloads
Nice=19
IOSchedulingClass=idle
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=read-only
PrivateTmp=yes
ExecStopPost=-+/usr/local/sbin/hc-ping fedora-clamscan
EOF

put /etc/systemd/system/clamscan-downloads.timer <<'EOF'
# Managed by homelab-iac scripts/fedora-pc-hardening.sh (CIS 10.1)
[Unit]
Description=Weekly ClamAV scan of Downloads

[Timer]
OnCalendar=Sun 12:00
Persistent=true

[Install]
WantedBy=timers.target
EOF

# Root-only secrets file: created empty if missing, permissions enforced if present.
if [[ $DRY_RUN != 1 ]]; then
  [[ -e /etc/healthchecks.env ]] || install -m 0600 -o root -g root /dev/null /etc/healthchecks.env
  chown root:root /etc/healthchecks.env; chmod 0600 /etc/healthchecks.env
fi

# SELinux: clamscan started by systemd runs as antivirus_t, which may read home files only with this boolean.
if [[ $(getsebool antivirus_can_scan_system 2>/dev/null) == *off ]]; then run setsebool -P antivirus_can_scan_system on; fi

run systemctl daemon-reload
run systemctl enable --now dnf5-automatic.timer fedora-browser-updates.timer clamav-freshclam-once.timer clamscan-downloads.timer
# First signature download now, so 10.2 holds from day one.
run systemctl start clamav-freshclam-once.service
echo "done"
