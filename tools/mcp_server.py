#!/usr/bin/env python3
"""Read-only MCP server over stdio (newline-delimited JSON-RPC 2.0). B-100.

Tools: validate_track(path), read_track(path), get_prompt(), list_samples(),
get_spec(), track_open_items(path). Reuses tools/validate_track.py and tools/stranded_ideas.py.
Usage: python3 tools/mcp_server.py   (reads requests on stdin, writes replies on stdout)
Standard library only.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_track  # noqa: E402
from stranded_ideas import stranded  # noqa: E402

PROTOCOL = "2024-11-05"
PATH_SCHEMA = {"type": "object", "properties": {"path": {"type": "string"}},
               "required": ["path"]}
TOOLS = [
    {"name": "validate_track",
     "description": "Validate a Track .jsonl file against spec/track-format.md.",
     "inputSchema": PATH_SCHEMA},
    {"name": "get_prompt",
     "description": "Return the text of the latest prompt (the row marked latest in prompts/README.md).",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "list_samples",
     "description": "List the sample track files in samples/.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "read_track",
     "description": "Read a Track .jsonl file and return its parsed lines.",
     "inputSchema": PATH_SCHEMA},
    {"name": "get_spec",
     "description": "Return the full text of the format spec, spec/track-format.md.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "track_open_items",
     "description": "List the open items of the last point in a Track that has an open list, "
                    "leaving out intentional ones.",
     "inputSchema": PATH_SCHEMA},
]


def text(s, error=False):
    return {"content": [{"type": "text", "text": s}], "isError": error}


MAX_BYTES = 1_000_000  # B-120: size cap for any file the tools will open


def refuse(path):
    """Return an error result unless path is a regular .jsonl file under the cap.

    The message never echoes the path (B-120)."""
    if not isinstance(path, str) or not path.lower().endswith(".jsonl"):
        return text("refused: not a .jsonl track file", True)
    try:
        if not os.path.isfile(path):
            return text("refused: not a regular file", True)
        if os.path.getsize(path) > MAX_BYTES:
            return text(f"refused: file larger than {MAX_BYTES} bytes", True)
    except OSError:
        return text("refused: file not readable", True)
    return None


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def latest_prompt_file():
    """File named in the prompts/README.md table row marked latest, or None."""
    try:
        with open(os.path.join(ROOT, "prompts", "README.md"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("|") and "**latest" in line:
                    m = re.search(r"\]\(([\w.\-]+\.md)\)", line)
                    return m.group(1) if m else None
    except OSError:
        pass
    return None


def get_prompt():
    name = latest_prompt_file()
    if not name:
        return text("no latest prompt found", True)
    try:
        with open(os.path.join(ROOT, "prompts", name), encoding="utf-8") as f:
            return text(f.read())
    except OSError:
        return text("latest prompt not readable", True)


def get_spec():
    try:
        with open(os.path.join(ROOT, "spec", "track-format.md"), encoding="utf-8", newline="") as f:
            return text(f.read())
    except (OSError, ValueError):
        return text("spec not readable", True)


def track_open_items(path):
    try:
        rows = stranded(path)
    except (OSError, ValueError) as e:  # ValueError covers non-UTF-8 bytes
        return text(f"cannot read: {type(e).__name__}", True)
    return text(json.dumps([{"line": n, "status": s, "item": i} for n, s, i in rows]))


def list_samples():
    d = os.path.join(ROOT, "samples")
    try:
        names = sorted(n for n in os.listdir(d) if n.endswith(".jsonl"))
    except OSError:
        names = []
    return text("\n".join("samples/" + n for n in names))


def call(name, args):
    if name == "get_prompt":
        return get_prompt()
    if name == "list_samples":
        return list_samples()
    if name == "get_spec":
        return get_spec()
    if name not in ("validate_track", "read_track", "track_open_items"):
        return None
    path = args.get("path")
    bad = refuse(path)
    if bad:
        return bad
    if name == "track_open_items":
        return track_open_items(path)
    if name == "validate_track":
        problems = validate_track.validate(path)
        return text("\n".join(problems) if problems else f"OK  {path}", bool(problems))
    if name == "read_track":
        try:
            with open(path, encoding="utf-8") as f:
                lines = [json.loads(l) for l in f if l.strip()]
        except (OSError, ValueError) as e:
            return text(f"cannot read: {type(e).__name__}", True)
        return text(json.dumps(lines))
    return None


def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:
        return None  # notification
    err = None
    if method == "initialize":
        res = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
               "serverInfo": {"name": "tracks", "version": "0.1.0"}}
    elif method == "ping":
        res = {}
    elif method == "tools/list":
        res = {"tools": TOOLS}
    elif method == "tools/call":
        p = msg.get("params") or {}
        res = call(p.get("name"), p.get("arguments") or {})
        if res is None:
            err = {"code": -32602, "message": f"unknown tool {p.get('name')!r}"}
    else:
        err = {"code": -32601, "message": f"method not found: {method}"}
    out = {"jsonrpc": "2.0", "id": mid}
    out.update({"error": err} if err else {"result": res})
    return out


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
            out = handle(msg) if isinstance(msg, dict) else None
        except ValueError:
            out = {"jsonrpc": "2.0", "id": None,
                   "error": {"code": -32700, "message": "parse error"}}
        if out:
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
