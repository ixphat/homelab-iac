#!/usr/bin/env bash
# Read-only PC baseline check for the CIS IG1 assessment (B-02), Fedora/GNOME. Changes nothing.
# Prints no host name, user name or serials. Run as your normal user (not root).
show() { printf '%-34s %s\n' "$1" "${2:-n/a}"; }
gs() { gsettings get "$1" "$2" 2>/dev/null; }

echo "== PC baseline evidence, $(date '+%Y-%m-%d %H:%M %z') =="

echo; echo "-- OS and updates (2.2, 7.3) --"
# shellcheck source=/dev/null # system file, read at run time
. /etc/os-release; show OS "$PRETTY_NAME"
show 'Kernel' "$(uname -r)"
show 'dnf-automatic timer' "$(systemctl is-enabled dnf-automatic.timer dnf5-automatic.timer 2>/dev/null | grep -m1 -v not-found)"
show 'GNOME Software auto-updates' "$(gs org.gnome.software download-updates)"
show 'Last dnf transaction' "$(dnf history list 2>/dev/null | awk 'NR>2 && $1 ~ /^[0-9]+$/ {print $0; exit}' | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}( [0-9:]{5})?' | head -1)"
# dnf can hang on a slow repo or a hidden prompt; exit 0 = none, 100 = updates, else error/timeout (never a fake 0)
upd=$(timeout 120 dnf -q check-update </dev/null 2>/dev/null); rc=$?
case $rc in
  0) show 'Updates pending (count)' 0 ;;
  100) show 'Updates pending (count)' "$(grep -cE '^[[:alnum:]]' <<<"$upd")" ;;
  124) show 'Updates pending (count)' 'unknown (dnf timed out after 120 s)' ;;
  *) show 'Updates pending (count)' "unknown (dnf exit $rc)" ;;
esac

echo; echo "-- Anti-malware (10.1, 10.2) --"
show 'ClamAV installed' "$(command -v clamscan >/dev/null && clamscan --version || echo no)"
show 'SELinux' "$(getenforce 2>/dev/null)"

echo; echo "-- Firewall (4.5) --"
show 'firewalld' "$(systemctl is-active firewalld 2>/dev/null)"
show 'Default zone' "$(firewall-cmd --get-default-zone 2>/dev/null)"

echo; echo "-- Screen lock (4.3) --"
show 'Blank screen after (s)' "$(gs org.gnome.desktop.session idle-delay)"
show 'Lock enabled' "$(gs org.gnome.desktop.screensaver lock-enabled)"
show 'Lock delay after blank (s)' "$(gs org.gnome.desktop.screensaver lock-delay)"

echo; echo "-- Autorun (10.3) --"
show 'Never prompt/run on media' "$(gs org.gnome.desktop.media-handling autorun-never)"
show 'Automount-open' "$(gs org.gnome.desktop.media-handling automount-open)"

echo; echo "-- Browsers (9.1) --"
for b in firefox google-chrome brave-browser brave-origin chromium-browser helium; do
  command -v "$b" >/dev/null && show "$b" "$("$b" --version 2>/dev/null | head -1)"
done
flatpak list --app --columns=application,version 2>/dev/null | grep -iE 'firefox|chrome|brave|chromium|helium' | while read -r app ver; do show "flatpak $app" "$ver"; done

echo; echo "-- Accounts and encryption (5.4, 3.6) --"
show 'Daily account in wheel (sudo)' "$(id -nG | grep -qw wheel && echo yes || echo no)"
show 'Encrypted volume (LUKS)' "$(lsblk -no TYPE | grep -q crypt && echo yes || echo no)"
