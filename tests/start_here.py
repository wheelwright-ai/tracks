#!/usr/bin/env python3
"""README "Start here" sends a newcomer to a valid prompt and links the latest one honestly (B-082).

Needs extract_example(text) from tests/prompt_format.py. Standard library only.
"""
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]

import validate_track

LINKS = ("prompts/v4.0.0.md", "prompts/README.md", "samples/v4-session.jsonl")
PROMPT_LINK = re.compile(r"\]\((?:\./)?(prompts/(?!README\.md)[^)#\s/]+\.md)(?:#[^)\s]*)?\)")
UNCHECKED = "validator does not check"


def passes(prompt, extract_example):
    """True if the prompt file holds a worked example the validator accepts."""
    try:
        with open(os.path.join(ROOT, prompt), encoding="utf-8") as f:
            example = extract_example(f.read())
    except Exception as e:  # a missing or unreadable example is a failed example
        print(f"note: no example read from {prompt} ({e})")
        return False
    if not example:
        return False
    if not isinstance(example, str):
        example = "\n".join(example)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "example.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write(example)
        return not validate_track.validate_items(path)


def main():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        readme = f.read()
    found = re.search(r"^## Start here\n(.*?)^## What is a Track", readme, re.M | re.S)
    if not found:
        print("FAIL: README.md has no section from '## Start here' to '## What is a Track'")
        return 1
    section = found.group(1)
    paragraphs = re.split(r"\n\s*\n", section)
    fails = []

    for link in LINKS:
        if f"]({link})" not in section:
            fails.append(f"section does not link {link}")
        elif not os.path.isfile(os.path.join(ROOT, link)):
            fails.append(f"linked file {link} does not exist")

    if not any("](prompts/v4.0.0.md)" in p and "provisional" in p for p in paragraphs):
        fails.append("the v4.0.0 paragraph does not say provisional")

    step1 = re.search(r"^1\. (.*?)(?=^2\. |\Z)", section, re.M | re.S)
    first = PROMPT_LINK.search(step1.group(1)) if step1 else None
    if not first:
        fails.append("step 1 links no prompt")

    sample = os.path.join(ROOT, "samples", "v4-session.jsonl")
    fails += [validate_track.format_problem(p) for p in validate_track.validate_items(sample)]

    try:
        from prompt_format import extract_example
    except ImportError as e:
        fails.append(f"cannot import extract_example from tests/prompt_format.py ({e}); "
                     "it arrives with lug B-240, so the worked examples are unchecked")
    else:
        if first and not passes(first.group(1), extract_example):
            fails.append(f"step 1 prompt {first.group(1)} has no worked example that passes the validator")
        for paragraph in paragraphs:
            for prompt in PROMPT_LINK.findall(paragraph):
                if first and prompt == first.group(1):
                    continue
                if UNCHECKED not in paragraph and not passes(prompt, extract_example):
                    fails.append(f"{prompt} has no passing example and its paragraph does not say '{UNCHECKED}'")

    for message in fails:
        print(f"FAIL: {message}")
    if not fails:
        print("OK: README Start here")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
