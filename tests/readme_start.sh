#!/usr/bin/env bash
# Start-here walkthrough test (B-083).
# 1. Every relative markdown link in README.md and prompts/README.md must resolve to a file or directory.
#    Out of scope (skipped): http(s)/mailto links, pure #anchors, links inside code fences or inline code,
#    and links that climb out of the repo (e.g. ../framework/..., a sibling checkout not in this repo).
# 2. The commands the README "Start here" section quotes must run: validate_track.py on the sample, and the
#    viewer/server files it points at must exist. serve.py is not started (it is a server); it is only compiled.
# Usage: bash tests/readme_start.sh
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
fail=0

python3 -B - README.md prompts/README.md </dev/null <<'PY'
import os, re, sys
root = os.getcwd()
bad = 0
total = 0
for f in sys.argv[1:]:
    base = os.path.dirname(os.path.join(root, f))
    infence = False
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        if line.lstrip().startswith("```"):
            infence = not infence
            continue
        if infence:
            continue
        line = re.sub(r"``[^`]*``|`[^`\n]*`(?!\()", "", line) if False else line
        for m in re.finditer(r"\]\(([^)\s]+)\)", line):
            t = m.group(1)
            if re.match(r"^(https?:|mailto:|#)", t):
                continue
            t = t.split("#")[0].split("?")[0]
            if not t:
                continue
            p = os.path.normpath(os.path.join(base, t))
            if not (p == root or p.startswith(root + os.sep)):
                print(f"skip (outside repo): {f}:{n} {t}")
                continue
            total += 1
            if not os.path.exists(p):
                print(f"BROKEN LINK: {f}:{n} -> {t}", file=sys.stderr)
                bad += 1
print(f"checked {total} relative links in {len(sys.argv)-1} files, {bad} broken")
sys.exit(1 if bad else 0)
PY
[ $? -eq 0 ] || fail=1

# Start here commands
echo "== validate_track.py on the sample"
python3 -B tools/validate_track.py samples/coding-session.jsonl </dev/null || { echo "FAILED: validate sample" >&2; fail=1; }
python3 -B tools/validate_track.py samples/*.jsonl </dev/null || { echo "FAILED: validate samples/*.jsonl" >&2; fail=1; }
for f in serve.py viewer/index.html spec/track-format.md prompts/closing-request.md; do
  [ -f "$f" ] || { echo "MISSING: $f" >&2; fail=1; }
done
python3 -B -c "import ast,sys; ast.parse(open('serve.py').read())" </dev/null || { echo "FAILED: serve.py does not parse" >&2; fail=1; }

[ $fail -eq 0 ] && echo "readme_start: PASS" || echo "readme_start: FAIL" >&2
exit $fail
