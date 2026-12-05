#!/usr/bin/env bash
# B-097: guards B-089. .claude/settings.json permissions.allow must not pre-approve
# git push or any scripts/ path, and the force-push deny entries must be present.
# Falsifier: add "Bash(git push:*)" or "Bash(bash scripts/x.sh)" to allow, or drop a force-push deny entry.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
python3 -B - .claude/settings.json <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))
perm = s.get("permissions", {})
bad = 0
for e in perm.get("allow", []):
    if "git push" in e or "scripts/" in e:
        print(f"forbidden allow entry: {e}", file=sys.stderr); bad = 1
deny = perm.get("deny", [])
for need in ("Bash(git push --force*)", "Bash(git push -f*)"):
    if need not in deny:
        print(f"missing deny entry: {need}", file=sys.stderr); bad = 1
if not bad:
    print("settings_allowlist: OK")
sys.exit(bad)
PY
