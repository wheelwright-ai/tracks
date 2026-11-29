#!/usr/bin/env bash
# CI workflow test (B-084): .github/workflows/tests.yml must run tests/run_all.sh on push and
# pull_request, and install playwright (tests/viewer_drop.py imports it).
# Usage: bash tests/ci_workflow.sh
set -u
cd "$(dirname "$0")/.." || exit 2
f=.github/workflows/tests.yml
fail=0
chk() { if ! grep -Eq "$1" "$f" 2>/dev/null; then echo "FAIL: $f lacks: $2" >&2; fail=1; fi; }
[ -f "$f" ] || { echo "FAIL: $f missing" >&2; exit 1; }
chk '^[[:space:]]*push:' "push trigger"
chk '^[[:space:]]*pull_request:' "pull_request trigger"
chk 'run:[[:space:]]*bash tests/run_all\.sh' "a step running bash tests/run_all.sh"
chk 'pip install playwright' "playwright install"
[ -f tests/run_all.sh ] || { echo "FAIL: tests/run_all.sh missing" >&2; fail=1; }
[ $fail -eq 0 ] && echo "ci_workflow: ok"
exit $fail
