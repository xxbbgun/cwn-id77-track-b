#!/usr/bin/env bash
# TC-SEC-1 · NFR-09/10: no token, key, .env, storage state or hidden-eval image in ANY branch.
# Usage: bash hw/test/check_secrets.sh   (exit 0 = clean)
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"
fail=0
refs=$(git for-each-ref --format='%(refname)' refs/heads refs/remotes | grep -v '/HEAD$')
for r in $refs; do
  files=$(git ls-tree -r --name-only "$r")
  bad=$(echo "$files" | grep -E '(^|/)\.env$|storage[-_]?state.*\.json$|hw_apikey\.conf$|hidden_eval/.*\.(jpg|jpeg|png)$|\.pem$' || true)
  [ -n "$bad" ] && { echo "FAIL $r forbidden file: $bad"; fail=1; }
  hits=$(git grep -nIE 'github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----' "$r" -- . ':!hw/test/check_secrets.sh' || true)
  [ -n "$hits" ] && { echo "FAIL $r secret-like text:"; echo "$hits" | cut -c1-160; fail=1; }
  echo "checked $r ($(echo "$files" | wc -l | tr -d ' ') files)"
done
[ $fail -eq 0 ] && echo "RESULT clean" || echo "RESULT FAIL"
exit $fail
