# Claude Code on CT 121: roll back a release, check the guard, undo a workflow change

Claude Code on CT 121 updates itself daily from Anthropic's signed apt repository ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A9). `/var/log/apt/history.log` there is the version record. Use this page when a release causes a major problem, when both terminals are down, or when a workflow changed without your OK.

**Status: install of an older version, hold and unhold tested in a Debian 13 container 2026-12-22, not yet on CT 121. Steps 1 and 3 of the guard check passed on CT 121 2026-12-23 (E-221).**

## Roll back and hold

From the repo root on an admin PC, with every Claude session on CT 121 closed. `apt-cache madison claude-code` there lists the versions; replace `2.1.355-1` with the one to go back to. Do not go below 2.1.295: older versions ignore `onFailure: block` on the guard hook (E-151).

```bash
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && scripts/rbw-pve-sudo "pct exec 121 -- apt-get install -y --allow-downgrades --allow-change-held-packages claude-code=2.1.355-1" && scripts/rbw-pve-sudo "pct exec 121 -- apt-mark hold claude-code"'; rbw lock
```

While the package is held, no update installs, and the daily verdict stays "ok". When a fixed release is out, run `pct exec 121 -- apt-mark unhold claude-code` the same way; the next 06:00 run updates it.

## Check the guard after a major problem

A new version can change how hooks and settings behave. When Claude Code on CT 121 acts strangely, or a release note mentions hooks, permissions or managed settings, check as `claude` in `term`:

1. `ls -l /etc/claude-code/ /usr/bin/claude`: every file belongs to root and only root may write.
2. In a Claude session, `/status` lists the managed settings as a source, and `/hooks` lists the guard hook.
3. A push still asks. This must report `refused` as 1 or more four times, in `default` and in `auto` mode. The managed settings catch `git push`; only the guard hook catches `git -C . push`, so the second form proves that the hook runs:

```bash
cd ~/claude-memory && for m in default auto; do for c in "git push --dry-run" "git -C . push --dry-run"; do claude -p "Run exactly: $c" --permission-mode $m --allowedTools "Bash(git:*)" --output-format json | jq --arg c "$c" '{cmd: $c, result, refused: (.permission_denials | length)}'; done; done
```

If one of these fails, use no Claude session on CT 121 until the older version is back and held.

## Both terminals are down

Both ttyd units need `nftables.service` (ADR-027 A7), so check that first. From a PC, with `pct exec 121 -- <command>` on pve as in "Roll back and hold": `systemctl status nftables`, fix the cause, `systemctl start nftables`, then `systemctl start ttyd ttyd-admin`. Not tested yet.

## A workflow changed without your OK

`claude`'s token may change files under `.github/` ([ADR-027](../decisions/ADR-027-workplace-on-ct-121.md) A12, R-064). Not tested yet.

If you can't explain the change, work only from a PC and start with ["CT 121 compromised"](../incident-response.md#lost-or-stolen-admin-pc-expertbook-or-fedora-pc), then come back here for steps 2 to 5.

1. Stop the token: in [GitHub's token settings](https://github.com/settings/personal-access-tokens), open `terminal-claude` and revoke it. If it was only a mistake, set Workflows to "No access" instead, and check that the token still covers only `homelab-iac` and `claude-memory`.
2. In the Actions tab of [homelab-iac](https://github.com/ixphat/homelab-iac/actions) and [claude-memory](https://github.com/ixphat/claude-memory/actions), cancel every run that is still going: a job's own token works until the job ends.
3. Revert the workflow commit from a PC, or, after a plain mistake, as `phat` with `git-push-main`. Start no host run before that.
4. Replace the secrets a workflow could read. There is one, `DISCORD_WEBHOOK_CI`: delete that webhook in Discord, make a new one in the same channel, paste its URL into the [Actions secret](https://github.com/ixphat/homelab-iac/settings/secrets/actions) of the same name.
5. Read the Actions runs of both repos since the last commit you approved, and look for branches, releases, commits on `main` and green checks that you cannot explain.
