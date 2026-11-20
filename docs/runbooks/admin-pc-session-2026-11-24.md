# Admin PC session 2026-11-24 (Fedora PC, fish)

Goal: the Fedora PC works with the new `ops` password (E-083) and its SSH passphrase comes from rbw (ADR-005); then append the Fedora line to E-087. Commands below are fish-safe: anything with bash syntax sits inside `bash -c '…'`. Unlock rbw only while no Claude Code task runs, and lock it right after (R-028).

## 1. Pull and re-login to rbw

The `ops` master password changed on 2026-11-20, so the local rbw copy is stale: purge it and log in again (master password + TOTP).

```fish
cd ~/homelab-iac && git pull --ff-only && rbw purge && rbw login && rbw sync && rbw list | grep -c '^homelab-'; rbw lock
```

- Expect: fast-forward to the latest main; `rbw login` accepts the new password; the count prints `7`.
- Stop if: login fails (check `rbw config show` points at the Vaultwarden URL and the `ops` account; never paste either into the chat), or the count is not 7 (compare names with docs/runbooks/rbw.md, item names only).

## 2. SSH passphrase from rbw, access test

### 2a. Item names and key fingerprint

```fish
cd ~/homelab-iac && set -Ux HOMELAB_RBW_SSH_ITEM homelab-ssh-fedora && set -Ux HOMELAB_RBW_TOKEN_ITEM homelab-pve-token-fedora && ssh-keygen -lf ~/.ssh/id_ed25519.pub
```

- Expect: `256 SHA256:k/kx3ZL8… phat@fedora (ED25519)`.
- Stop if: the fingerprint starts differently (wrong key file; every host only knows `k/kx3ZL8…` for this PC, E-085).

### 2b. rbw-ssh-add, 8 hosts, pve sudo

```fish
cd ~/homelab-iac && rbw unlock && ssh-agent bash -c 'scripts/rbw-ssh-add && ssh-add -l && for h in phat@pve.tail35e118.ts.net root@192.168.1.1{3..8} phat@192.168.1.20; do ssh -o BatchMode=yes "$h" true && echo "OK $h" || echo "FAIL $h"; done; scripts/rbw-pve-sudo "id -u"'; rbw lock
```

- Expect: `Identity added: … (phat@fedora)`, `Lifetime set to 00:30:00`; `ssh-add -l` shows `SHA256:k/kx3ZL8…`; 8 lines `OK …` (pve, CT 113–118, VM 120); last line `0`. No passphrase or sudo prompt.
- Stop if: `rbw-ssh-add` fails (one wrong passphrase and it gives up: check `homelab-ssh-fedora` against paper section C, test with a typed `ssh-add`, fix the item, `rbw sync`); any `FAIL` (a host-key prompt counts as FAIL under BatchMode: connect once by hand and compare the key); `rbw-pve-sudo` prints anything but `0` (`homelab-pve-sudo` stale: `rbw sync`).

## 3. Ansible check from this PC

Gatus needs the pinned build on this controller first:

```fish
cd ~/homelab-iac && bash -c 'test "$(sha256sum < build/gatus | cut -d" " -f1)" = "$(sed -n "s/^gatus_sha256: \([0-9a-f]*\).*/\1/p" ansible/roles/gatus/defaults/main.yml)" && echo MATCH || echo MISMATCH'
```

- Expect: `MATCH`. If `MISMATCH` or no file: run `scripts/build-gatus.sh` twice (hashes must match, R-031), then repeat.

```fish
cd ~/homelab-iac/ansible && rbw unlock && ssh-agent bash -c '../scripts/rbw-ssh-add && ansible-playbook services.yml --limit gatus --vault-password-file ../scripts/rbw-vault-pass --check --diff'; rbw lock
```

- Expect: `PLAY RECAP` for gatus with `unreachable=0 failed=0` (`changed` should be 0; anything else: stop and show the diff in the chat).
- Stop if: the vault password is refused (`homelab-ansible-vault` stale: `rbw sync`).

## 4. Evidence

Append a line to E-087 in docs/evidence-log.md (append-only): date, Fedora PC (fish), steps 1–3, fingerprint prefix `SHA256:k/kx3ZL8…`, 8/8 OK, `id -u` = `0`, the gatus recap. Remove "Fedora PC test pending" only by appending "Fedora PC tested 2026-11-24", never by editing the old text.
