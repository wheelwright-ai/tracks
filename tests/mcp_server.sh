#!/usr/bin/env bash
# B-100: tools/mcp_server.py answers initialize, tools/list and tools/call (validate_track, read_track).
# Falsifier: drop a tool, break the reply shape, or make a valid sample report invalid.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
S=samples/v4-session.jsonl
out=$(printf '%s\n' \
 '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"t","version":"0"}}}' \
 '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
 '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
 "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"tools/call\",\"params\":{\"name\":\"validate_track\",\"arguments\":{\"path\":\"$S\"}}}" \
 "{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"tools/call\",\"params\":{\"name\":\"read_track\",\"arguments\":{\"path\":\"$S\"}}}" \
 '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"validate_track","arguments":{"path":"nope.jsonl"}}}' \
 '{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"get_prompt","arguments":{}}}' \
 '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"list_samples","arguments":{}}}' \
 | timeout 20 python3 -B tools/mcp_server.py </dev/stdin) || { echo "server failed" >&2; exit 1; }
printf '%s\n' "$out" | python3 -B -c '
import json, sys
r = {m["id"]: m for m in map(json.loads, sys.stdin.read().splitlines())}
assert sorted(r) == [1, 2, 3, 4, 5, 6, 7], sorted(r)
assert r[1]["result"]["serverInfo"]["name"] and "tools" in r[1]["result"]["capabilities"]
names = {t["name"] for t in r[2]["result"]["tools"]}
assert names == {"validate_track", "read_track", "get_prompt", "list_samples",
                 "get_spec", "track_open_items", "save_track"}, names
v = r[3]["result"]; assert not v["isError"] and v["content"][0]["text"].startswith("OK"), v
t = json.loads(r[4]["result"]["content"][0]["text"]); assert t[0]["event"] == "session_start" and len(t) > 1
assert r[5]["result"]["isError"] is True
# B-122: get_prompt returns the latest prompt file; list_samples names the samples.
# Falsifier: return another prompt, or omit a sample file.
want = open("prompts/v4.0.0.md", encoding="utf-8").read()
g = r[6]["result"]; assert not g["isError"] and g["content"][0]["text"] == want, "get_prompt"
ls = r[7]["result"]["content"][0]["text"].splitlines()
assert "samples/v4-session.jsonl" in ls and len(ls) == 4, ls
print("mcp_server: OK")
' || { echo "mcp_server: FAILED" >&2; exit 1; }

# B-121: the README must tell the truth about the shipped server.
# Falsifier: remove the run command or a tool name from README.md, or bring back the roadmap wording.
grep -q 'python3 tools/mcp_server.py' README.md || { echo "README.md lacks the run command" >&2; exit 1; }
for t in validate_track read_track; do
  grep -q "\`$t\`" README.md || { echo "README.md does not name $t" >&2; exit 1; }
done
! grep -q 'Coming Soon — MCP' README.md || { echo "README.md still says MCP is coming soon" >&2; exit 1; }
