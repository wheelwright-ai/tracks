#!/usr/bin/env python3
"""catchup: level-set the owner on what happened in this project since they were last here (kit part P-028, B-779).

The owner (2026-11-30): "a catch up call that looks at the recent sessions going back 5 sessions minimally or to last
time human interacted actively and brief the user on what was done over that series and any open questions or items
to review. This can be called when user starts interactive sessions as well so first we level-set then we know how
to proceed."

  catchup.py [--sessions 5] [--json]   print the brief for this project (run it when the owner says "catch me up")
  catchup.py sessionstart              SessionStart hook: hands the brief to the model as context, to level-set first

What it reads (read-only, no model, stdlib only):
  - this project's Claude Code transcripts, across the main checkout and every worktree
    (~/.claude/projects/<encoded root>[--...]/*.jsonl; CATCHUP_TRANSCRIPTS overrides the folder);
  - the lug store (.wheel/backlog.jsonl, through backlog.py beside this file): what moved in the window;
  - the handoff notes /restart and wcl leave (~/.local/state/basher/handoff/<project>--*.md; CATCHUP_HANDOFFS);
  - this project's unread message lugs (.wheel/inbox, through msg.py when present).

The window: the last N interactive sessions (N = 5), stretched further back until it includes a session where the owner
was actively present (typed at least one prompt of their own; resume prompts, peer messages and hook feedback do not
count). Capped at MAX_DAYS. Headless sessions (wake builders, checkers) are not listed one by one: their outcome shows
as the lugs that moved in the window, which is what the owner can act on.

The hook speaks only where a level-set helps: an interactive startup or /clear (never a headless run, a resume or a
compaction), and only when the owner's last prompt in this project is at least GAP_HOURS old (the same quiet gap
tools/sessions.py uses to define a session start). Inside a /restart chain the handoff already carries the thread, so
it stays silent. It never blocks a session start: any failure prints nothing.
"""
import argparse, datetime, glob, importlib.util, json, os, re, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
MIN_SESSIONS = 5
MAX_DAYS = 14
GAP_HOURS = 4
MAX_PARSE = 60          # interactive transcripts parsed at most (newest first)
UTC = datetime.timezone.utc

# A prompt that is not the owner typing: the harness, a peer session, a restart's resume line, a slash command.
NOT_OWNER = re.compile(r"^\s*(<|Resuming thread |Another Claude session sent a message|Stop hook feedback|"
                       r"Caveat: |\[Request interrupted|This session is being continued from a previous conversation|"
                       r"Wake up as |The owner wants a clean context|You are the builder for |You are an independent checker)")
# Harness boilerplate a reply may end on (the restart notice): not part of how the session ended.
BOILER = re.compile(r"^\**\s*(⟳|RESTART ARMED)")
LUG_ID = re.compile(r"\bB-\d+\b")
FOOTER = re.compile(r"^`[^`]*\|[^`]*`$")


def transcripts_dir():
    return os.environ.get("CATCHUP_TRANSCRIPTS") or os.path.join(HOME, ".claude", "projects")


def handoffs_dir():
    return os.environ.get("CATCHUP_HANDOFFS") or os.path.join(HOME, ".local", "state", "basher", "handoff")


def load_sibling(name):
    p = os.path.join(HERE, name + ".py")
    if not os.path.exists(p):
        return None
    spec = importlib.util.spec_from_file_location("wheel_catchup_" + name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def project_root(start):
    """The project's live (main) checkout: the nearest folder holding .wheel, then out of a linked worktree."""
    d = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(d, ".wheel")):
            break
        up = os.path.dirname(d)
        if up == d:
            d = os.path.abspath(start)
            break
        d = up
    try:
        with open(os.path.join(d, ".git"), encoding="utf-8") as f:
            line = f.readline().strip()
        if line.startswith("gitdir:"):
            gd = line[7:].strip()
            gd = os.path.normpath(gd if os.path.isabs(gd) else os.path.join(d, gd))
            marker = os.sep + ".git" + os.sep + "worktrees" + os.sep
            if marker in gd + os.sep:
                return gd.split(marker)[0]
    except OSError:
        pass
    return d


def encode(path):
    """Claude Code's folder name for a working directory: every character other than a letter, digit or '-' becomes '-'."""
    return re.sub(r"[^A-Za-z0-9-]", "-", os.path.abspath(path))


def session_files(root):
    """Every transcript of this project: the main checkout's folder and its worktrees' (<enc>--...), newest first."""
    enc, base = encode(root), transcripts_dir()
    out = []
    try:
        names = os.listdir(base)
    except OSError:
        return []
    for n in names:
        if n == enc or n.startswith(enc + "--"):
            for f in glob.glob(os.path.join(base, n, "*.jsonl")):
                try:
                    out.append((os.path.getmtime(f), f))
                except OSError:
                    pass
    out.sort(reverse=True)
    return [f for _, f in out]


def parse_ts(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def texts(content):
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        return [x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text"]
    return []


def entrypoint_of(path):
    """The first entrypoint a transcript names ('cli' interactive, 'sdk-cli' headless), reading as little as possible."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                if i > 400:
                    break
                if '"entrypoint"' not in line:
                    continue
                try:
                    ep = json.loads(line).get("entrypoint")
                except ValueError:
                    continue
                if ep:
                    return ep
    except OSError:
        pass
    return None


def headless(ep):
    return bool(ep) and ep.startswith("sdk")


def parse_session(path):
    """One transcript -> what the owner asked, how it ended, and what was left open."""
    s = {"path": path, "id": os.path.basename(path)[:-6], "start": None, "end": None, "branch": None, "thread": None,
         "owner_prompts": [], "last_owner_at": None, "last_reply": "", "open_asks": [], "lugs": set(), "entrypoint": None}
    pending = {}            # AskUserQuestion tool_use id -> question text
    last_reply_at = None
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return None
    with f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("isSidechain") or d.get("type") not in ("user", "assistant"):
                continue
            ts = parse_ts(d.get("timestamp"))
            if ts:
                s["start"] = s["start"] or ts
                s["end"] = ts
            s["entrypoint"] = s["entrypoint"] or d.get("entrypoint")
            s["branch"] = d.get("gitBranch") or s["branch"]
            msg = d.get("message") or {}
            content = msg.get("content")
            if d["type"] == "user":
                if isinstance(content, list):
                    for x in content:
                        if isinstance(x, dict) and x.get("type") == "tool_result" and x.get("tool_use_id") in pending:
                            body = " ".join(texts(x.get("content"))) if not isinstance(x.get("content"), str) else x["content"]
                            q = pending.pop(x["tool_use_id"])
                            if x.get("is_error") or re.search(r"declined|rejected|did not answer|no answer", body or "", re.I):
                                s["open_asks"].append(q)
                for t in texts(content):
                    t = t.strip()
                    m = re.match(r"Resuming thread ([\w-]+)", t)
                    if m:
                        s["thread"] = s["thread"] or m.group(1)
                    if t and not NOT_OWNER.match(t):
                        s["owner_prompts"].append(t)
                        s["last_owner_at"] = ts or s["last_owner_at"]
                        s["lugs"].update(LUG_ID.findall(t))
            else:
                for x in content if isinstance(content, list) else []:
                    if not isinstance(x, dict):
                        continue
                    if x.get("type") == "text" and x.get("text", "").strip():
                        s["last_reply"], last_reply_at = x["text"], ts
                        s["lugs"].update(LUG_ID.findall(x["text"]))
                    elif x.get("type") == "tool_use" and x.get("name") == "AskUserQuestion":
                        qs = (x.get("input") or {}).get("questions") or []
                        pending[x.get("id")] = "; ".join(q.get("question", "") for q in qs if isinstance(q, dict))
    s["open_asks"] += [q for q in pending.values() if q]
    q = trailing_question(s["last_reply"])
    if q and (s["last_owner_at"] is None or (last_reply_at and last_reply_at >= s["last_owner_at"])):
        s["open_asks"].append(q)
    s["open_asks"] = [a for a in dict.fromkeys(a.strip() for a in s["open_asks"]) if a]
    s["lugs"] = sorted(s["lugs"], key=lambda i: int(i[2:]))
    return s


def strip_footer(text):
    lines = [l for l in (text or "").strip().splitlines() if not BOILER.match(l.strip())]
    while lines and (not lines[-1].strip() or FOOTER.match(lines[-1].strip())):
        lines.pop()
    return lines


def paragraphs(text):
    paras, cur = [], []
    for l in strip_footer(text):
        if l.strip():
            cur.append(l.strip())
        elif cur:
            paras.append(" ".join(cur)); cur = []
    if cur:
        paras.append(" ".join(cur))
    return paras


WAITING = re.compile(r"(waiting on you|needs you|your call|tell me|which do you|should I|do you want)", re.I)


def trailing_question(text):
    """What a reply left with the owner, if anything: in its last two paragraphs, the last sentence that asks a
    question or says it waits on the owner. Bold markers dropped."""
    tail = re.sub(r"\*\*", "", " ".join(paragraphs(text)[-2:]))
    sentences = re.split(r"(?<=[.?!])\s+(?=[A-Z*`(\"])", tail)
    for sent in reversed(sentences):
        sent = sent.strip()
        if len(sent) > 8 and (sent.endswith("?") or WAITING.search(sent)):
            return sent
    return None


def ending(text, limit=320):
    """How a session ended, in its own words: the last paragraph of its last reply, footer dropped, trimmed."""
    paras = paragraphs(text)
    body = " ".join(paras[-2:]) if paras else ""
    body = re.sub(r"\s+", " ", body)
    return body if len(body) <= limit else "..." + body[-limit:]


def clip(t, n=140):
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[:n - 3] + "..."


def window(root, n=MIN_SESSIONS, now=None, exclude=None):
    """The sessions to brief on: at least n interactive ones, back to one where the owner was active; plus headless counts."""
    now = now or datetime.datetime.now(UTC)
    floor = now - datetime.timedelta(days=MAX_DAYS)
    chosen, headless_n, parsed = [], 0, 0
    found_active = False
    for path in session_files(root):
        sid = os.path.basename(path)[:-6]
        if exclude and sid == exclude:
            continue
        try:
            if datetime.datetime.fromtimestamp(os.path.getmtime(path), UTC) < floor:
                break
        except OSError:
            continue
        ep = entrypoint_of(path)
        if headless(ep):
            headless_n += 1
            continue
        if len(chosen) >= n and found_active:
            break
        if parsed >= MAX_PARSE:
            break
        s = parse_session(path)
        parsed += 1
        if not s or not s["start"]:
            continue
        chosen.append(s)
        found_active = found_active or bool(s["owner_prompts"])
    chosen.sort(key=lambda s: s["start"])
    # a question left in one session of a thread was taken up by the next one; only each thread's last session's stand
    last_of = {}
    for s in chosen:
        last_of[s["thread"] or s["branch"] or s["id"]] = s["id"]
    for s in chosen:
        if last_of.get(s["thread"] or s["branch"] or s["id"]) != s["id"]:
            s["open_asks"] = []
    since = chosen[0]["start"] if chosen else floor
    # count headless sessions only inside the window, not the whole MAX_DAYS scan
    if chosen:
        headless_n = sum(1 for p in session_files(root) if _mtime(p) >= since and headless(entrypoint_of(p)) and
                         os.path.basename(p)[:-6] != exclude)
    return {"since": since, "sessions": chosen, "headless": headless_n,
            "owner_last": max((s["last_owner_at"] for s in chosen if s["last_owner_at"]), default=None)}


def _mtime(p):
    try:
        return datetime.datetime.fromtimestamp(os.path.getmtime(p), UTC)
    except OSError:
        return datetime.datetime.fromtimestamp(0, UTC)


def lug_moves(root, since):
    """What moved in the lug store since `since`: done, waiting on a check, blocked, and newly added."""
    bl = load_sibling("backlog")
    out = {"done": [], "checking": [], "blocked": [], "added": [], "owner_waiting": []}
    if bl is None or not os.path.isfile(os.path.join(root, ".wheel", "backlog.jsonl")):
        return out
    try:
        events = bl.read_events(root)
        st = bl.fold(events)
    except Exception:  # noqa: BLE001
        return out
    items = st.get("items", {})
    seen = set()
    for ev in events:
        at = parse_ts(ev.get("at"))
        if not at or at < since:
            continue
        iid = ev.get("id") or ""
        if ev.get("event") == "add" and iid.startswith("B-"):
            out["added"].append(iid)
        if ev.get("event") == "status":
            seen.add(iid)
    for iid in sorted(seen | set(out["added"]), key=lambda i: int(i[2:]) if i[2:].isdigit() else 0):
        it = items.get(iid) or {}
        status = it.get("status")
        if status in ("done", "checking", "blocked"):
            out[status].append(iid)
    # new open lugs: the owner's own (kind owner, or due by the next session) by name, the rest (auto-filed) as a count;
    # one intake demoted for lack of a runnable check and nobody has placed yet (proposed) counts as auto-filed too, unless
    # it is due by the next session. Only the explicit mark folds: a lug without it is named
    fresh = [i for i in out["added"] if (items.get(i) or {}).get("status") not in ("done", "dropped")]
    def named(it):
        if it.get("urgency") == "next_session":
            return True
        unplaced = it.get("status") == "proposed" and it.get("demoted") is True
        return it.get("kind") == "owner" and not unplaced

    out["added"] = [i for i in fresh if named(items.get(i) or {})]
    out["added_other"] = len(fresh) - len(out["added"])
    # items to review: owner-kind lugs waiting on a check, and anything blocked, whenever it moved
    for iid, it in items.items():
        if it.get("status") == "checking" and it.get("kind") == "owner" and iid not in out["checking"]:
            out["owner_waiting"].append(iid)
    out["titles"] = {i: (items.get(i) or {}).get("title") or "" for k in ("done", "checking", "blocked", "added", "owner_waiting")
                     for i in out[k]}
    out["reasons"] = {}
    for ev in events:
        if ev.get("event") == "status" and ev.get("id") in out["blocked"]:
            out["reasons"][ev["id"]] = ev.get("reason") or ""
    return out


CHECKER = re.compile(r"checker|verif|audit|owner", re.I)


def goal_movement(root, since):
    """B-993: what each goal gained in the window, computed from the lug store's status events (no model, no self-report).
    A lug counts as `checked` when its done event was written by a checker, verifier, audit or the owner; a done by the
    builder's own hand, and anything still in checking, is only `claimed`. Grouped by goal, then initiative."""
    bl = load_sibling("backlog")
    if bl is None or not os.path.isfile(os.path.join(root, ".wheel", "backlog.jsonl")):
        return []
    try:
        events = bl.read_events(root)
        st = bl.fold(events)
    except Exception:  # noqa: BLE001
        return []
    items, inits = st.get("items", {}), st.get("inits", {})
    last = {}
    for ev in events:
        at = parse_ts(ev.get("at"))
        if ev.get("event") == "status" and at and at >= since and ev.get("status") in ("done", "checking"):
            last[ev.get("id")] = ev
    goals = {}
    for iid, ev in last.items():
        it = items.get(iid) or {}
        if it.get("status") not in ("done", "checking") or it.get("status") != ev.get("status"):
            continue   # moved on again since (dropped, reopened): not a gain
        ini = it.get("initiative") or ""
        goal = str((inits.get(ini) or {}).get("goal") or it.get("goal") or "?")
        if it.get("status") == "done":
            state = "checked" if CHECKER.search(ev.get("by") or "") else "claimed"
        else:
            state = "claimed"
        g = goals.setdefault(goal, {"goal": goal, "initiatives": {}, "checked": 0, "claimed": 0})
        row = g["initiatives"].setdefault(ini, {"initiative": ini, "title": (inits.get(ini) or {}).get("title") or "",
                                                "lugs": []})
        row["lugs"].append({"id": iid, "title": it.get("title") or "", "status": it.get("status"), "state": state,
                            "by": ev.get("by") or ""})
        g[state] += 1
    out = []
    for goal in sorted(goals, key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x)):
        g = goals[goal]
        g["initiatives"] = sorted(g["initiatives"].values(), key=lambda r: r["initiative"])
        out.append(g)
    return out


def handoff_next_steps(root, since):
    name = os.path.basename(root.rstrip(os.sep))
    steps = []
    for f in sorted(glob.glob(os.path.join(handoffs_dir(), name + "--*.md")), key=_mtime):
        if _mtime(f) < since:
            continue
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        m = re.search(r"\*\*Next step:\*\*\s*(.+)", text)
        if m:
            steps.append(clip(m.group(1), 160))
    return list(dict.fromkeys(steps))[-4:]


def unread_inbox(root):
    msg = load_sibling("msg")
    if msg is None:
        return []
    try:
        return [m for m in msg.messages(root) if (m.get("state") or "unread") == "unread"]
    except Exception:  # noqa: BLE001
        return []


def pst(t):
    """Owner-facing times are PST (the owner's rule): 'Sun Nov 29, 9:10 PM PST'."""
    if not t:
        return "?"
    p = t.astimezone(datetime.timezone(datetime.timedelta(hours=-8)))
    return p.strftime("%a %b %-d, %-I:%M %p PST")


def collect(root, n=MIN_SESSIONS, now=None, exclude=None):
    w = window(root, n=n, now=now, exclude=exclude)
    return dict(w, root=root, project=os.path.basename(root.rstrip(os.sep)), lugs=lug_moves(root, w["since"]),
                goals=goal_movement(root, w["since"]),
                next_steps=handoff_next_steps(root, w["since"]), inbox=unread_inbox(root))


def render(c):
    out = []
    ss, L = c["sessions"], c["lugs"]
    with_owner = sum(1 for s in ss if s["owner_prompts"])
    out.append("Catch-up for %s: %d sessions since %s (%d with the owner, %d other interactive), plus %d headless "
               "builder/checker runs." % (c["project"], len(ss), pst(c["since"]), with_owner, len(ss) - with_owner, c["headless"]))
    if c["owner_last"]:
        out.append("The owner last typed here %s." % pst(c["owner_last"]))
    gm = c.get("goals") or []
    if gm:
        out.append("")
        out.append("Goal movement (from lug events; checked = a checker or you closed it, claimed = only the builder says so):")
        for g in gm:
            out.append("- goal %s: %d checked, %d claimed" % (g["goal"], g["checked"], g["claimed"]))
            for r in g["initiatives"]:
                lugs = "; ".join("%s %s [%s]" % (l["id"], clip(l["title"], 50), l["state"]) for l in r["lugs"][:4])
                out.append("  %s: %s%s" % (r["initiative"] or "no initiative", lugs, " ..." if len(r["lugs"]) > 4 else ""))
    out.append("")
    out.append("Sessions, oldest first:")
    for s in ss:
        label = s["thread"] or (s["branch"] or "").replace("wheel/", "") or s["id"][:8]
        asks = [clip(p, 120) for p in s["owner_prompts"][:3]]
        more = " (+%d more)" % (len(s["owner_prompts"]) - 3) if len(s["owner_prompts"]) > 3 else ""
        out.append("- %s [%s]%s" % (pst(s["start"]), label, " lugs " + ", ".join(s["lugs"][:6]) if s["lugs"] else ""))
        out.append("  owner asked: " + (" | ".join(asks) + more if asks else "nothing (no owner prompt)"))
        if s["last_reply"]:
            out.append("  ended with: " + ending(s["last_reply"]))
    moved = [(k, L.get(k) or []) for k in ("done", "checking", "blocked", "added")]
    if any(v for _, v in moved) or L.get("added_other"):
        out.append("")
        out.append("Lugs that moved in the window:")
        names = {"done": "done", "checking": "waiting on a check", "blocked": "blocked", "added": "new for you, still open"}
        for k, v in moved:
            if v:
                shown = "; ".join("%s %s" % (i, clip(L["titles"].get(i, ""), 80)) for i in v[:6])
                out.append("- %s (%d): %s%s" % (names[k], len(v), shown, " ..." if len(v) > 6 else ""))
    if L.get("added_other"):
        out.append("- %d other new lug(s) filed by the harness (lug.py top to see them)" % L["added_other"])
    opens = [(s, a) for s in ss for a in s["open_asks"]]
    review = L.get("owner_waiting") or []
    if opens or review or L.get("blocked") or c["inbox"] or c["next_steps"]:
        out.append("")
        out.append("Open for the owner:")
        for s, a in opens[-6:]:
            out.append("- unanswered (%s): %s" % (pst(s["end"]), clip(a, 200)))
        for i in review[:5]:
            out.append("- to review: %s %s (waiting on a check)" % (i, clip(L["titles"].get(i, ""), 90)))
        for i in (L.get("blocked") or [])[:4]:
            out.append("- blocked: %s %s: %s" % (i, clip(L["titles"].get(i, ""), 70), clip(L["reasons"].get(i, ""), 120)))
        if c["inbox"]:
            out.append("- %d unread message lug(s) in the inbox (msg.py inbox)" % len(c["inbox"]))
        for st in c["next_steps"]:
            out.append("- handoff next step: " + st)
    return "\n".join(out)


def as_json(c):
    def sess(s):
        return {k: (v.isoformat() if isinstance(v, datetime.datetime) else v) for k, v in s.items() if k != "path"}
    return {"project": c["project"], "since": c["since"].isoformat(), "headless": c["headless"],
            "owner_last": c["owner_last"].isoformat() if c["owner_last"] else None,
            "sessions": [sess(s) for s in c["sessions"]], "lugs": c["lugs"], "goals": c.get("goals", []), "next_steps": c["next_steps"],
            "inbox_unread": len(c["inbox"])}


LEAD = ("Catch-up (level-set first): the owner is starting a session after time away. Brief them "
        "from this in at most six plain lines, after the open messages and any fault (one line if the session opened with a work order): goal movement first (say which is checked and which only claimed), then what was done since they were last here (value first), then what waits on "
        "them, open questions first, each with your recommendation. Then take their ask, or the top lug if there is none. "
        "Run python3 .wheel/hooks/catchup.py for it again any time they ask to be caught up.")


def should_brief(hook, owner_last, now=None, env=None):
    env = os.environ if env is None else env
    if headless(env.get("CLAUDE_CODE_ENTRYPOINT") or ""):
        return False
    if hook.get("source", "startup") not in ("startup", "clear"):
        return False
    if owner_last is None:
        return True
    now = now or datetime.datetime.now(UTC)
    return (now - owner_last) >= datetime.timedelta(hours=GAP_HOURS)


def sessionstart(hook, now=None, env=None):
    env = os.environ if env is None else env
    if headless(env.get("CLAUDE_CODE_ENTRYPOINT") or "") or hook.get("source", "startup") not in ("startup", "clear"):
        return None
    root = project_root(hook.get("cwd") or os.getcwd())
    c = collect(root, now=now, exclude=hook.get("session_id"))
    if not c["sessions"] or not should_brief(hook, c["owner_last"], now=now, env=env):
        return None
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": LEAD + "\n\n" + render(c)}}


def main(argv):
    if argv[:1] == ["sessionstart"]:
        try:
            out = sessionstart(json.load(sys.stdin))
            if out:
                print(json.dumps(out))
        except Exception:  # noqa: BLE001  (a session start never fails on the catch-up)
            pass
        return 0
    ap = argparse.ArgumentParser(description="Catch the owner up on this project's recent sessions.")
    ap.add_argument("--sessions", type=int, default=MIN_SESSIONS)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root")
    a = ap.parse_args(argv)
    root = project_root(a.root or os.getcwd())
    c = collect(root, n=a.sessions, exclude=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    if not c["sessions"]:
        print("No interactive sessions found for %s in the last %d days." % (c["project"], MAX_DAYS))
        return 0
    print(json.dumps(as_json(c), indent=1, default=list) if a.json else render(c))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
