#!/usr/bin/env bash
# B-084: prove the CI workflow exists and calls the runner.
set -u
cd "$(dirname "$0")/.." || exit 2
fail=0
[ -f .github/workflows/tests.yml ] || { echo "FAIL: .github/workflows/tests.yml missing" >&2; fail=1; }
grep -q 'tests/run_all.sh' .github/workflows/tests.yml || { echo "FAIL: workflow does not call tests/run_all.sh" >&2; fail=1; }
grep -q 'pull_request' .github/workflows/tests.yml || { echo "FAIL: workflow lacks pull_request trigger" >&2; fail=1; }
bash tests/ci_workflow.sh
[ $fail -eq 0 ] && echo "PASS: CI workflow checks"
exit $fail
