#!/usr/bin/env bash
# B-026: the MCP save_track tool writes a valid, correctly named Track or nothing at all.
# Falsifier: write on a bad list, overwrite an existing file, escape dir through provider, or echo dir in an error.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
timeout 60 python3 -B -c '
import json, os, subprocess, sys, tempfile

def save(args):
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": "save_track", "arguments": args}}
    out = subprocess.run([sys.executable, "-B", "tools/mcp_server.py"], input=json.dumps(req) + "\n",
                         capture_output=True, text=True, timeout=30).stdout
    res = json.loads(out)["result"]
    return res["isError"], res["content"][0]["text"]

def point(turn, **extra):
    p = {"turn": turn, "ts": "2026-03-04T05:0%d:00Z" % turn, "phase": "execution", "focus": "f",
         "action": "a", "thinking": "One. Two. Three.", "activity": ["x"]}
    p.update(extra)
    return p

def args(d, points, **extra):
    a = {"dir": d, "session_id": "s1", "provider": "Anthropic", "model": "claude-x.1", "points": points}
    a.update(extra)
    return a

def read(path):
    with open(path, "rb") as f:
        return f.read()

def refused(d, a, word):
    err, msg = save(a)
    assert err and word in msg, (word, msg)
    assert d not in msg, "dir echoed"
    assert os.listdir(d) == [], os.listdir(d)

with tempfile.TemporaryDirectory() as root:
    good = os.path.join(root, "good")
    os.mkdir(good)
    pts = [point(1), point(2, open=[{"item": "i", "status": "deferred"}])]
    a = args(good, pts, summary="done", mode="active-collection")
    err, msg = save(a)
    name = "WAI_Track-20260304-0501-Anthropic-claude-x.1.jsonl"
    assert not err and json.loads(msg) == {"name": name, "points": 2}, msg
    assert os.listdir(good) == [name], os.listdir(good)
    path = os.path.join(good, name)
    v = subprocess.run([sys.executable, "-B", "tools/validate_track.py", "--check-name", path],
                       capture_output=True, text=True, timeout=30)
    assert v.returncode == 0, v.stdout
    end = json.loads(read(path).splitlines()[-1])
    assert end == {"event": "session_end", "ts": pts[-1]["ts"], "total_turns": 2,
                   "summary": "done", "unresolved_count": 1}, end

    # a second identical save is refused and the first file is unchanged
    before = read(path)
    err, msg = save(a)
    assert err and good not in msg, msg
    assert read(path) == before and os.listdir(good) == [name]

    bad = os.path.join(root, "bad")
    os.mkdir(bad)
    nothinking = point(1)
    del nothinking["thinking"]
    refused(bad, args(bad, [nothinking]), "R08")
    nots = point(1)
    del nots["ts"]
    refused(bad, args(bad, [nots]), "R10")
    refused(bad, args(bad, []), "points")
    refused(bad, args(bad, [1]), "points")
    refused(bad, args(bad, [point(1)], provider=""), "provider")
    refused(bad, args(bad, [point(1, focus="x" * 1100000)]), "larger")
    refused(bad, args(bad, [point(1, open=[{"item": "i", "status": []}])]), "could not validate")
    refused(bad, args(bad, [point(1, phase=bad)]), "R11")
    err, msg = save(args(os.path.join(root, "missing"), [point(1)]))
    assert err and root not in msg and not os.path.exists(os.path.join(root, "missing")), msg

    # a provider containing ../ cannot write outside dir
    inner = os.path.join(root, "outer", "inner")
    os.makedirs(inner)
    err, msg = save(args(inner, [point(1)], provider="../../x", model="../m"))
    assert not err, msg
    assert os.listdir(inner) == [json.loads(msg)["name"]], os.listdir(inner)
    assert os.listdir(os.path.join(root, "outer")) == ["inner"]
    assert sorted(os.listdir(root)) == ["bad", "good", "outer"], os.listdir(root)
print("mcp_save: OK")
' </dev/null || { echo "mcp_save: FAILED" >&2; exit 1; }
