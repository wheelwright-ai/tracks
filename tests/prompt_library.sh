#!/usr/bin/env bash
# B-095: the variants table in prompts/README.md is intact.
# Each row names an existing prompt file and a sample that validates;
# exactly one row is marked latest, and it is v4.0.0.
# Falsifier: rename a prompt or sample, add a second "latest" row, or move latest off v4.0.0.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
fail=0; rows=0; latest=0; latest_ver=""
while IFS='|' read -r _ variant file version status sample _; do
  file=$(sed -E 's/.*\]\(([^)]*)\).*/\1/' <<<"$file")
  sample=$(sed -E 's/.*\]\(([^)]*)\).*/\1/' <<<"$sample")
  version=$(echo "$version" | xargs)
  rows=$((rows+1))
  [ -f "prompts/$file" ] || { echo "missing prompt file: prompts/$file" >&2; fail=1; }
  if [ -f "prompts/$sample" ]; then
    python3 -B tools/validate_track.py "prompts/$sample" >/dev/null || { echo "sample invalid: $sample" >&2; fail=1; }
  else echo "missing sample: prompts/$sample" >&2; fail=1; fi
  if grep -qi 'latest' <<<"$status"; then latest=$((latest+1)); latest_ver="$version"; fi
done < <(grep -E '^\| .*\]\(' prompts/README.md)
[ "$rows" -ge 1 ] || { echo "no table rows found" >&2; fail=1; }
[ "$latest" -eq 1 ] || { echo "expected exactly 1 latest row, found $latest" >&2; fail=1; }
case "$latest_ver" in 4.0.0|v4.0.0) ;; *) echo "latest is '$latest_ver', want v4.0.0" >&2; fail=1;; esac
[ $fail -eq 0 ] && echo "prompt_library: OK ($rows rows, latest v4.0.0)"
exit $fail
