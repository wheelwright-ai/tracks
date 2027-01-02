#!/usr/bin/env python3
"""MCP server over stdio (newline-delimited JSON-RPC 2.0). B-100, B-026.

Tools: validate_track(path), read_track(path), get_prompt(), list_samples(),
get_spec(), track_open_items(path), save_track(dir, session_id, provider, model,
points, mode?, summary?). save_track is the only tool that writes. Reuses tools/validate_track.py and tools/stranded_ideas.py.
Usage: python3 tools/mcp_server.py   (reads requests on stdin, writes replies on stdout)
Standard library only.
"""
import json
import os
import re
import sys
import tempfile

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
    {"name": "save_track",
     "description": "Validate points and save them as a new, correctly named Track file in an "
                    "existing directory. Never overwrites a file; writes nothing if invalid.",
     "inputSchema": {"type": "object",
                     "properties": {"dir": {"type": "string"},
                                    "session_id": {"type": "string"},
                                    "provider": {"type": "string"},
                                    "model": {"type": "string"},
                                    "points": {"type": "array", "items": {"type": "object"}},
                                    "mode": {"type": "string",
                                             "enum": sorted(validate_track.MODES)},
                                    "summary": {"type": "string"}},
                     "required": ["dir", "session_id", "provider", "model", "points"]}},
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


def save_track(args):
    """Build a Track, validate a temporary copy, then create it in dir. B-026.

    No message echoes dir or any other path."""
    folder, points = args.get("dir"), args.get("points")
    provider, model = args.get("provider"), args.get("model")
    if not isinstance(folder, str) or not os.path.isdir(folder):
        return text("refused: dir is not an existing directory", True)
    if not (isinstance(points, list) and points and all(isinstance(p, dict) for p in points)):
        return text("refused: points must be a non-empty array of objects", True)
    if not (isinstance(provider, str) and provider and isinstance(model, str) and model):
        return text("refused: provider and model must be non-empty strings", True)
    ts = points[0].get("ts")
    if not isinstance(ts, str) or not validate_track.TS.match(ts):
        return text("[R10] first point's ts must be UTC like 2026-01-31T14:05:00Z; nothing written", True)

    start = {"event": "session_start", "ts": ts, "session_id": args.get("session_id"),
             "provider": provider, "model": model}
    if args.get("mode") is not None:
        start["mode"] = args["mode"]
    lines = [start] + points
    if args.get("summary") is not None:
        last_open = points[-1].get("open")
        lines.append({"event": "session_end", "ts": points[-1].get("ts"),
                      "total_turns": len(points), "summary": args["summary"],
                      "unresolved_count": len(last_open) if isinstance(last_open, list) else 0})
    name = "WAI_Track-{}{}{}-{}{}-{}-{}.jsonl".format(
        ts[0:4], ts[5:7], ts[8:10], ts[11:13], ts[14:16],
        re.sub(r"[^A-Za-z0-9.]", "_", provider), re.sub(r"[^A-Za-z0-9.\-]", "_", model))
    try:
        content = "".join(json.dumps(line, allow_nan=False) + "\n" for line in lines)
    except (ValueError, RecursionError):
        return text("refused: content cannot be written as JSON; nothing written", True)
    if len(content.encode("utf-8")) > MAX_BYTES:
        return text(f"refused: content larger than {MAX_BYTES} bytes", True)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            draft = os.path.join(tmp, name)
            with open(draft, "w", encoding="utf-8", newline="") as f:
                f.write(content)
            problems = validate_track.validate_items(draft, check_name=True)
    except Exception:  # the validator can raise on odd values, e.g. a list as a status
        return text("could not validate the track; nothing written", True)
    if problems:
        if any(p["rule"] is None for p in problems):  # its message names the temp file
            return text("could not validate the track; nothing written", True)
        # Messages quote input values, so blank anything that looks like a path.
        return text("\n".join("line {}: [{}] {}".format(
            p["line"], p["rule"], re.sub(r"\S*[/\\]\S*", "<path>", p["message"]))
            for p in problems), True)

    target = os.path.join(folder, name)
    try:
        with open(target, "x", encoding="utf-8", newline="") as f:
            f.write(content)
    except FileExistsError:
        return text("refused: a file with this name already exists; nothing overwritten", True)
    except (OSError, ValueError):
        return text("could not write the track file", True)
    return text(json.dumps({"name": name, "points": len(points)}))


def call(name, args):
    if name == "save_track":
        return save_track(args)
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
