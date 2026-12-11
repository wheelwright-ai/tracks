#!/usr/bin/env bash
# B-120: read_track and validate_track refuse anything that is not a regular .jsonl file under the size cap.
# Falsifier: let a non-.jsonl file (.env.template), a directory or an oversize file through, or echo the path in the error.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
BIG="$(mktemp -d)/big.jsonl"
export BIG
head -c 1100000 /dev/zero | tr '\0' ' ' > "$BIG"
python3 -B -c '
import json, os, subprocess, sys
cases = [".env.template", "README.md", "samples", "/etc/passwd", "no-such.jsonl", os.environ["BIG"]]
reqs = []
i = 0
for tool in ("read_track", "validate_track"):
    for p in cases:
        i += 1
        reqs.append({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                     "params": {"name": tool, "arguments": {"path": p}}})
reqs.append({"jsonrpc": "2.0", "id": 99, "method": "tools/call",
             "params": {"name": "read_track", "arguments": {"path": "samples/v4-session.jsonl"}}})
inp = "\n".join(map(json.dumps, reqs)) + "\n"
out = subprocess.run([sys.executable, "-B", "tools/mcp_server.py"], input=inp, capture_output=True, text=True, timeout=30).stdout
r = {m["id"]: m["result"] for m in map(json.loads, out.splitlines())}
n = 0
for tool in ("read_track", "validate_track"):
    for p in cases:
        n += 1
        res = r[n]
        assert res["isError"] is True, (tool, p, res)
        assert p not in res["content"][0]["text"], (tool, p, "path echoed")
assert r[99]["isError"] is False
print("mcp_safety: OK")
' || { echo "mcp_safety: FAILED" >&2; exit 1; }
