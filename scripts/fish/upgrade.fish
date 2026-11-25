# Owner's manual full upgrade on the Fedora PC (fish): all DNF packages + Flatpaks, log, reboot check.
# Complements the automatic jobs in scripts/fedora-pc-hardening.sh (security-only + browser repos).
# Install once (one source, the repo copy): ln -sf ~/homelab-iac/scripts/fish/upgrade.fish ~/.config/fish/functions/upgrade.fish
function upgrade --description 'Refresh DNF packages and Flatpaks with timing and notifications'
    set -l start (date +%s)
    # Private log (0600): mktemp, not a guessable world-readable /tmp name
    set -l log (mktemp /tmp/update-(date +%Y%m%d-%H%M%S)-XXXXXX.log)
    or begin
        echo "❌ Could not create a log file — aborting."
        return 1
    end

    echo "🚀 Starting system upgrade..."
    echo "   Log: $log"
    echo

    # Warm up sudo so it doesn't prompt mid-upgrade
    if not sudo -v
        echo "❌ sudo authentication failed — aborting."
        return 1
    end

    # ── DNF ──────────────────────────────────────────────────
    echo "[DNF] Refreshing metadata and upgrading packages..."
    # $pipestatus[1] is dnf's exit code; plain $status would be tee's (always 0)
    sudo dnf upgrade --refresh -y | tee -a $log
    set -l code $pipestatus[1]
    if test $code -eq 0
        echo "✅ DNF upgrade complete."
    else
        echo "❌ DNF failed (exit $code) — skipping Flatpaks. See $log"
        notify-send --urgency=critical --icon=dialog-error \
            "Update failed" "DNF exited with code $code. Check $log"
        return $code
    end

    echo

    # ── Flatpak ───────────────────────────────────────────────
    if command -q flatpak
        echo "[Flatpak] Updating apps..."
        flatpak update -y | tee -a $log
        set -l fp_code $pipestatus[1]
        if test $fp_code -eq 0
            echo "✅ Flatpak update complete."
        else
            echo "⚠️  Flatpak exited with code $fp_code. See $log"
            notify-send --urgency=normal --icon=dialog-warning \
                "Flatpak warning" "DNF succeeded, but Flatpak exited $fp_code."
        end
    else
        echo "   flatpak not found — skipping."
    end

    echo

    # ── Reboot check ──────────────────────────────────────────
    # exit 1 = core libraries or services updated: reboot to load them
    set -l reboot_msg ""
    if not dnf -q needs-restarting -r >>$log 2>&1
        set reboot_msg " Reboot needed."
        echo "🔁 Reboot needed to load updated core packages (dnf needs-restarting -r)."
    end

    # ── Summary ───────────────────────────────────────────────
    set -l elapsed (math (date +%s) - $start)
    set -l mins    (math --scale=0 $elapsed / 60)
    set -l secs    (math $elapsed % 60)
    echo "✨ Done in $mins m $secs s — log saved to $log"
    notify-send --icon=system-software-update \
        "System updated" "DNF + Flatpak complete in $mins m $secs s.$reboot_msg"
end
