#!/usr/bin/env bash
# B-016: the MCP server's get_spec and track_open_items tools answer over stdio and refuse bad paths.
# Falsifier: alter the spec text, report an earlier or intentional item, error on an empty result,
# or echo a refused or unreadable path.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
python3 -B -c '
import json, os, subprocess, sys, tempfile

def write(d, name, data):
    p = os.path.join(d, name)
    with open(p, "wb") as f:
        f.write(data)
    return p

def track(d, name, *points):
    return write(d, name, "".join(json.dumps(p) + "\n" for p in points).encode())

with tempfile.TemporaryDirectory() as d:
    early = {"open": [{"item": "old idea", "status": "open"}]}
    full = track(d, "full.jsonl", early,
                 {"open": [{"item": "ship it", "status": "blocked"},
                           {"item": "later on purpose", "status": "intentional"},
                           {"item": "no status"}]},
                 {"event": "no open list here"})
    none = [
        track(d, "nolist.jsonl", {"event": "session_start"}),
        track(d, "cleared.jsonl", early, {"open": []}),
        track(d, "planned.jsonl", {"open": [{"item": "planned", "status": "intentional"}]}),
    ]
    bad = [
        write(d, "notes.txt", b"{}\n"),
        write(d, "binary.jsonl", b"\xff\xfe\n"),
        os.path.join(d, "missing.jsonl"),
    ]
    locked = track(d, "locked.jsonl", early)
    os.chmod(locked, 0)
    if not os.access(locked, os.R_OK):  # root can read it anyway
        bad.append(locked)

    calls = [("get_spec", {})]
    calls += [("track_open_items", {"path": p}) for p in [full] + none + bad]
    reqs = [{"jsonrpc": "2.0", "id": 0, "method": "tools/list"}]
    reqs += [{"jsonrpc": "2.0", "id": i, "method": "tools/call",
              "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls, 1)]
    out = subprocess.run([sys.executable, "-B", "tools/mcp_server.py"],
                         input="".join(json.dumps(q) + "\n" for q in reqs),
                         capture_output=True, text=True, timeout=30).stdout
    r = {m["id"]: m["result"] for m in map(json.loads, out.splitlines())}
    assert sorted(r) == list(range(len(reqs))), sorted(r)

    schemas = {t["name"]: t["inputSchema"] for t in r[0]["tools"]}
    assert not schemas["get_spec"].get("required"), schemas["get_spec"]
    assert schemas["track_open_items"]["required"] == ["path"], schemas["track_open_items"]

    with open("spec/track-format.md", "rb") as f:
        want = f.read()
    assert r[1]["isError"] is False and r[1]["content"][0]["text"].encode() == want, "get_spec"

    def items(i):
        assert r[i]["isError"] is False, r[i]
        return json.loads(r[i]["content"][0]["text"])

    assert items(2) == [{"line": 2, "status": "blocked", "item": "ship it"},
                        {"line": 2, "status": "unknown", "item": "no status"}], items(2)
    for i in range(3, 3 + len(none)):
        assert items(i) == [], (i, items(i))
    for i, p in enumerate(bad, 3 + len(none)):
        msg = r[i]["content"][0]["text"]
        assert r[i]["isError"] is True, (p, r[i])
        assert p not in msg and os.path.basename(p) not in msg and d not in msg, (p, msg)
print("mcp_read: OK")
' || { echo "mcp_read: FAILED" >&2; exit 1; }

for t in get_spec track_open_items; do
  grep -q "\`$t\`" README.md || { echo "README.md does not name $t" >&2; exit 1; }
done
