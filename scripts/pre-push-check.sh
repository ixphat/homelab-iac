#!/usr/bin/env bash
# Checks the tip commit of a push (run by hooks/pre-push); gitleaks and the vault check also cover every commit in the range.
# Any failure stops the push.
# Runs in a temporary worktree of that commit, so uncommitted files can't hide or cause a failure.
# Manual run: scripts/pre-push-check.sh HEAD origin/main..HEAD
set -euo pipefail
# B-73: git exports GIT_DIR to a hook run from a linked worktree; the fixture tests would then write into this repo (INC-005)
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR
commit=$1
range=${2:-$1} # commits for gitleaks and the vault check (git log syntax)

for tool in python3 ansible-lint shellcheck gitleaks tofu conftest jq script; do
  command -v "$tool" >/dev/null || { echo "pre-push: $tool not found, push refused (see CLAUDE.md)" >&2; exit 1; }
done
# F-08: same conftest as CI (.github/workflows/security.yml), or Rego results may differ
grep -qx 'Conftest: 0.71.1' <<<"$(conftest --version)" || { echo "pre-push: conftest is not 0.71.1, push refused (see CLAUDE.md)" >&2; exit 1; }
# A-37: same gitleaks as CI, or the secret rules may differ
[ "$(gitleaks version)" = 8.30.1 ] || { echo "pre-push: gitleaks is not 8.30.1, push refused (see CLAUDE.md)" >&2; exit 1; }

root=$(git rev-parse --show-toplevel)
wt=$(mktemp -d)
trap 'git -C "$root" worktree remove --force "$wt" 2>/dev/null || rm -rf "$wt"' EXIT
git -C "$root" worktree add -q --detach "$wt" "$commit"
cd "$wt"

step() { echo "pre-push: $*" >&2; }
step "vault.yml header"
# shellcheck disable=SC2016 # the literal header text, not a variable
[ "$(head -c 14 ansible/group_vars/all/vault.yml)" = '$ANSIBLE_VAULT' ] || { echo "vault.yml is not encrypted" >&2; exit 1; }
step "vault files encrypted in every commit of $range"
# shellcheck disable=SC2086 # range is git log syntax, several words
scripts/vault-encrypted-check.sh $range
step "generators --check"
for gen in software-inventory evidence-index roadmap compliance-sync; do python3 "scripts/$gen.py" --check; done
step "tailscale policy"
python3 scripts/tailscale-policy-check.py
step "policy (conftest)"
scripts/policy-check.sh
step "context size"
scripts/context-size-check.sh
step "shellcheck"
shellcheck scripts/*.sh hooks/pre-push
step "guard hook, reviewer hook, scan gate, vault check, comment constraint, CM-01 guard, upgrade verdict and git env tests"
scripts/test-guard-bash.sh
scripts/test-reviewer-bash.sh
scripts/test-scan-gate.sh
scripts/test-vault-encrypted-check.sh
scripts/test-comment-constraints.sh
scripts/test-cm01-guard.sh
scripts/test-upgrade-result.sh
scripts/test-git-env.sh
scripts/test-host-run-check.sh
python3 scripts/comment-ratchet.py
scripts/test-comment-ratchet.sh
python3 scripts/gen-repo-tree.py --check
if command -v d2 >/dev/null; then scripts/render-diagram.sh --check; else echo "pre-push: WARN d2 not found, diagram check skipped (CI still checks)" >&2; fi
python3 scripts/check-md-links.py
python3 scripts/check-doc-names.py
scripts/test-gen-repo-tree.sh
scripts/test-check-md-links.sh
python3 scripts/dashboards.py --check
scripts/test-dashboards.sh
step "fish -n"
# fish is optional on an admin PC (ExpertBook has none); CI always runs this step
if command -v fish >/dev/null; then
  for f in scripts/fish/*.fish; do fish -n "$f"; done
else
  echo "pre-push: WARN fish not found, fish -n skipped (CI still checks)" >&2
fi
step "tofu fmt"
tofu -chdir=terraform fmt -check -recursive
step "homelab-check results and Discord text (B-76)"
scripts/test-homelab-check.sh
step "Seafile dump check and sign-out (B-140)"
scripts/test-seafile-scripts.sh
step "look and channel of every Discord sender (B-134)"
scripts/test-alert-look.py
step "n8n workflow: allowed nodes, no credential, control numbers (ADR-015)"
python3 scripts/n8n-workflow-check.py
python3 scripts/test-n8n-workflow-check.py
python3 scripts/control-map.py --check
step "ansible-lint (production)"
(cd ansible && ansible-lint --profile production -q)
step "gitleaks on $range"
gitleaks git --redact --no-banner --log-opts="$range" .
step "all checks passed for $(git rev-parse --short HEAD)"
