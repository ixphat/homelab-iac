#!/usr/bin/env bash
# A-06: every vault file blob in every commit of a range must start with $ANSIBLE_VAULT, not only the tip.
# Prints commit SHA, path and ok/PLAINTEXT only, never file contents. Exit 1 on any plaintext blob.
# Usage: scripts/vault-encrypted-check.sh <git rev-list range...>   e.g. HEAD (all history) or origin/main..HEAD
set -euo pipefail
[ $# -gt 0 ] || { echo "usage: $0 <rev-list range>" >&2; exit 2; }
vault_re='(^|/)vault\.ya?ml$' # ansible-vault files in this repo are named vault.yml
fail=0 n=0
commits=$(git rev-list "$@") # own line: a bad range must stop the check (set -e), not pass with 0 commits
for c in $commits; do
  # -m: merges too; --root: first commit; d excluded: a deleted file has no blob to check
  while IFS= read -r path; do
    [[ $path =~ $vault_re ]] || continue
    n=$((n + 1))
    # shellcheck disable=SC2016 # the literal header text, not a variable
    if [ "$(git cat-file blob "$c:$path" | head -c 14)" = '$ANSIBLE_VAULT' ]; then
      echo "vault-check: ${c:0:12} $path ok"
    else
      echo "::error::vault-check: ${c:0:12} $path PLAINTEXT"
      fail=1
    fi
  done < <(git diff-tree -r -m --root --no-commit-id --name-only --diff-filter=d --no-renames "$c" | sort -u)
done
echo "vault-check: $n vault blob(s) in range, fail=$fail"
exit "$fail"
