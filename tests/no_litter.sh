#!/usr/bin/env bash
# No cache litter (B-099): run the suite and pytest in a throwaway copy of the
# tree; fail if any __pycache__ or .pytest_cache directory exists afterwards,
# or already exists in the real tree. Falsifier: a check that writes bytecode.
# Usage: bash tests/no_litter.sh
set -u
cd "$(dirname "$0")/.." || exit 2
[ -n "${NO_LITTER_INNER:-}" ] && { echo "no_litter: skipped inside the throwaway copy"; exit 0; }
export PYTHONDONTWRITEBYTECODE=1
fail=0
real=$(find . -path ./.git -prune -o \( -name __pycache__ -o -name .pytest_cache \) -print)
if [ -n "$real" ]; then echo "LITTER in tree:" >&2; echo "$real" >&2; fail=1; fi
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
tar --exclude=./.git -cf - . | tar -xf - -C "$tmp"
( cd "$tmp" && git init -q && git add -A && git -c user.name=t -c user.email=t@t -c commit.gpgsign=false commit -q -m copy ) >/dev/null 2>&1
export NO_LITTER_INNER=1
( cd "$tmp" && bash tests/run_all.sh </dev/null >"$tmp/.run.log" 2>&1 ) || { echo "suite failed in copy" >&2; tail -20 "$tmp/.run.log" >&2; fail=1; }
( cd "$tmp" && python3 -B -m pytest -q -p no:cacheprovider tests </dev/null >"$tmp/.pt.log" 2>&1 ) || { echo "pytest failed in copy" >&2; tail -20 "$tmp/.pt.log" >&2; fail=1; }
after=$(find "$tmp" \( -name __pycache__ -o -name .pytest_cache \) -print)
if [ -n "$after" ]; then echo "LITTER after run:" >&2; echo "$after" >&2; fail=1; fi
[ $fail -eq 0 ] && echo "no_litter: clean" || exit 1
