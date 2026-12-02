#!/usr/bin/env python3
"""profile: the minimal context a session of one role loads (B-870). Kit part P-029.

  profile.py show [--role build] [--root DIR]        the rules text a session of this role gets, and where each line comes from
  profile.py feedback ROLE ENTRY --signal kept|satisfied|changed|dropped --scope shared|local-only
                      --reason WHY [--evidence TEXT] [--sessions N]     append one entry to .wheel/profiles/feedback.jsonl
  profile.py extend ROLE TEXT --scope shared|local-only --reason WHY [--evidence TEXT]   add a line to the local layer
  profile.py drop ROLE NUMBER --reason WHY [--evidence TEXT]   leave one non-floor rule out of the local layer's profile

Three layers, all under .wheel/profiles/:
  ROLE.base.json    the kit's versioned template: {role, version, floor [rule numbers], keep [rule numbers], extras [...]}.
                    The kit rewrites it on every install; never edit it in a project.
  ROLE.local.json   this project's own changes: {extras [{id, text, scope, reason, evidence}], drops [{rule, reason, evidence}]}.
                    The kit never writes it, so an update cannot overwrite it. scope shared = the hub may pull it into the
                    next release; local-only = it stays here.
  feedback.jsonl    the one standard log: {ts, role, entry, signal, scope, reason, evidence, sessions}. The hub reads it at
                    cut start (tools/profile_pull.py).
The floor (the wheel and secrets rules) can never be dropped: a drop of a floor rule is ignored and said so.
The profile selects numbered rules from the project's own .wheel/RULES.md, so the rules stay worded in one place.
No base file for the role means no profile: callers keep sending the whole rulebook. No personal detail goes in a base file."""
import argparse, datetime, json, os, re, sys

sys.dont_write_bytecode = True
SIGNALS = ("kept", "satisfied", "changed", "dropped")
SCOPES = ("shared", "local-only")
RULE_RE = re.compile(r"^(\d+)\. ")


def pdir(root):
    return os.path.join(root, ".wheel", "profiles")


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def parse_rules(text):
    """{number: full text of that numbered rule}, continuation lines kept."""
    rules, cur = {}, None
    for line in text.splitlines():
        m = RULE_RE.match(line)
        if m:
            cur = int(m.group(1))
            rules[cur] = line
        elif cur is not None and line.strip():
            rules[cur] += "\n" + line
        elif not line.strip():
            cur = None
    return rules


def load_layers(root, role):
    base = _load(os.path.join(pdir(root), role + ".base.json"), None)
    local = _load(os.path.join(pdir(root), role + ".local.json"), {})
    return base, local if isinstance(local, dict) else {}


def resolve(root, role, rules_text=None):
    """(text, info) for the role, or (None, why) when the project has no base profile (send the whole rulebook then)."""
    base, local = load_layers(root, role)
    if not isinstance(base, dict) or not base.get("floor"):
        return None, "no %s base profile" % role
    if rules_text is None:
        try:
            with open(os.path.join(root, ".wheel", "RULES.md"), encoding="utf-8") as f:
                rules_text = f.read()
        except OSError:
            return None, "no .wheel/RULES.md"
    rules = parse_rules(rules_text)
    floor = set(int(n) for n in base.get("floor", []))
    keep = floor | set(int(n) for n in base.get("keep", []))
    ignored = []
    for d in local.get("drops", []):
        n = int(d.get("rule", 0))
        if n in floor:
            ignored.append(n)
        else:
            keep.discard(n)
    lines = [rules[n] for n in sorted(keep) if n in rules]
    extras = list(base.get("extras", [])) + list(local.get("extras", []))
    seen = set()
    for e in extras:
        t = str(e.get("text", "")).strip()
        if t and t not in seen:
            seen.add(t)
            lines.append("- " + t)
    text = ("Wheel rules for a %s session (profile %s v%s%s; the rest of the rulebook is for other roles):\n%s"
            % (role, role, base.get("version"), " + this project's local layer" if local.get("extras") or local.get("drops") else "",
               "\n".join(lines)))
    return text, {"version": base.get("version"), "rules": sorted(keep & set(rules)), "ignored_floor_drops": ignored,
                  "local_extras": len(local.get("extras", [])), "chars": len(text)}


def resolve_block(root, role):
    """(text, info) for the role-skill block: the approaches this role needs, each with its source id, from the base template's
    "block" (tools/profile_gen.py builds it from CAPABILITIES.md). A part id in the local layer's "block_drops" is left out.
    (None, why) when the project has no base profile or no block: callers keep the whole common block."""
    base, local = load_layers(root, role)
    if not isinstance(base, dict) or not base.get("block"):
        return None, "no %s block" % role
    drops = set(str(i) for i in local.get("block_drops", []))
    parts = [b for b in base["block"] if b.get("id") not in drops]
    pin = base.get("pinned") or {}
    lines = ["- %s [%s]" % (b["text"], b["id"]) for b in parts]
    text = ("Approaches this role works by (profile %s v%s; ids cite CAPABILITIES.md in the hub, sources pinned %s, graph %s):\n%s"
            % (role, base.get("version"), pin.get("capabilities_sha", "?"), pin.get("graph_generated_at") or "none", "\n".join(lines)))
    return text, {"version": base.get("version"), "ids": [b["id"] for b in parts], "chars": len(text)}


def _append(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def add_feedback(root, role, entry, signal, scope, reason, evidence="none yet", sessions=0):
    if signal not in SIGNALS or scope not in SCOPES:
        raise ValueError("signal is one of %s, scope one of %s" % (SIGNALS, SCOPES))
    if not reason.strip():
        raise ValueError("a feedback entry needs its reasoning")
    row = {"ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "role": role, "entry": entry,
           "signal": signal, "scope": scope, "reason": reason.strip(), "evidence": (evidence or "none yet").strip(),
           "sessions": int(sessions)}
    _append(os.path.join(pdir(root), "feedback.jsonl"), row)
    return row


def _write_local(root, role, local):
    p = os.path.join(pdir(root), role + ".local.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(local, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")


def extend(root, role, text, scope, reason, evidence="none yet"):
    _, local = load_layers(root, role)
    ex = local.setdefault("extras", [])
    ex.append({"id": "L-%03d" % (len(ex) + 1), "text": text.strip(), "scope": scope, "reason": reason.strip(),
               "evidence": (evidence or "none yet").strip()})
    _write_local(root, role, local)
    add_feedback(root, role, ex[-1]["id"], "changed", scope, reason, evidence)
    return ex[-1]


def drop(root, role, number, reason, evidence="none yet"):
    base, local = load_layers(root, role)
    if base and int(number) in [int(n) for n in base.get("floor", [])]:
        raise ValueError("rule %s is in the floor and cannot be dropped" % number)
    local.setdefault("drops", []).append({"rule": int(number), "reason": reason.strip(), "evidence": (evidence or "none yet").strip()})
    _write_local(root, role, local)
    add_feedback(root, role, "rule-%s" % number, "dropped", "local-only", reason, evidence)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.getcwd())
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show"); s.add_argument("--role", default="build")
    f = sub.add_parser("feedback"); f.add_argument("role"); f.add_argument("entry")
    f.add_argument("--signal", required=True, choices=SIGNALS); f.add_argument("--scope", required=True, choices=SCOPES)
    f.add_argument("--reason", required=True); f.add_argument("--evidence", default="none yet"); f.add_argument("--sessions", type=int, default=0)
    e = sub.add_parser("extend"); e.add_argument("role"); e.add_argument("text")
    e.add_argument("--scope", required=True, choices=SCOPES); e.add_argument("--reason", required=True); e.add_argument("--evidence", default="none yet")
    d = sub.add_parser("drop"); d.add_argument("role"); d.add_argument("number", type=int)
    d.add_argument("--reason", required=True); d.add_argument("--evidence", default="none yet")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "show":
            text, info = resolve(a.root, a.role)
            print(text if text else "no profile (%s): the whole rulebook is sent" % info)
            if text:
                print("\n" + json.dumps(info))
        elif a.cmd == "feedback":
            print(json.dumps(add_feedback(a.root, a.role, a.entry, a.signal, a.scope, a.reason, a.evidence, a.sessions)))
        elif a.cmd == "extend":
            print(json.dumps(extend(a.root, a.role, a.text, a.scope, a.reason, a.evidence)))
        else:
            drop(a.root, a.role, a.number, a.reason, a.evidence)
    except ValueError as ex:
        print("profile.py: %s" % ex, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
