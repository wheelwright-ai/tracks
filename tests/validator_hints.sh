#!/usr/bin/env bash
# B-096: every failure line from the validator names its rule id and carries a one-line "fix:" hint.
# Runs the validator on every tests/fixtures/R*-b*.jsonl (R01-badname, Rnn-broken) and fails if the
# output is missing the rule id, or any output line that names a problem lacks "fix:".
# Falsifier: delete a HINTS entry or the hint suffix in tools/validate_track.py and this goes red.
# Usage: bash tests/validator_hints.sh
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
shopt -s nullglob
fail=0; n=0
for f in tests/fixtures/R*-b*.jsonl; do
  id=$(basename "$f" | cut -d- -f1)
  n=$((n+1))
  out=$(python3 -B tools/validate_track.py --check-name "$f" 2>&1)
  grep -q "\[$id\]" <<<"$out" || { echo "FAIL: $f output lacks [$id]" >&2; fail=1; }
  grep -q 'fix:' <<<"$out" || { echo "FAIL: $f output has no fix: hint" >&2; fail=1; }
  while IFS= read -r line; do
    grep -q 'fix: ..' <<<"$line" || { echo "FAIL: $f line without fix: hint: $line" >&2; fail=1; }
  done < <(grep -E '\[R[0-9]+\]' <<<"$out")
done
[ "$n" -gt 0 ] || { echo "FAIL: no R*-b*.jsonl fixtures" >&2; exit 1; }
[ "$fail" -eq 0 ] && echo "PASS: $n broken fixtures each name their rule id and a fix: hint"
exit $fail
