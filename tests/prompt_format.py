#!/usr/bin/env python3
"""B-240: the example a prompt teaches passes the real validator.

Usage: python3 -B tests/prompt_format.py [PROMPT_NAME ...]  (default: closing-request)
Exit 0 if every named prompt passes, 1 otherwise, with one FAIL line per failing prompt.
Falsifier: break the example, name an old record type, restore the old file
name, or stop naming a required key in the prompt text.
Standard library only.
"""
import json
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import validate_track  # noqa: E402

BLOCK = re.compile(r"^<!-- TRACK_EXAMPLE_BEGIN -->\n(.*?)^<!-- TRACK_EXAMPLE_END -->$",
                   re.M | re.S)
FENCE = re.compile(r"\A\s*```jsonl\n(.*?)^```\s*\Z", re.M | re.S)
RAW_KEYS = ("user_raw", "assistant_raw")
SPEC_NAME = "WAI_Track-{YYYYMMDD}-{HHMM}-{Provider}-{Model}.jsonl"
EXCHANGE = re.compile(r"""\btype["'`]?\s*[=:]\s*["'`]?exchange\b""")


def extract_example(text):
    """Return the JSONL inside the one marked, fenced example, or raise ValueError."""
    blocks = BLOCK.findall(text)
    if len(blocks) != 1:
        raise ValueError(f"want exactly 1 marked example, found {len(blocks)}")
    fenced = FENCE.match(blocks[0])
    if not fenced:
        raise ValueError("the marked example is not one fenced jsonl block")
    return fenced.group(1)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def problems_for(rows, folder):
    path = os.path.join(folder, "example.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(line + "\n" for line in rows)
    return validate_track.validate_items(path)


def check(name):
    path = os.path.join(ROOT, "prompts", name + ".md")
    require(name in validate_track.MODES and os.path.isfile(path), "unknown prompt name")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    lines = extract_example(text).splitlines()
    with tempfile.TemporaryDirectory() as folder:
        problems = problems_for(lines, folder)
        require(not problems, "example is invalid: " + "; ".join(
            f"[{p['rule']}] line {p['line']} {p['message']}" for p in problems))
        rows = [json.loads(line) for line in lines if line.strip()]
        points = [r for r in rows if "event" not in r]
        require(len(points) >= 2, "example needs at least 2 points")
        require(rows[-1].get("event") == "session_end", "example must end with session_end")
        require(rows[0].get("mode") == name, f"session_start.mode must be {name}")
        for p in points:
            for k in RAW_KEYS:
                require(isinstance(p.get(k), str) and p[k], f"an example point lacks {k}")

        prose = BLOCK.sub("", text)
        for k in (*validate_track.REQUIRED, *RAW_KEYS):
            require(re.search(rf"\b{k}\b", prose), f"prompt does not name '{k}'")
        for old in ("session_header", "state_snapshot", "_manifest"):
            require(old not in text, f"prompt still contains {old}")
        require(not EXCHANGE.search(text), "prompt still defines an exchange record")
        require(SPEC_NAME in text, "prompt lacks the spec file name pattern")
        require("_full.jsonl" not in text, "prompt still uses the _full.jsonl name")

        broken = dict(points[0])
        del broken["thinking"]
        bad = [json.dumps(broken if r == points[0] else r) for r in rows]
        require(any(p["rule"] == "R08" for p in problems_for(bad, folder)),
                "validator did not report R08 for a point without thinking")


def main(argv):
    failed = 0
    for name in argv or ["closing-request"]:
        try:
            check(name)
            print(f"prompt_format: OK ({name})")
        except (OSError, ValueError) as e:
            failed = 1
            print(f"FAIL {name}: {e}")
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
