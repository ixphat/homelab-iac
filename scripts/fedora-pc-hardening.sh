#!/usr/bin/env bash
# Fedora PC hardening for CIS 7.3 and 10.1/10.2 (B-02). Idempotent: safe to rerun.
#   7.3:  dnf5-automatic applies security updates daily, never reboots.
#   10.x: ClamAV, signatures updated daily (freshclam), weekly scan of ~/Downloads (report only, no on-access).
# Run: sudo bash scripts/fedora-pc-hardening.sh
# Test without root: DRY_RUN=1 DESTDIR=<dir> bash scripts/fedora-pc-hardening.sh (writes files only)
set -euo pipefail

DESTDIR=${DESTDIR:-}
DRY_RUN=${DRY_RUN:-0}
user=${SUDO_USER:-}
if [[ $DRY_RUN != 1 ]]; then
  [[ $EUID -eq 0 ]] || { echo "run with sudo" >&2; exit 1; }
  [[ -n $user && $user != root ]] || { echo "run via sudo from your normal user" >&2; exit 1; }
fi
user=${user:-$(id -un)}
downloads=$(getent passwd "$user" | cut -d: -f6)/Downloads

# Write a file only when its content differs; prints what changed.
put() {
  local path=$DESTDIR$1 tmp
  tmp=$(mktemp); cat >"$tmp"
  if cmp -s "$tmp" "$path" 2>/dev/null; then rm -f "$tmp"; echo "unchanged $1"
  else mkdir -p "$(dirname "$path")"; install -m 0644 "$tmp" "$path"; rm -f "$tmp"; echo "written   $1"; fi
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

put /etc/systemd/system/clamscan-downloads.service <<EOF
# Managed by homelab-iac scripts/fedora-pc-hardening.sh (CIS 10.1)
[Unit]
Description=Weekly ClamAV scan of $downloads (report only)
After=clamav-freshclam-once.service

[Service]
Type=oneshot
User=$user
# exit 1 = malware found: the unit fails and shows in systemctl --failed
ExecStart=/usr/bin/clamscan -r -i --no-summary $downloads
Nice=19
IOSchedulingClass=idle
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=read-only
PrivateTmp=yes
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

run systemctl daemon-reload
run systemctl enable --now dnf5-automatic.timer clamav-freshclam-once.timer clamscan-downloads.timer
# First signature download now, so 10.2 holds from day one.
run systemctl start clamav-freshclam-once.service
echo "done"
