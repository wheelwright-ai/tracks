#!/usr/bin/env bash
# B-025: tools/validate_track.py --json prints machine-readable results, one entry per problem.
# 1. A valid sample: exit 0 and JSON with ok true and an empty problems list.
# 2. A broken fixture (R05: session_start lacks string session_id, provider, model): exit non-zero,
#    JSON with ok false, and a problem with rule "R05" and an integer line number >= 1.
# Falsifier: remove the --json branch in tools/validate_track.py (text output is not JSON) or
# drop the rule/line fields from a problem, and this goes red.
# Usage: bash tests/validate_json.sh
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
fail=0
tmp=$(mktemp) || exit 2
trap 'rm -f "$tmp"' EXIT

# 1. valid sample
python3 -B tools/validate_track.py --json samples/coding-session.jsonl </dev/null >"$tmp"
rc=$?
if [ "$rc" -ne 0 ]; then echo "FAIL: valid sample exit $rc, want 0" >&2; fail=1; fi
python3 -B -I -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
assert d["ok"] is True, d
assert d["problems"] == [], d
' "$tmp" || { echo "FAIL: valid sample JSON is not ok with empty problems" >&2; cat "$tmp" >&2; fail=1; }

# 2. broken fixture
python3 -B tools/validate_track.py --json tests/fixtures/R05-broken.jsonl </dev/null >"$tmp"
rc=$?
if [ "$rc" -eq 0 ]; then echo "FAIL: broken fixture exit 0, want non-zero" >&2; fail=1; fi
python3 -B -I -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
assert d["ok"] is False, d
r5 = [p for p in d["problems"] if p["rule"] == "R05"]
assert r5, d
for p in d["problems"]:
    for k in ("file", "line", "rule", "message", "fix"):
        assert k in p, (k, p)
assert all(isinstance(p["line"], int) and p["line"] >= 1 for p in r5), r5
' "$tmp" || { echo "FAIL: broken fixture JSON lacks an R05 problem with a line number" >&2; cat "$tmp" >&2; fail=1; }

[ "$fail" -eq 0 ] && echo "PASS: --json exits 0 with ok true on a valid sample; broken fixture gives R05 with a line number"
exit $fail
