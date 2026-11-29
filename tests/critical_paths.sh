#!/usr/bin/env bash
# B-011: closeout gate. Wraps the same checks as tests/run_all.sh.
set -u
bash tests/run_all.sh </dev/null
exit $?
