#!/usr/bin/env python3
"""Lugs and initiatives for one project: a force-ranked plan and roadmap (kit part P-019). Stdlib only.
The one git write (B-297): after a write run from a session (no --root), the log and its rendered views are committed on the
live checkout's main branch at once, alone (a pathspec-only commit under the backlog lock), so no session sweeps another
session's lug rows into its own commit. WHEEL_LUG_NOCOMMIT=1 turns this off; a checkout off main or mid-merge is left as is.

Lugs are the work items; initiatives group the lugs that deliver one agreed goal. Every write names who made it (--by).
  lug add TITLE --value 1-5 --effort 1-5 --kind owner|autopilot --source WHO --by WHO [--goal G] [--initiative I-###]
          [--check HOW] [--reason WHY] [--above ID | --below ID] [--status proposed|ready]
          [--urgency next_session|whenever] [--class build|maintain]
  lug status ID proposed|ready|doing|checking|done|dropped|blocked --reason WHY --by WHO [--proof TOKEN] [--repo SPOKE]
  lug rank ID N --reason WHY [--pin|--unpin] --by WHO      lug move ID --above|--below OTHER --reason WHY [--pin] --by WHO
  lug edit ID [--title T] [--goal G] [--value V] [--effort E] [--kind K] [--check C] [--urgency U] [--class C] --reason WHY --by WHO
  lug edit ID --after B-117[,B-118] --reason WHY --by WHO   (a blocked lug waits on those lugs)
  lug release-deps --by WHO                                 (blocked lugs whose --after lugs are all done go back to ready)
  lug link ID I-### --by WHO [--reason WHY]                 (each lug belongs to exactly one initiative)
  lug claim ID --by WORKER --lease MINUTES                  lug release ID --by WORKER [--reason WHY]
  lug initiative add TITLE --goal N --outcome .. --why-now .. --scope-in .. --scope-out .. --done-when .. --by WHO
  (a live project, .wheel/config.json publishes_live, also needs --envelope and --preflight, and a done-when naming a live probe: B-1101)
  lug initiative edit I-### [--title|--goal|--outcome|--why-now|--scope-in|--scope-out|--done-when ..] [--keep-true T --keep-check CMD --keep-every hourly|daily|weekly] --reason WHY --by WHO
  (a keep section says what must stay true, the command that checks it and how often; closing the initiative writes it as scout keep-i-NNN)
  (a measure says how it is judged, and sign-off needs one: --measure-question Q --measure-cmd CMD --measure-target N --measure-by YYYY-MM-DD
   [--measure-uses N --measure-uses-cmd CMD]; CMD prints one number, is read-only and runs in the main folder)
  lug initiative measure --by WHO                           (read every due measure; the hub's watchman runs it)
  lug initiative verdict I-### keep|tune|retire --reason WHY [--followup TITLE --followup-check C --next-by DATE] [--who OWNER] --by WHO
  lug initiative signoff I-### --who "the owner (source)" --by WHO
  lug initiative close I-### --reason WHY [--unmeasured WHY-NO-METER] --by WHO
  lug initiative show [I-###] [--json]
  lug show [--all] [--json]   lug top [--kind K] [--class build|maintain] [--pickable|--needs-check] [-n N] [--split] [--json]   lug history ID
  lug roadmap [--json]        lug render     lug lint [--json]     lug verify     lug test
  lug archive [--days 14] [--write --by WHO]   (B-1232: closed lugs move to .wheel/backlog-archive.jsonl; every command reads both)
  lug statement ID TEXT --by WHO   lug changelog [--json] [--since YYYY-MM-DD]   (status ... done --statement TEXT)
("lug" is lug.py or backlog.py; the same program.)

The log is .wheel/backlog.jsonl in the project root (found by walking up from the current folder, or --root PATH; from a
linked worktree, a session's checkout, it is the live checkout's log, so a session branch never carries a log diff, B-078):
append-only, one JSON event per line {at, event, id, by, ...}. The current state is the fold of the events. Every open
lug (not done/dropped) holds a unique rank 1..N; ranks stay contiguous after any change. Lug ids are B-###, initiative
ids I-###. Rendered views (never edit by hand): .wheel/CHANGELOG.md (what reached main, B-171), .wheel/BACKLOG.md (the ranked lugs) and .wheel/ROADMAP.md
(goal -> initiative -> lugs -> completed history).
kind owner = needs the owner (a decision, a walkthrough, a login, anything outward-facing or hard to undo);
kind autopilot = a builder can do it and an independent checker can prove it (a check is required). Closing an autopilot
lug done needs --proof: the token tools/verify.py prints on a pass it backed with a command that ran (W-175), made with
the machine's proof key (the account's ~/.config/wheel/proof.key; $WHEEL_PROOF_KEY counts only under a test run on a
store in the system temp folder) for this lug and a commit of this repository.
Its check and kind cannot change while it is doing or checking. An autopilot lug
gets no autopilot budget (claim, top --pickable) until its initiative has the owner's sign-off.
urgency (optional) = when the work should be done: "next_session" = meaningful and owner-visible, so it should be done before
the owner's next session; "whenever" (the default) = no deadline. Rule for whoever proposes a lug: an improvement the owner
will see in something he uses, or anything he asked for by a time, is next_session; internal plumbing is whenever.
Done next_session lugs are what the brief calls Highlights; the rest are Change notes.
class (optional) = build or maintain. Maintain is work that keeps the project healthy and current: a lug declared --class maintain,
or any lug in the project's "Keep ... healthy" initiative (its title starts with "Keep" and names healthy or current). Everything
else is build. The class is derived when not declared; `top --json` and `show --json` carry it, and `top --split` lists the
prioritised backlog as a build part and a maintain part, which is what a session reads at startup.
gain (B-681) = the product gain a lug predicts, "PRODUCT: the reading it moves". On the hub (tools/kit/MANIFEST.json present)
a build lug without --gain is refused: the harness earns its points from a product. Maintain lugs and spoke stores are exempt.
lint requires an explicit urgency on every open lug and keeps value within the goal's ceiling (goal n holds at most 6-n,
a "(later)" goal at most 2), and warns when a lug's title or check says it needs (or comes after) a lug ranked below it;
initiative add and edit print three fresh-reader questions to ask before sign-off. The full scoring rubric is plans/backlog-rubric.md in the hub."""
import argparse, datetime, binascii, calendar, hashlib, hmac, json, os, re, shlex, subprocess, sys, time

sys.dont_write_bytecode = True
try:
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

STATUSES = ["proposed", "ready", "doing", "checking", "done", "dropped", "blocked"]
CLOSED = ("done", "dropped")
FLOW = {
    "proposed": ["ready", "blocked", "dropped"],
    "ready": ["doing", "proposed", "blocked", "dropped"],
    "doing": ["checking", "ready", "blocked", "dropped"],
    "checking": ["done", "doing", "blocked", "dropped"],
    "blocked": ["proposed", "ready", "doing", "dropped"],
    "done": [],
    "dropped": [],
}
KINDS = ("owner", "autopilot")
URGENCIES = ("next_session", "whenever")
DEFAULT_URGENCY = "whenever"
CLASSES = ("build", "maintain")
TIERS = ("haiku", "sonnet")   # B-1368: the model tier a plan marks to build a lug (unset = the wake's default, sonnet; no opus: rule 24, owner 2026-12-20)
FILE_RE = re.compile(r"(?<![\w./-])[\w./-]*[\w-]\.(?:py|sh|js|ts|tsx|json|jsonl|md|html|css|toml|yml|yaml|txt|bash|rs|go|rb|java|kt|swift|sql|c|h|cpp|php)\b|(?<![\w./-])(?!\d+/)(?:[\w-]+/){2,}[\w.-]+")


def tier_of(it):
    """B-1368: the model tier marked on a lug, or None."""
    return it.get("tier") if it.get("tier") in TIERS else None


def tier_problem(it):
    """B-1368: a haiku-tier lug must name the files it touches (in its title, goal or check) and carry a runnable check."""
    if tier_of(it) != "haiku":
        return None
    if not check_command(it.get("check")):
        return "haiku-tier lug needs a runnable check: a backticked command a checker can run and fail"
    text = " ".join(str(it.get(k) or "") for k in ("title", "goal", "check"))
    if not FILE_RE.search(text):
        return "haiku-tier lug must name the files it touches (a path such as tools/x.py in its title or check)"
    return None
KEEP_RE = re.compile(r"^\s*keep\b.*\b(healthy|current)\b", re.I)   # the project's standing "Keep X healthy and current" initiative
CODE_RE = re.compile(r"^[A-Z][A-Z0-9]{1,4}$")   # B-714: an area code, 2-5 capitals or digits ("MND", "KIT", "EO")


def keep_healthy(st):
    """The open initiative that holds the project's maintenance (title like "Keep X healthy and current"), signed-off
    ones first; None when there is none."""
    rows = [i for i in st["inits"].values() if not i["closed"] and KEEP_RE.search(i.get("title") or "")]
    rows.sort(key=lambda i: (i["owner_signoff"].get("status") != "yes", i["id"]))
    return rows[0] if rows else None


def class_of(st, it):
    """build or maintain: the declared class when there is one, else maintain for a lug in the keep-healthy initiative."""
    if it.get("class") in CLASSES:
        return it["class"]
    ini = (st or {}).get("inits", {}).get(it.get("initiative"))
    return "maintain" if ini and KEEP_RE.search(ini.get("title") or "") else "build"


def urgency_of(it):
    """A lug's urgency; whenever when unset (older lugs carry none)."""
    return it.get("urgency") or DEFAULT_URGENCY


def project_code(root):
    """B-714: the project's area code: "code" in .wheel/config.json when it is 2-5 capitals, else HUB on the hub, else the
    code the hub's spoke registry gives this project (spokes/active.json "code", where the hub keeps every code unique; the
    hub is found through ~/.config/wheel/hub-path or $WHEEL_HUB_PATH_FILE), else made from the folder name: the initials
    of a hyphenated name ("why-go-bye" gives WGB), the first three letters of one word ("roxy" gives ROX). None when
    nothing gives a code."""
    if not root:
        return None
    root = live_root(root)
    try:
        c = (json.load(open(os.path.join(root, ".wheel", "config.json"), encoding="utf-8")) or {}).get("code")
    except (OSError, ValueError, AttributeError):
        c = None
    if isinstance(c, str) and CODE_RE.match(c.strip().upper()):
        return c.strip().upper()
    if is_hub(root):
        return "HUB"
    c = registry_code(root)
    if c:
        return c
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", os.path.basename(os.path.normpath(root))) if p]
    code = ("".join(p[0] for p in parts)[:5] if len(parts) > 1 else (parts[0][:3] if parts else "")).upper()
    return code if CODE_RE.match(code) else None


def registry_code(root):
    """B-714: the code the hub's spoke registry gives the project at root, or None (no hub known, no entry, no code)."""
    try:
        with open(os.environ.get("WHEEL_HUB_PATH_FILE") or os.path.expanduser("~/.config/wheel/hub-path"), encoding="utf-8") as f:
            hub = f.read().strip()
        with open(os.path.join(hub, "spokes", "active.json"), encoding="utf-8") as f:
            rows = (json.load(f) or {}).get("active") or []
    except (OSError, ValueError, AttributeError):
        return None
    me = os.path.realpath(root)
    for e in rows:
        if isinstance(e, dict) and isinstance(e.get("path"), str) and os.path.realpath(os.path.expanduser(e["path"])) == me:
            c = e.get("code")
            return c.strip().upper() if isinstance(c, str) and CODE_RE.match(c.strip().upper()) else None
    return None


def area_of(st, it):
    """B-714: where a lug lives: its initiative's code (initiative add/edit --code), else the project's (load sets
    st["code"]). The stored id never changes; the code is derived each time it is shown."""
    ini = (st or {}).get("inits", {}).get(it.get("initiative"))
    c = ini.get("code") if ini else None
    return c if isinstance(c, str) and CODE_RE.match(c) else (st or {}).get("code")


def label_of(st, it):
    """B-714: the lug as the owner reads it: area code plus id ("MND B-714"), or the bare id when no code is known."""
    a = area_of(st, it)
    return "%s %s" % (a, it["id"]) if a else it["id"]
WRITES = ("add", "status", "reopen", "rank", "move", "edit", "link", "claim", "release", "initiative", "release-deps", "statement")
INIT_FIELDS = ("title", "goal", "outcome", "why_now", "scope_in", "scope_out", "done_when")
INIT_LABELS = {"title": "title", "goal": "goal", "outcome": "outcome", "why_now": "why now", "scope_in": "scope (in)",
               "scope_out": "scope (out)", "done_when": "done when"}
# the text an owner signs off; changing any of these puts the sign-off back to pending
SIGNED_FIELDS = ("goal", "outcome", "scope_in", "scope_out", "done_when", "envelope", "preflight")
# B-1101: an initiative on a live project also carries a launch envelope (what may ship without another ask) and a
# pre-flight ask list (what the owner is asked once, up front); both are signed with the rest
LIVE_FIELDS = ("envelope", "preflight")
LIVE_LABELS = {"envelope": "launch envelope", "preflight": "pre-flight ask list"}
LIVE_MIN_WORDS = {"envelope": 6, "preflight": 3}
PROBE_RE = re.compile(r"\b(live (probe|smoke|check|url|page|site|endpoint)s?|smoke (check|test|probe)s?|probe[sd]?)\b", re.I)
EVENTS = ("add", "status", "rank", "edit", "link", "claim", "release",
          "init_add", "init_edit", "init_signoff", "init_close", "init_reading", "init_verdict")


class Refused(Exception):
    pass


# ---------- paths and time ----------
def find_root(start=None, explicit=None):
    if explicit:
        return os.path.abspath(explicit)
    d = os.path.abspath(start or os.getcwd())
    while True:
        if os.path.isdir(os.path.join(d, ".wheel")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return os.path.abspath(start or os.getcwd())
        d = up


def log_path(root):
    return os.path.join(root, ".wheel", "backlog.jsonl")


def live_root(root):
    """B-078: the project's main checkout when root is a linked worktree of it (its .git is a file pointing into
    <main>/.git/worktrees/), else root. The work-item log lives in one place, the live checkout, where the turn save
    commits it; a session branch never carries a diff of it, so shipping the branch cannot collide with the log."""
    try:
        with open(os.path.join(root, ".git"), encoding="utf-8") as f:
            line = f.readline().strip()
    except OSError:  # a directory (the main checkout itself) or no git at all
        return root
    if not line.startswith("gitdir:"):
        return root
    gd = line[len("gitdir:"):].strip()
    gd = os.path.normpath(gd if os.path.isabs(gd) else os.path.join(root, gd))
    marker = os.sep + ".git" + os.sep + "worktrees" + os.sep
    if marker not in gd + os.sep:
        return root
    main = gd.split(marker)[0]
    return main if os.path.isfile(log_path(main)) else root


def now():
    # BACKLOG_NOW (an ISO time) lets the fixtures test lease expiry without waiting
    return os.environ.get("BACKLOG_NOW") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def secs(iso):
    try:
        return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    except (TypeError, ValueError):
        return 0


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


# ---------- fold ----------
def score(it):
    return it["value"] * 2 - it["effort"]


def init_share(st, initiative):
    """Share of one lug in its initiative: 1 / the initiative's lugs not dropped (plans/lug-scoring-plan.md, Worth = Stake x Share)."""
    n = sum(1 for it in st["items"].values() if it.get("initiative") == initiative and it.get("status") != "dropped")
    return 1.0 / max(n, 1)


def unblocks_of(st, iid):
    """Step (B-884): how many open lugs wait for this one, derived from their `after` lists and NEEDS text, never typed."""
    open_ids = set(st["items"])
    return sum(1 for o in open_ids if o != iid and iid in deps_of(st["items"][o], open_ids))


def shared_return(st, it, stake):
    """B-884: the one rubric every spoke ranks with. Stake (the owner's goal order, 0-100) x Share / effort, lifted by
    Reach (work for every spoke x1.5, today's lift), Step (x1.1 per open lug it unblocks, up to 5) and Loss (an optional
    1-5 on the lug: what slips away while it waits, x1.1 per point over 1). None when the lug has no Stake: the caller
    falls back to value and effort, exactly as before."""
    if not stake:
        return None
    text = "%s %s" % (it.get("title") or "", it.get("check") or "")
    reach = 1.5 if (it.get("reach") == "spokes" or (it.get("reach") != "project" and SPREAD_RE.search(text))) else 1.0
    step = 1.0 + 0.1 * min(unblocks_of(st, it["id"]), 5)
    loss = 1.0 + 0.1 * (min(max(int(it.get("loss") or 1), 1), 5) - 1)
    return stake / 100.0 * init_share(st, it.get("initiative")) * reach * step * loss / max(it.get("effort") or 1, 1)


def placement_key(st, it, stakes=None):
    """Where a new or changed lug sorts among its neighbours: lugs with a Stake by the shared return, then the rest by
    value x2 - effort. Both the add placement and plan_order's stake ranking use shared_return."""
    r = shared_return(st, it, (stakes or {}).get(it.get("initiative")))
    return (1, r) if r is not None else (0, score(it))


def repin(order, pinned):
    """Owner-pinned lugs return to their pinned rank; everything else keeps its relative order."""
    res = [i for i in order if i not in pinned]
    for pid, r in sorted(pinned.items(), key=lambda kv: (kv[1], kv[0])):
        if pid in order:
            res.insert(min(max(r, 1) - 1, len(res)), pid)
    return res


def new_state():
    return {"items": {}, "order": [], "pinned": {}, "inits": {}, "code": None}


def apply(st, ev):
    kind, iid = ev.get("event"), ev.get("id")
    items, order, pinned, inits = st["items"], st["order"], st["pinned"], st["inits"]
    if kind == "init_add":
        if iid in inits:
            return
        inits[iid] = {k: ev.get(k) for k in INIT_FIELDS}
        inits[iid]["keep"] = ev.get("keep")
        inits[iid]["code"] = ev.get("code")
        inits[iid].update(measure=ev.get("measure"), readings=[], analysis=None, result=None, unmeasured=None)
        for k in LIVE_FIELDS:
            inits[iid][k] = ev.get(k)
        inits[iid].update(id=iid, added=ev.get("at"), updated=ev.get("at"), closed=None, by=ev.get("by"),
                          owner_signoff={"status": "pending"}, history=[ev])
        return
    if kind in ("init_edit", "init_signoff", "init_close", "init_reading", "init_verdict"):
        ini = inits.get(iid)
        if ini is None:
            return
        ini["history"].append(ev)
        ini["updated"] = ev.get("at")
        if kind == "init_reading":   # B-1149: one reading of the initiative's own meter
            ini["readings"].append({k: ev.get(k) for k in ("value", "outcome", "at", "trigger", "note", "analysis")})
            if ev.get("outcome") == "met":
                ini["result"] = {"kind": "kept", "how": "target met", "at": ev.get("at")}
            elif ev.get("analysis"):
                ini["analysis"] = ev["analysis"]
        elif kind == "init_verdict":
            v = ev.get("verdict")
            ini["analysis"] = None
            ini["result"] = None if v == "tune" else {"kind": "kept" if v == "keep" else "retired", "how": "verdict " + str(v), "at": ev.get("at"),
                                                      "reason": ev.get("reason"), "owner_decision": ev.get("who") or ("pending" if v == "retire" else None)}
            if v == "tune":
                ini["measure"] = dict(ini["measure"] or {}, **(ev.get("measure") or {}))
                ini["tuned"] = (ini.get("tuned") or 0) + 1
        elif kind == "init_edit":
            ch = ev.get("changes") or {}
            for k, v in ch.items():
                ini[k] = v
            if "unmeasured" in ch:
                ini["result"] = {"kind": "unmeasured", "how": "no meter: " + str(ch["unmeasured"]), "at": ev.get("at")}
            if any(k in SIGNED_FIELDS for k in ch) and ini["owner_signoff"].get("status") == "yes":
                ini["owner_signoff"] = {"status": "pending", "reset": ev.get("at"), "was": ini["owner_signoff"]}
        elif kind == "init_signoff":
            ini["owner_signoff"] = {"status": "yes", "who": ev.get("who"), "at": ev.get("at"), "by": ev.get("by")}
        elif kind == "init_close":
            ini["closed"] = ev.get("at")
            ini["close_reason"] = ev.get("reason")
        return
    if kind == "add":
        if iid in items:  # a duplicate id (say, from a bad merge): the first add stands; verify reports it
            return
        items[iid] = {k: ev.get(k) for k in ("id", "title", "goal", "value", "effort", "kind", "source", "check", "reason", "gain")}
        items[iid]["urgency"] = ev.get("urgency") or DEFAULT_URGENCY
        items[iid]["tier"] = ev.get("tier") if ev.get("tier") in TIERS else None
        items[iid]["class"] = ev.get("class") if ev.get("class") in CLASSES else None
        items[iid]["urgency_set"] = bool(ev.get("urgency"))  # lint wants an explicit tag on every open lug
        if ev.get("demoted"):   # B-1509: intake made it an owner lug only because it had no runnable check
            items[iid]["demoted"] = True
        items[iid].update(status=ev.get("status", "proposed"), added=ev.get("at"), updated=ev.get("at"), closed=None,
                          initiative=ev.get("initiative"), claim=None, history=[ev])
        order.insert(min(max(int(ev.get("rank") or len(order) + 1), 1) - 1, len(order)), iid)
        st["order"] = repin(order, pinned)
        return
    it = items.get(iid)
    if it is None:
        return
    it["history"].append(ev)
    it["updated"] = ev.get("at")
    if kind == "status":
        it["status"] = ev["status"]
        it["status_by"], it["status_reason"] = ev.get("by"), ev.get("reason")
        if ev.get("branch"):
            it["branch"] = ev["branch"]
        elif ev.get("superseded") or ev["status"] in CLOSED:
            it["branch"] = None
        if ev["status"] in CLOSED:
            it["closed"] = ev.get("at")
            it["claim"] = None
            if iid in order:
                order.remove(iid)
            pinned.pop(iid, None)
        elif it.get("closed"):   # B-124: a reopened lug (lug.py reopen) is open again, at the bottom of the plan
            it["closed"] = None
            if iid not in order:
                order.append(iid)
    elif kind == "rank" and iid in order:
        order.remove(iid)
        order.insert(min(max(ev["rank"], 1) - 1, len(order)), iid)
        if ev.get("pinned"):
            pinned[iid] = ev["rank"]
        else:
            pinned.pop(iid, None)
        st["order"] = repin(order, pinned)
        it["reason"] = ev.get("reason", it["reason"])
    elif kind == "edit":
        for k, v in (ev.get("changes") or {}).items():
            if k == "tier" and v not in TIERS:
                v = None   # B-1368: a stored tier outside haiku/sonnet (say an old opus) reads as unset on edit events too
            it[k] = v
            if k == "urgency":
                it["urgency_set"] = True
    elif kind == "link":
        it["initiative"] = ev.get("initiative")
    elif kind == "claim":
        it["claim"] = {"by": ev.get("by"), "at": ev.get("at"), "until": ev.get("until")}
    elif kind == "release":
        it["claim"] = None


def archive_path(root):
    """B-1232: closed lugs' events, moved out of the live log by `lug archive`. Each row keeps "_after": how many live-log
    events came before it, so reading both files rebuilds the original order exactly."""
    return os.path.join(root, ".wheel", "backlog-archive.jsonl")


def _canon(ev):
    return json.dumps({k: v for k, v in ev.items() if not k.startswith("_")}, sort_keys=True, ensure_ascii=False)


def read_archive(root, problems=None):
    """The archived events, each with its "_after" anchor (an int) and "_line" naming the archive line."""
    p, out = archive_path(root), []
    if not os.path.exists(p):
        return out
    for n, line in enumerate(open(p, encoding="utf-8"), 1):
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
            if not isinstance(ev, dict) or not isinstance(ev.get("_after"), int):
                raise ValueError("not an archived event")
        except ValueError:
            if problems is not None:
                problems.append(("%d of backlog-archive.jsonl" % n, "not a valid archived event"))
            else:
                sys.stderr.write("lug: skipped unreadable line %d of %s\n" % (n, p))
            continue
        ev["_line"] = "%d of backlog-archive.jsonl" % n
        out.append(ev)
    return out


def _key(ev):
    """B-1247: a short fingerprint of an event's content, the anchor an archived row names as the live event before it."""
    return hashlib.sha1(_canon(ev).encode("utf-8")).hexdigest()[:16]


def merge_archive(live, archived):
    """Put archived events back between the live ones (stable), dropping any archived event that is still in the live log
    word for word (an archive interrupted between its two file writes). B-1247: a row names the live event it followed by
    content ("_prev", "" for the start), so it finds its place after a merge reshuffled the live log; "_after" (how many
    readable live events came before it) is the fallback, for rows written by kit 106 or whose event is gone. An event
    archived twice (two clones each archived, and the union merge kept both rows) is put back once, at its earliest place.
    With an archive present, a live event written twice word for word (the same union merge) is read once, at its last
    copy: the lines only one side kept are older (closed lugs' events), so the copy after them sits where it first stood."""
    if not archived:
        return live
    seen, once = set(), []
    for e in reversed(live):
        c = _canon(e)
        if c not in seen:
            seen.add(c)
            once.append(e)
    live = once[::-1]
    pos = {_key(e): n + 1 for n, e in enumerate(live)}
    pos[""] = 0

    def place(ev):
        k = pos.get(ev.get("_prev")) if isinstance(ev.get("_prev"), str) else None
        return ev["_after"] if k is None else k

    first = {}
    for ev in archived:
        c = _canon(ev)
        if c not in seen and (c not in first or place(ev) < place(first[c])):
            first[c] = ev
    at = {}
    for ev in archived:
        if first.get(_canon(ev)) is ev:
            at.setdefault(place(ev), []).append(ev)
    out = []
    for k, ev in enumerate(live):
        out.extend(at.pop(k, ()))
        out.append(ev)
    for k in sorted(at):
        out.extend(at[k])
    for ev in out:
        ev.pop("_after", None)
        ev.pop("_prev", None)
    return out


def read_events(root, problems=None):
    """The events in log order, the archive (B-1232) merged back in. Unreadable lines are skipped (and reported in problems
    with their line number)."""
    return merge_archive(read_live_events(root, problems), read_archive(root, problems))


def read_live_events(root, problems=None):
    """The live log's events alone, in file order."""
    p = log_path(root)
    evs = []
    if os.path.exists(p):
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
                if not isinstance(ev, dict):
                    raise ValueError("not an object")
            except ValueError:
                if problems is not None:
                    problems.append((n, "not valid JSON"))
                else:
                    sys.stderr.write("lug: skipped unreadable line %d of %s\n" % (n, p))
                continue
            ev["_line"] = n
            evs.append(ev)
    return evs


def fold(events):
    st = new_state()
    for ev in events:
        apply(st, ev)
    for i, iid in enumerate(st["order"], 1):
        st["items"][iid]["rank"] = i
    for iid, it in st["items"].items():
        if iid not in st["order"]:
            it["rank"] = None
    for ini in st["inits"].values():
        ini.update(progress(st, ini["id"]))
    return st


def load(root):
    st = fold(read_events(root))
    st["code"] = project_code(root)
    return st


def lugs_of(st, init_id):
    return [it for it in st["items"].values() if it.get("initiative") == init_id]


def progress(st, init_id):
    """Derived from the initiative's lugs: dropped lugs never count, as done or as total."""
    lugs = lugs_of(st, init_id)
    counted = [l for l in lugs if l["status"] != "dropped"]
    done = [l for l in counted if l["status"] == "done"]
    if counted and len(done) == len(counted):
        status = "done"
    elif lugs and not counted:
        status = "dropped"
    elif any(l["status"] in ("doing", "checking", "done") for l in counted):
        status = "active"
    else:
        status = "proposed"
    return {"lugs": len(lugs), "counted": len(counted), "done": len(done), "dropped": len(lugs) - len(counted),
            "open": len([l for l in lugs if l["status"] not in CLOSED]), "status": status}


def live_claim(it, at=None):
    c = it.get("claim")
    if c and secs(c.get("until")) > secs(at or now()):
        return c
    return None


# ---------- writing ----------
class Locked:
    """Hold an exclusive lock while reading the log and appending to it, so two sessions cannot interleave."""

    def __init__(self, root):
        self.root = root

    def __enter__(self):
        os.makedirs(os.path.join(self.root, ".wheel"), exist_ok=True)
        self.fh = open(log_path(self.root) + ".lock", "a")
        if fcntl:
            fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        self.fh.close()

    def append(self, ev):
        ev = dict(ev, at=now())
        fd = os.open(log_path(self.root), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, (json.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
        return ev


def need(cond, msg):
    if not cond:
        raise Refused(msg)


HUB_NAMED = re.compile(r"\s*(hub|otto)\b", re.I)


def hub_write_elsewhere(root, by):
    """B-428: True when --by names the hub ("hub ...", "otto ...") and this store is not the hub's (the hub's root holds
    spokes/active.json). The hub decides, the spoke applies: the hub sends a message lug (msg.py send --responsible) and
    the spoke's own session writes its store. The owner can lift this with WHEEL_HUB_WRITE_OK=1."""
    return bool(by and HUB_NAMED.match(str(by)) and not os.path.isfile(os.path.join(root, "spokes", "active.json"))
                and os.environ.get("WHEEL_HUB_WRITE_OK") != "1")


def intrange(v, name):
    need(isinstance(v, int) and 1 <= v <= 5, "%s must be a whole number 1-5" % name)


def next_id(events, prefix="B-", kinds=("add",)):
    n = 0
    for e in events:
        if e.get("event") in kinds and str(e.get("id", "")).startswith(prefix):
            try:
                n = max(n, int(e["id"][len(prefix):]))
            except ValueError:
                pass
    return "%s%03d" % (prefix, n + 1)


def open_item(st, iid):
    it = st["items"].get(iid)
    need(it is not None, "no lug %s" % iid)
    return it


def get_init(st, init_id):
    ini = st["inits"].get(init_id)
    need(ini is not None, "no initiative %s" % init_id)
    return ini


def describe(st, iid):
    """One line on why iid sits where it does, from its neighbours in the current order."""
    o, i = st["order"], st["order"].index(iid)
    it = st["items"][iid]
    bits = []
    if i > 0:
        p = st["items"][o[i - 1]]
        bits.append("below %s (score %d)" % (p["id"], score(p)))
    if i + 1 < len(o):
        n = st["items"][o[i + 1]]
        bits.append("above %s (score %d)" % (n["id"], score(n)))
    return "score %d (value %d x2 - effort %d)%s" % (score(it), it["value"], it["effort"], ", " + " and ".join(bits) if bits else ", the only open lug")


GAIN_RE = re.compile(r"^\s*[^:\s][^:]*:\s*\S")   # "PRODUCT: the reading it moves"


def is_hub(root):
    """The hub carries tools/kit/MANIFEST.json (the same test retier uses); spokes do not."""
    return os.path.isfile(os.path.join(root, "tools", "kit", "MANIFEST.json"))


def gain_problem(gain):
    """B-681: None when gain names a product and the reading it moves ("easyorgs: signups per week up")."""
    if gain is None or not str(gain).strip():
        return "missing"
    return None if GAIN_RE.match(str(gain)) else "--gain reads PRODUCT: THE READING IT MOVES, e.g. --gain \"easyorgs: signups per week up\""


# B-714: a gain line says what the owner gets, not which code changes ("minder: you see which project each lug serves",
# not "minder: lug_record carries area"). These shapes are code: backticks, a file name, a snake_case or camelCase name,
# a call, a command-line flag.
CODE_WORD_RE = re.compile(r"`[^`]+`|\b[\w./-]+\.(?:py|js|mjs|ts|tsx|jsx|json|jsonl|md|sh|css|html|ya?ml|toml|sql)\b"
                          r"|\b[a-z][a-z0-9]*_[a-z0-9_]+\b|\b[a-z]+[A-Z][A-Za-z0-9]*\b|\b\w+\(\)|(?<![\w-])--[a-z][\w-]*")


def gain_code_words(gain):
    """B-714: the code-shaped words in a gain's reading (the part after "PRODUCT:"); [] when it speaks of what he gets."""
    reading = str(gain or "").split(":", 1)[-1]
    return [m.group(0) for m in CODE_WORD_RE.finditer(reading)]


GAIN_HINT = ("on the hub a build lug names the product gain it predicts: --gain \"PRODUCT: the reading it moves\" "
             "(e.g. --gain \"easyorgs: signups per week up\"). Harness work no product gains from is not built (B-681); "
             "work that keeps things running is --class maintain")


def name_line(it):
    """B-1334: a second output line naming the lug as the owner reads it ('B-###: Title'), so a reply copies the name with
    the id. The first line keeps the bare id as its first word: callers take it with split()[0]."""
    t = " ".join(str((it or {}).get("title") or "").split())
    return "\n%s: %s" % (it["id"], t) if t and (it or {}).get("id") else ""


def do_add(root, a):
    need(a.title and a.title.strip(), "a title is required")
    intrange(a.value, "value")
    intrange(a.effort, "effort")
    need(a.kind in KINDS, "kind must be owner or autopilot")
    need(getattr(a, "urgency", None) is None or getattr(a, "urgency", None) in URGENCIES, "urgency must be next_session or whenever")
    need(getattr(a, "klass", None) is None or getattr(a, "klass", None) in CLASSES, "class must be build or maintain")
    need(getattr(a, "tier", None) is None or getattr(a, "tier", None) in TIERS, "tier must be haiku or sonnet")
    need(getattr(a, "tier", None) != "haiku" or not tier_problem({"tier": "haiku", "title": a.title, "check": a.check}), "%s" % tier_problem({"tier": "haiku", "title": a.title, "check": a.check}))
    need(a.source and a.source.strip(), "source is required (who or what created this lug)")
    need(a.kind != "autopilot" or (a.check and a.check.strip()), "an autopilot lug needs --check: how done will be proven")
    need(not (a.above and a.below), "use --above or --below, not both")
    need((a.status or "proposed") in ("proposed", "ready"), "a new lug starts proposed or ready")
    need(not (a.above or a.below) or (a.reason and a.reason.strip()), "placing by judgment (--above/--below) needs --reason: why it sits there")
    with Locked(root) as lk:
        events = read_events(root)
        st = fold(events)
        goal = a.goal
        if a.initiative:
            ini = get_init(st, a.initiative)
            need(not ini["closed"], "%s is closed; a new lug cannot join it" % a.initiative)
            need(goal is None or str(goal) == str(ini["goal"]), "%s serves goal %s, not goal %s" % (a.initiative, ini["goal"], goal))
            goal = ini["goal"]
        gain = (getattr(a, "gain", None) or "").strip() or None
        if gain is not None:
            need(not gain_problem(gain), gain_problem(gain) or "")
        elif is_hub(root):   # B-681: the harness earns its points from a product
            need(class_of(st, {"class": getattr(a, "klass", None), "initiative": a.initiative}) != "build", GAIN_HINT)
        iid = next_id(events)
        anchor = a.above or a.below
        if anchor:
            need(anchor in st["order"], "%s is not an open lug" % anchor)
            idx = st["order"].index(anchor)
            rank = idx + 1 if a.above else idx + 2
            placed = "judgment"
        else:
            stakes = stakes_of(root)   # B-884: one shared score; no Stake map (a spoke without one) falls back to value x2 - effort
            probe = {"id": "(new)", "title": a.title, "check": a.check, "effort": a.effort, "value": a.value, "initiative": a.initiative}
            st_new = dict(st, items=dict(st["items"], **{"(new)": dict(probe, status="proposed")}))
            sc = placement_key(st_new, probe, stakes)
            rank = len(st["order"]) + 1
            for i, oid in enumerate(st["order"]):
                # B-883: started work (doing, checking) is never displaced by a new lug, whatever its score
                if oid not in st["pinned"] and st["items"][oid]["status"] not in IN_MOTION and placement_key(st_new, st["items"][oid], stakes) < sc:
                    rank = i + 1
                    break
            placed = "score"
        ev = {"event": "add", "id": iid, "title": a.title.strip(), "goal": goal, "value": a.value, "effort": a.effort,
              "kind": a.kind, "source": a.source.strip(), "check": (a.check or "").strip() or None,
              "status": a.status or "proposed", "rank": rank, "placed": placed, "by": a.by, "reason": (a.reason or "").strip()}
        if a.initiative:
            ev["initiative"] = a.initiative
        if getattr(a, "urgency", None):
            ev["urgency"] = getattr(a, "urgency", None)
        if getattr(a, "klass", None):
            ev["class"] = a.klass
        if getattr(a, "tier", None):
            ev["tier"] = a.tier
        if gain:
            ev["gain"] = gain
        if getattr(a, "demoted", False):
            ev["demoted"] = True
        if anchor:
            ev["anchor"] = anchor
            ev["position"] = "above" if a.above else "below"
        # an owner-pinned rank may sit in the way: fold first, record the rank the lug really gets
        st2 = fold(events + [dict(ev, at=now())])
        ev["rank"] = st2["items"][iid]["rank"]
        if not ev["reason"]:
            ev["reason"] = describe(st2, iid)
        lk.append(ev)
        if not tier_of(st2["items"][iid]):   # stderr: callers read the last stdout line (kit review B-1426)
            sys.stderr.write("note: no model tier set; lug edit %s --tier haiku|sonnet (haiku for small, file-named, checkable work)\n" % iid)
        return "%s rank %d of %d: %s%s" % (iid, ev["rank"], len(st2["order"]), ev["reason"], name_line(st2["items"][iid]))


# ---------- proof tokens (W-175): only tools/verify.py makes one, on a pass backed by a command that ran ----------
def account_home():
    """The home folder of the account that runs this, found without HOME or any other environment setting (B-1686)."""
    try:
        import pwd
        return pwd.getpwuid(os.getuid()).pw_dir
    except (ImportError, KeyError, AttributeError):
        return os.path.expanduser("~")


def test_script(argv):
    """True when a process's words are a python test run: a *_test.py file, -m unittest, or backlog.py / lug.py test."""
    if not argv or not os.path.basename(argv[0]).startswith("python"):
        return False
    valued = False
    for i, a in enumerate(argv[1:], 1):
        if valued or a in ("-W", "-X"):   # an option that takes the next word
            valued = not valued
            continue
        if a == "-m":
            return argv[i + 1:i + 2] in (["unittest"], ["pytest"])
        if a == "-c":
            return False
        if not a.startswith("-"):   # the script; nothing after it is python's
            return a.endswith("_test.py") or (os.path.basename(a) in ("backlog.py", "lug.py") and argv[i + 1:i + 2] == ["test"])
    return False


def under_test():
    """True when this process or one above it is a test run, read from the process table, never the environment."""
    pid = os.getpid()
    for _ in range(20):
        try:
            with open("/proc/%d/cmdline" % pid, "rb") as f:
                argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
            with open("/proc/%d/stat" % pid, "rb") as f:
                parent = int(f.read().rsplit(b")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            return False
        if test_script(argv):
            return True
        if parent <= 1:
            return False
        pid = parent
    return False


# where a test builds its throwaway stores; fixed here, since tempfile.gettempdir() follows $TMPDIR
TEMP_ROOTS = ("/tmp", "/var/tmp")


def in_temp(path):
    real = os.path.realpath(path)
    return any(real.startswith(os.path.realpath(t) + os.sep) for t in TEMP_ROOTS)


def proof_key_path(store=None):
    """The account's proof key. A setting must not swap in a key its owner made (B-1686): it counts only under a test run,
    and, wherever a proof is checked for a store, only when that store is under the system temp folder, so a throwaway
    x_test.py proves nothing on a real one. Signing names no store: a token made with another key is refused there."""
    named = os.environ.get("WHEEL_PROOF_KEY")
    if named and under_test() and (store is None or in_temp(store)):
        return named
    return os.path.join(account_home(), ".config", "wheel", "proof.key")


def proof_key(create=False, store=None):
    path = proof_key_path(store)
    try:
        with open(path, "rb") as f:
            k = f.read().strip()
        if k:
            return k
    except OSError:
        pass
    if not create:
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    k = binascii.hexlify(os.urandom(32))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(k + b"\n")
    return k


def _mac(key, subject, sha):
    return hmac.new(key, ("pass|%s|%s" % (subject, sha)).encode(), hashlib.sha256).hexdigest()[:32]


def sign_proof(subject, sha, key=None):
    return "proof1.%s.%s.%s" % (subject, sha, _mac(key or proof_key(create=True), subject, sha))


def proof_problem(token, subject, root, store=None):
    """None when token is a pass proof for subject made with this machine's key on a commit of root's repository. store is
    the project whose lug it is, when that is not root."""
    if not token:
        return "no proof token: run the check through tools/verify.py and pass the token it prints on a pass with --proof"
    parts = str(token).strip().split(".")
    if len(parts) != 4 or parts[0] != "proof1" or not re.match(r"^[0-9a-f]{40}$", parts[2]):
        return "the proof token is malformed"
    _, subj, sha, mac = parts
    if subj != subject:
        return "the proof token is for %s, not %s" % (subj, subject)
    key = proof_key(store=store or root)
    if not key:
        return "no proof key on this machine (%s)" % proof_key_path(store or root)
    if not hmac.compare_digest(_mac(key, subject, sha), mac):
        return "the proof token does not match: it was not made by tools/verify.py on this machine"
    r = subprocess.run(["git", "-C", root, "cat-file", "-e", sha + "^{commit}"], capture_output=True)
    if r.returncode:
        return "the proof names commit %s, which is not in this project" % sha[:12]
    return None


LUG_NAMED = re.compile(r"\bB-\d{3,}\b")


def resolve_commit(root, ref):
    """The full sha of a commit named by ref, or None."""
    r = subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", "%s^{commit}" % ref], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def landing_problem(root, iid, sha=None, built_in=None):
    """None when a commit reachable from sha (the proven commit; else HEAD) names the lug and changes something besides
    harness bookkeeping (tidy.landed_ids reads main the same way); else why not (B-124: done that never reached a commit
    is spend with no result). A closing with --no-code REASON skips this and is counted apart. built_in (B-141) is the
    commit that built the lug when its message names another id by mistake: it counts as naming the lug, and must still
    be reachable from sha and change project files."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import wheelstate
        pol = wheelstate.policy()
    except Exception as e:  # noqa: BLE001
        return "cannot read the harness state policy (%s)" % str(e)[:80]
    ref = sha or "HEAD"
    git = lambda *x: subprocess.run(["git", "-C", root, "log", ref] + list(x), capture_output=True, text=True)
    r = git("--format=%x01%H%x00%s%n%b")
    if r.returncode:
        return "cannot read the commit history from %s: %s" % (ref[:12], r.stderr.strip()[:100])
    naming = set()
    if built_in:
        full = resolve_commit(root, built_in)
        if not full:
            return "--built-in %s is not a commit in %s" % (str(built_in)[:40], root)
        naming.add(full)
    for chunk in r.stdout.split("\x01")[1:]:
        h, _, msg = chunk.partition("\x00")
        if iid in LUG_NAMED.findall(msg):
            naming.add(h.strip())
    if naming:
        for chunk in git("--format=%x01%H", "--name-only").stdout.split("\x01")[1:]:
            lines = [l.strip() for l in chunk.splitlines() if l.strip()]
            if lines and lines[0] in naming and any(wheelstate.owned(f, root, pol) is None for f in lines[1:]):
                return None
    if built_in:
        return "the --built-in commit %s is not on %s or changes only harness files" % (str(built_in)[:12], ref[:12])
    return ("no commit on %s names %s and changes project files; commit the work with %s in the message, name the commit "
            "that built it with --built-in SHA when its message names another id, or close it with --no-code REASON when "
            "it is a state, config or decision change with no code" % (ref[:12], iid, iid))


def spoke_repo(root, name):
    """B-292: (path, None) for the registered spoke a hub-held lug's work lives in, else (None, why). A hub keeps lugs for
    work done in a spoke's own repository; its proof, landing and on-main checks then run in that repository. Only a
    spoke listed in spokes/active.json (this checkout's or the live checkout's) counts, by name or by path."""
    want = str(name or "").strip()
    if not want:
        return None, "--repo needs a spoke name"
    seen = False
    for base in dict.fromkeys([root, live_root(root)]):
        try:
            with open(os.path.join(base, "spokes", "active.json"), encoding="utf-8") as f:
                reg = json.load(f).get("active") or []
        except (OSError, ValueError, AttributeError):
            continue
        seen = True
        for s in reg:
            path = os.path.abspath(os.path.expanduser(str(s.get("path") or ""))) if isinstance(s, dict) else ""
            if path and (s.get("name") == want or path == os.path.abspath(os.path.expanduser(want))):
                if subprocess.run(["git", "-C", path, "rev-parse", "--git-dir"], capture_output=True).returncode:
                    return None, "spoke %s at %s is not a git repository" % (want, path)
                return path, None
    if not seen:
        return None, "--repo needs a hub: no spokes/active.json here"
    return None, "%s is not a registered spoke (spokes/active.json)" % want


def unlanded_problem(root, sha):
    """B-227: None when sha is reachable from the project's main/master branch (or there is none to check); else why not.
    A commit that lives only on a side branch is not done work."""
    if not sha or not any(subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", b], capture_output=True).returncode == 0
                          for b in ("main", "master")):
        return None
    ref = default_ref(root)
    if subprocess.run(["git", "-C", root, "merge-base", "--is-ancestor", sha, ref], capture_output=True).returncode == 0:
        return None
    return "the proven commit %s is not on %s yet; merge it first (done means on %s)" % (sha[:12], ref, ref)


def do_unlanded(root, a):
    """B-227 (report only): done lugs whose proven commit is still not on main after --days (default 1), with the wheel
    branch that holds it. Closed lugs are final in the store, so this names them for a person or a wake to act on."""
    st = load(root)
    now = datetime.datetime.now(datetime.timezone.utc)
    rows = []
    for iid, it in st["items"].items():
        if it.get("status") != "done":
            continue
        done = [e for e in it["history"] if e.get("event") == "status" and e.get("status") == "done" and e.get("proof")]
        parts = str(done[-1]["proof"]).split(".") if done else []
        proot = (spoke_repo(root, done[-1]["repo"])[0] or root) if done and done[-1].get("repo") else root
        if len(parts) != 4 or not re.match(r"^[0-9a-f]{40}$", parts[2]) or unlanded_problem(proot, parts[2]) is None:
            continue
        if landing_problem(proot, iid, default_ref(proot), done[-1].get("built_in")) is None:   # landed under another sha (a fold or a cherry-pick)
            continue
        try:
            age = (now - datetime.datetime.fromisoformat(str(it.get("closed")).replace("Z", "+00:00"))).total_seconds() / 86400
        except (ValueError, TypeError):
            age = 0
        if age < float(getattr(a, "days", 1)):
            continue
        br = subprocess.run(["git", "-C", proot, "branch", "--contains", parts[2], "--format=%(refname:short)", "--list", "wheel/*"],
                            capture_output=True, text=True).stdout.split()
        rows.append({"id": iid, "sha": parts[2][:12], "closed": it.get("closed"), "branch": br[0] if br else None})
    if getattr(a, "json", False):
        return json.dumps(rows)
    return "\n".join("%s done but %s is not on main (branch %s): lug.py reopen %s" % (r["id"], r["sha"], r["branch"] or "unknown", r["id"])
                     for r in rows) or "every done lug's proven commit is on main"


def do_reopen(root, a):
    """B-124: a done lug whose work never reached main goes back to ready. Done is otherwise final; this is the one way
    back, and only when main shows no landing: no commit on main names the lug and changes project files. A lug closed
    with --no-code, or one that landed (even by a fold or cherry-pick with a new sha), is refused."""
    need(a.reason and a.reason.strip(), "reopen needs --reason")
    with Locked(root) as lk:
        st = load(root)
        it = open_item(st, a.id)
        need(it["status"] == "done", "%s is %s; only a done lug can be reopened" % (a.id, it["status"]))
        last = [e for e in it["history"] if e.get("event") == "status" and e.get("status") == "done"][-1:]
        need(not (last and last[0].get("no_code")), "%s was closed with no code to land (%s)" % (a.id, last and last[0].get("no_code")))
        proot = (spoke_repo(root, last[0]["repo"])[0] or root) if last and last[0].get("repo") else root
        ref = default_ref(proot)
        need(ref != "HEAD", "%s has no main or master branch to judge the landing by" % a.id)
        need(landing_problem(proot, a.id, ref, last and last[0].get("built_in")) is not None, "%s has landed: a commit on %s names it and changes project files" % (a.id, ref))
        ev = {"event": "status", "id": a.id, "status": "ready", "from": "done", "by": a.by, "reason": a.reason.strip(), "reopen": True}
        branch = (getattr(a, "branch", None) or "").strip()
        if branch:
            ev["branch"] = branch
        lk.append(ev)
        return "%s done -> ready (reopened: not on %s)" % (a.id, ref)


def allowed_moves(it):
    ok = FLOW[it["status"]]
    if it["kind"] == "owner" and it["status"] == "doing":
        ok = ok + ["done"]
    return ok


def feature_problem(root, lug_id):
    """B-857: on the hub a lug moving to checking carries a feature promise (records/features/promises.jsonl: files, entry
    point, evidence, window and sample floor), or says why it ships nothing to review (--no-feature WHY). Looks in the
    live checkout and in the checkout the session stands in (its branch holds the row until it merges). None when met."""
    spots = {root}
    try:
        spots.add(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or root)
    except OSError:
        pass
    for r0 in spots:
        p = os.path.join(r0, "records", "features", "promises.jsonl")
        try:
            for l in open(p, encoding="utf-8"):
                if l.strip() and (json.loads(l).get("lug") == lug_id):
                    return None
        except (OSError, ValueError):
            continue
    return ("%s has no feature promise: record one (python3 tools/context_ledger.py feature %s --feature NAME --files F,G --entry "
            "hook|cron|caller|command --evidence PATH --metric M --from A --to B --window-days D --min-sessions N --by WHO), "
            "or say why it ships nothing to review: --no-feature WHY (B-857)" % (lug_id, lug_id))


def do_status(root, a):
    need(a.status in STATUSES, "status must be one of: " + ", ".join(STATUSES))
    need(a.reason and a.reason.strip(), "every status change needs --reason")
    with Locked(root) as lk:
        st = load(root)
        it = open_item(st, a.id)
        cur = it["status"]
        ok = allowed_moves(it)
        need(a.status in ok, "cannot move %s from %s to %s (allowed: %s)" % (a.id, cur, a.status, ", ".join(ok) or "nothing, it is closed"))
        c = live_claim(it)
        need(not (c and a.status == "doing" and c["by"] != a.by), "%s is claimed by %s until %s" % (a.id, c and c["by"], c and c["until"]))
        ev = {"event": "status", "id": a.id, "status": a.status, "from": cur, "by": a.by, "reason": a.reason.strip()}
        branch, gone = (getattr(a, "branch", None) or "").strip(), (getattr(a, "superseded", None) or "").strip()
        if a.status == "ready" or (a.status == "doing" and cur in ("ready", "blocked")):
            # B-223: built work is never forgotten. A lug with an unchecked wheel branch goes back to ready, or starts a
            # build, only naming the branch to continue from, or saying why that work is superseded.
            built = built_branches(root, a.id).get(a.id) or []
            need(not built or branch in built or gone,
                 "%s has built work not yet checked on %s: send a checker there (status checking), continue from it "
                 "(--branch %s), or say why it is superseded (--superseded WHY)" % (a.id, ", ".join(built), built[0] if built else ""))
            if built and branch in built:
                ev["branch"] = branch
            elif built:
                ev["superseded"] = {"branches": built, "why": gone[:300]}
        elif branch:
            ev["branch"] = branch
        if a.status == "checking" and is_hub(root):   # B-857: new moves to checking only; a lug already past it is not asked
            nf = (getattr(a, "no_feature", None) or "").strip()
            if nf:
                ev["no_feature"] = nf[:300]
            else:
                bad = feature_problem(root, a.id)
                need(not bad, bad or "")
        repo, proot = (getattr(a, "repo", None) or "").strip(), root
        if repo:
            need(a.status == "done", "--repo only applies when closing done")
            proot, bad = spoke_repo(root, repo)
            need(not bad, "%s cannot be marked done: %s" % (a.id, bad))
            ev["repo"] = repo
        auto, hub = it["kind"] == "autopilot", checker_hub(root) if a.status == "done" else None
        if a.status == "done" and (auto or (hub and held_command(it))):
            what = "an autopilot lug" if auto else "a lug whose check holds (or held) a command"
            way = ""
            if hub and repo:   # lug_done.py cannot check work in another repository
                way = (". The way to close it: python3 %s %s --check \"its check\" --cwd %s --no-close, then pass the token it "
                       "prints with --proof" % (shlex.quote(os.path.join(hub, "tools", "verify.py")), a.id, shlex.quote(proot)))
            elif hub and not auto and OWNER_EYES.search(str(it.get("check") or "")):   # lug_done.py leaves these to the owner
                way = (". The way to close it: python3 %s %s --check \"its command\" --no-close, then pass the token it prints "
                       "with --proof" % (shlex.quote(os.path.join(hub, "tools", "verify.py")), a.id))
            elif hub:
                way = (". The way to close it, whoever owns it (a separate checker runs the check and closes it on a pass): "
                       "python3 %s %s --root %s" % (shlex.quote(os.path.join(hub, "tools", "lug_done.py")), a.id, shlex.quote(root)))
            last = [e for e in it["history"] if e.get("event") == "status" and e["status"] in ("doing", "checking")]
            need(all(e.get("by") != a.by for e in last), "%s cannot be marked done by %s: a different checker must close %s%s" % (a.id, a.by, what, way))
            bad = proof_problem(getattr(a, "proof", None), a.id, proot, store=root)
            need(not bad, "%s cannot be marked done: %s%s" % (a.id, bad, way))
            ev["proof"] = a.proof.strip()
        if a.status == "done":
            nc = (getattr(a, "no_code", None) or "").strip()
            if nc:
                ev["no_code"] = nc
            else:
                sha = str(getattr(a, "proof", None) or "").split(".")
                bi = (getattr(a, "built_in", None) or "").strip()
                bad = landing_problem(proot, a.id, sha[2] if len(sha) == 4 and re.match(r"^[0-9a-f]{40}$", sha[2]) else None, bi or None)
                need(not bad, "%s cannot be marked done: %s" % (a.id, bad))
                if bi:
                    ev["built_in"] = resolve_commit(proot, bi)
                if len(sha) == 4 and re.match(r"^[0-9a-f]{40}$", sha[2]):
                    bad = unlanded_problem(proot, sha[2])
                    need(not bad, "%s cannot be marked done: %s" % (a.id, bad))
        lk.append(ev)
        stm = " ".join((getattr(a, "statement", None) or "").split())
        if a.status == "done" and stm:
            lk.append({"event": "edit", "id": a.id, "changes": {"statement": stm[:200]}, "by": a.by, "reason": "changelog statement"})
        return "%s %s -> %s%s" % (a.id, cur, a.status, name_line(it))


def do_rank(root, a, target=None):
    need(a.reason and a.reason.strip(), "every rank change needs --reason")
    with Locked(root) as lk:
        events = read_events(root)
        st = fold(events)
        open_item(st, a.id)
        need(a.id in st["order"], "%s is closed and has no rank" % a.id)
        old = st["order"].index(a.id) + 1
        n = len(st["order"])
        if target is None:
            anchor = a.above or a.below
            need(anchor and anchor in st["order"], "%s is not an open lug" % anchor)
            need(anchor != a.id, "cannot move a lug relative to itself")
            rest = [i for i in st["order"] if i != a.id]
            idx = rest.index(anchor)
            rank = idx + 1 if a.above else idx + 2
        else:
            need(1 <= target <= n, "rank must be between 1 and %d" % n)
            rank = target
        ev = {"event": "rank", "id": a.id, "rank": rank, "from": old, "pinned": bool(a.pin), "by": a.by, "reason": a.reason.strip()}
        if target is None:
            ev["anchor"] = a.above or a.below
        st2 = fold(events + [dict(ev, at=now())])
        ev["rank"] = st2["items"][a.id]["rank"]
        lk.append(ev)
        return "%s rank %d -> %d" % (a.id, old, ev["rank"])



PROOF_TAIL = re.compile(r"\s*Proven by `[^`\n]+` passing\.\s*$")


def proof_appended(old, new):
    """B-864: True when new is the old check, unchanged, with only a "Proven by `CMD` passing." sentence added, and the old
    one named no command: a lug in checking may take that edit (tools/wake.py write_checks), never any other."""
    old, new = (old or "").rstrip(), (new or "").rstrip()
    return bool(old) and not check_command(old) and new.startswith(old) and bool(PROOF_TAIL.fullmatch(new[len(old):]))


def do_edit(root, a):
    need(a.reason and a.reason.strip(), "every edit needs --reason")
    with Locked(root) as lk:
        st = load(root)
        it = open_item(st, a.id)
        ch = {}
        for k in ("title", "goal", "check"):
            v = getattr(a, k)
            if v is not None and v != it.get(k):
                ch[k] = v
        for k in ("value", "effort"):
            v = getattr(a, k)
            if v is not None and v != it.get(k):
                intrange(v, k)
                ch[k] = v
        if a.kind is not None and a.kind != it["kind"]:
            need(a.kind in KINDS, "kind must be owner or autopilot")
            ch["kind"] = a.kind
        if getattr(a, "urgency", None) is not None and (getattr(a, "urgency", None) != urgency_of(it) or not it.get("urgency_set")):
            need(getattr(a, "urgency", None) in URGENCIES, "urgency must be next_session or whenever")
            ch["urgency"] = getattr(a, "urgency", None)
        if getattr(a, "klass", None) is not None and a.klass != it.get("class"):
            need(a.klass in CLASSES, "class must be build or maintain")
            ch["class"] = a.klass
        if getattr(a, "tier", None) == "none":   # the rollback: unmark the lug
            if it.get("tier"):
                ch["tier"] = None
        elif getattr(a, "tier", None) is not None and a.tier != it.get("tier"):
            need(a.tier in TIERS, "tier must be haiku, sonnet or none")
            probe = dict(it, tier=a.tier, **{k: ch[k] for k in ("title", "goal", "check") if k in ch})
            need(not tier_problem(probe), tier_problem(probe) or "")
            ch["tier"] = a.tier
        gain = getattr(a, "gain", None)
        if gain is not None and gain.strip() != it.get("gain"):
            need(not gain_problem(gain), gain_problem(gain) or "")
            ch["gain"] = gain.strip()
        reach = getattr(a, "reach", None)
        if reach is not None and reach != it.get("reach"):   # B-222: work whose effect reaches every spoke weighs more in reorder
            need(reach in REACHES, "reach must be spokes or project")
            ch["reach"] = reach
        loss = getattr(a, "loss", None)
        if loss is not None and loss != it.get("loss"):   # B-884: what slips away while the lug waits
            need(1 <= loss <= 5, "loss must be 1 to 5")
            ch["loss"] = loss
        after = getattr(a, "after", None)
        if after is not None:   # B-132: the lugs this one waits on, kept as a list; an empty value clears it
            ids = [x for x in re.split(r"[\s,]+", after.strip()) if x]
            need(all(re.match(r"^B-\d+$", x) for x in ids), "--after takes lug ids like B-117, comma-separated")
            need(a.id not in ids, "%s cannot wait on itself" % a.id)
            need(all(x in st["items"] for x in ids), "--after names a lug that does not exist: %s" % ", ".join(x for x in ids if x not in st["items"]))
            if ids != list(it.get("after") or []):
                ch["after"] = ids
        need(ch, "nothing to change")
        for k in ("check", "kind"):
            if k == "check" and k in ch and it["status"] == "checking" and proof_appended(it.get("check"), ch["check"]):
                continue   # B-864: the prose kept whole and its own test run added: nothing the checker judges is weakened
            need(not (k in ch and it["status"] in ("doing", "checking")),
                 "%s is %s: its %s cannot change while it is built or checked (move it to ready or blocked first)" % (a.id, it["status"], k))
        kind, chk = ch.get("kind", it["kind"]), ch.get("check", it.get("check"))
        need(kind != "autopilot" or (chk and chk.strip()), "an autopilot lug needs a check")
        if "goal" in ch and it.get("initiative") in st["inits"]:
            g = st["inits"][it["initiative"]]["goal"]
            need(str(ch["goal"]) == str(g), "%s belongs to %s, which serves goal %s; link it to an initiative of that goal (lug link ID I-### --reason ...) or edit the initiative's goal" % (a.id, it["initiative"], g))
        lk.append({"event": "edit", "id": a.id, "changes": ch, "by": a.by, "reason": a.reason.strip()})
        return "%s edited: %s" % (a.id, ", ".join(sorted(ch)))


def do_release_deps(root, a):
    """B-132: a blocked lug that waits on other lugs (its `after` list) returns to ready once every one of them is done.
    A dependency that is dropped never lifts the block: the lug stays blocked for someone to decide."""
    with Locked(root) as lk:
        st = load(root)
        freed = []
        for iid in list(st["items"]):
            it = st["items"][iid]
            deps = list(it.get("after") or [])
            if it["status"] != "blocked" or not deps:
                continue
            if all((st["items"].get(d) or {}).get("status") == "done" for d in deps):
                why = "%s done: the block lifts" % ", ".join(deps)
                ev = {"event": "status", "id": iid, "status": "ready", "from": "blocked", "by": a.by, "reason": why}
                built = built_branches(root, iid).get(iid) or []
                if built:   # B-223: the parked work travels with the lug
                    ev["branch"] = built[0]
                lk.append(ev)
                lk.append({"event": "edit", "id": iid, "changes": {"after": []}, "by": a.by, "reason": "its dependencies are done"})
                freed.append(iid)
        return ("released: " + ", ".join(freed)) if freed else "released: none"


# ---------- reorder (B-222): the backlog orders itself for return on effort ----------
TIER_WEIGHT = {"P0": 1.0, "P1": 0.75, "P2": 0.55, "P3": 0.4}
UNKNOWN_TIER = 0.6
SPREAD_RE = re.compile(r"\b(?:every|all|each|other)\s+(?:spoke|project)s?\b|\bspokes\b|\bthe kit\b|\bkit (?:part|install|rollout|release)\b", re.I)
IN_MOTION = ("doing", "checking")
KEEP_TOP = 3
REACHES = ("spokes", "project")


def built_branches(root, iid=None):
    """Unmerged built work: lug id -> its wheel branches (wheel/...-B-###) holding commits not on main, newest first.
    The work is paid for and only needs checking, so the store never lets it be forgotten (B-223)."""
    out = {}
    try:
        pat = "refs/heads/wheel/*-%s" % iid if iid else "refs/heads/wheel/"
        p = subprocess.run(["git", "-C", root, "for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", pat],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return out
    if p.returncode != 0:
        return out
    base = None
    for name in p.stdout.split():
        m = re.search(r"-(B-\d+)$", name)
        if not m or (iid and m.group(1) != iid):
            continue
        base = base or default_ref(root)
        c = subprocess.run(["git", "-C", root, "rev-list", "--count", "%s..%s" % (base, name)], capture_output=True, text=True)
        if c.returncode == 0 and c.stdout.strip() not in ("", "0"):
            out.setdefault(m.group(1), []).append(name)
    return out


def built_lugs(root):
    """Lug ids with unmerged built work on a wheel branch (see built_branches)."""
    return set(built_branches(root))


def goal_weights(root, path=None, project=None):
    """Initiative id -> (weight, label) from the hub's computed priorities (plans/priorities.json): the tier's weight,
    easing by 4% per place within the tier so the computed order counts too. No file: every initiative weighs the same."""
    path = path or os.environ.get("WHEEL_PRIORITIES") or os.path.join(root, "plans", "priorities.json")
    project = project or os.path.basename(os.path.normpath(root))
    try:
        pri = json.load(open(path, encoding="utf-8")).get("priority") or {}
    except (OSError, ValueError):
        return {}
    out = {}
    for tier, keys in pri.items():
        for n, key in enumerate(keys or []):
            proj, _, ini = str(key).rpartition(":")
            if proj == project and ini:
                out[ini] = (TIER_WEIGHT.get(tier, UNKNOWN_TIER) * max(0.6, 1 - 0.04 * n), tier)
    return out


def stakes_of(root, path=None, project=None):
    """Initiative id -> the owner's Stake (100, 90, 60, 30, 10) for this project, from the hub's plans/priorities.json
    'stake' map (B-819). No file or no map: empty, and plan_order keeps its older value/effort score."""
    path = path or os.environ.get("WHEEL_PRIORITIES") or os.path.join(root, "plans", "priorities.json")
    project = project or os.path.basename(os.path.normpath(root))
    try:
        raw = json.load(open(path, encoding="utf-8")).get("stake") or {}
    except (OSError, ValueError):
        return {}
    return {k.rpartition(":")[2]: v for k, v in raw.items() if k.rpartition(":")[0] == project and isinstance(v, (int, float))}


def focus_of(root):
    try:
        return (json.load(open(os.path.join(root, ".wheel", "config.json"), encoding="utf-8")) or {}).get("focus_initiative")
    except (OSError, ValueError):
        return None


def deps_of(it, open_ids):
    deps = [d for d in (it.get("after") or []) if d in open_ids]
    for text in (it.get("title"), it.get("check")):
        for m in NEEDS_RE.finditer(text or ""):
            deps += [d.upper() for d in re.findall(r"B-\d+", m.group(1), re.I) if d.upper() in open_ids]
    return [d for d in dict.fromkeys(deps) if d != it["id"]]


def plan_order(st, built=(), weights=None, focus=None, keep=KEEP_TOP, stakes=None):
    """The order the backlog should have, and one plain reason per lug. Bands, then return on effort:
    the promised top `keep` stay; then work already built or in motion; then the rest by
    value / effort x goal weight x lifts (spoke reach, wanted before the next session, a fix, the focus goal);
    unapproved and blocked work sinks. Outside the promised top (which holds as promised, its waits named in the reason),
    a lug never ranks above an open lug it waits for; a wait on an owner-pinned lug counts as met. Owner pins hold their place.
    With `stakes` (B-819, the owner's goal order) the rest ranks by the shared return (B-884: Stake x Share / effort,
    lifted by reach, step and loss); work in an initiative with no Stake sinks. The filer's value no longer counts."""
    weights = weights or {}
    stakes = stakes or {}
    order = [i for i in st["order"] if i in st["items"]]
    pinned = st["pinned"]
    free = [i for i in order if i not in pinned]
    live = [i for i in free if st["items"][i]["status"] != "blocked"]   # a blocked lug is no promise
    # B-916: started work (doing, checking) leads the promised top, so it never sits below a lug not yet begun
    live = [i for i in live if st["items"][i]["status"] in IN_MOTION] + [i for i in live if st["items"][i]["status"] not in IN_MOTION]
    kept = live[:max(keep, 0)]
    open_ids = set(order)
    why, key = {}, {}
    for iid in free:
        it = st["items"][iid]
        w, tier = weights.get(it.get("initiative"), (UNKNOWN_TIER if weights else 1.0, None))
        roi = (it.get("value") or 1) / float(max(it.get("effort") or 1, 1)) * w
        notes = ["value %s for effort %s" % (it.get("value"), it.get("effort"))]
        if tier:
            notes.append("%s goal %s" % (tier, it.get("initiative")))
        text = "%s %s" % (it.get("title") or "", it.get("check") or "")
        if it.get("reach") == "spokes" or (it.get("reach") != "project" and SPREAD_RE.search(text)):
            roi *= 1.5
            notes.append("reaches the spokes")
        if urgency_of(it) == "next_session":
            roi *= 1.4
            notes.append("wanted before the next session")
        if FIX_RE.search((it.get("title") or "").split(":")[0]):
            roi *= 1.2
            notes.append("a fix")
        if focus and it.get("initiative") == focus:
            roi *= 1.2
            notes.append("the focus goal")
        band = 2
        if iid in kept:
            band, notes = 0, ["kept in the promised top %d" % keep] + notes
        elif it["status"] == "blocked":
            band = 4
            notes.insert(0, "blocked" + (" (a built branch waits for the block to lift)" if iid in built else ""))
        elif it["status"] in IN_MOTION or iid in built:
            band = 1
            notes.insert(0, "already built, needs checking and merging" if iid in built else "in motion (%s)" % it["status"])
        elif it["status"] == "proposed":
            band = 3 if it["kind"] == "owner" else 2
            roi *= 0.7
            notes.insert(0, "not approved yet")
        if stakes and band != 0:
            stake = stakes.get(it.get("initiative"), 0)
            ret = shared_return(st, it, stake)
            notes = [n for n in notes if not n.startswith(("value ", "wanted before", "a fix", "the focus"))]
            notes.append("Stake %s in the owner's goal order" % stake if stake else "no Stake in the owner's goal order")
            notes.append("effort %s" % it.get("effort"))
            if ret is not None:
                notes.append("shared return %.4f" % ret)
            key[iid] = (band, (1 if it["status"] == "proposed" else 0, 0 if ret is not None else 1, -ret if ret is not None else -roi))
        else:
            key[iid] = (band, (kept.index(iid),) if band == 0 else (-roi,))
        why[iid] = notes
    ranked = sorted(free, key=lambda i: (key[i], free.index(i)))
    # dependencies: place each lug only after the open lugs it waits for (a cycle falls back to rank order)
    placed, out, pending = set(), [], list(ranked)
    while pending:
        free_now = [i for i in pending if all(d in placed or d not in open_ids or d in pinned for d in deps_of(st["items"][i], open_ids))]
        pick = next((i for i in pending if i in kept), None) or (free_now or pending)[0]   # the promised top holds even over a wait
        deps = deps_of(st["items"][pick], open_ids)
        if deps:
            why[pick].append("waits for " + ", ".join(deps))
        pending.remove(pick)
        placed.add(pick)
        out.append(pick)
    for iid in pinned:
        if iid in st["items"]:
            why[iid] = ["pinned by the owner"]
    return repin(out + [p for p in pinned if p in open_ids], pinned), why


def stale_lugs(st, days=14, now_t=None):
    now_t = now_t or time.time()
    return [it["id"] for it in open_items(st) if it.get("urgency") != "next_session" and secs(it.get("updated") or it.get("added") or "") and
            now_t - secs(it.get("updated") or it.get("added")) > days * 86400]


def do_reorder(root, a):
    need(os.path.isfile(log_path(root)), "%s holds no backlog (.wheel/backlog.jsonl): nothing to reorder" % root)
    project = a.project or os.path.basename(os.path.normpath(root))
    weights = goal_weights(root, a.priorities, project)
    stakes = stakes_of(root, a.priorities, project)
    built = built_lugs(root)
    focus = focus_of(root)
    with (Locked(root) if a.write else _NoLock()) as lk:
        events = read_events(root)
        st = fold(events)
        target, why = plan_order(st, built, weights, focus, a.keep, stakes)
        moves = []
        if a.write:
            cur = list(st["order"])
            for pos, iid in enumerate(target, 1):
                if iid in st["pinned"] or cur.index(iid) + 1 == pos:
                    continue
                ev = {"event": "rank", "id": iid, "rank": pos, "from": cur.index(iid) + 1, "pinned": False, "by": a.by,
                      "reason": "reorder: " + "; ".join(why.get(iid) or [])[:300]}
                events.append(dict(lk.append(ev)))
                st = fold(events)
                cur = list(st["order"])
                moves.append(iid)
        else:
            moves = [i for n, i in enumerate(target) if st["order"][n] != i]
    rows = ["%s order (%d lug%s %s):" % (project, len(moves), "" if len(moves) == 1 else "s", "moved" if a.write else "would move")]
    for n, iid in enumerate(target[: a.n], 1):
        it = st["items"][iid]
        rows.append("  #%d %s [%s, %s] %s" % (n, iid, it["kind"], it["status"], (it.get("title") or "")[:70]))
        rows.append("      why: %s" % "; ".join(why.get(iid) or []))
    stale = [i for i in stale_lugs(st) if i not in target[: a.n]]
    if stale:
        rows.append("Untouched for two weeks, bump or drop? %s" % ", ".join(stale[:12]))
    return "\n".join(rows)


def do_archive(root, a):
    """B-1232: move every event of the lugs closed (done or dropped) more than --days ago from the live log to
    .wheel/backlog-archive.jsonl. Every lug.py command reads both files, so state, history and the views do not change;
    the live log stays a complete record of every open lug for tools that read it raw. Dry run unless --write."""
    need(os.path.isfile(log_path(root)), "%s holds no backlog (.wheel/backlog.jsonl): nothing to archive" % root)
    need(a.days >= 1, "--days must be 1 or more")
    cutoff = iso(secs(now()) - a.days * 86400)
    with (Locked(root) if a.write else _NoLock()):
        raw = [l for l in open(log_path(root), encoding="utf-8").read().splitlines() if l.strip()]
        live, bad = [], []   # B-1247: unreadable lines stay out of the merge (they would all read as one event) and go
        for n, line in enumerate(raw, 1):   # back into the live log word for word, after the same readable events
            try:
                ev = json.loads(line)
                if not isinstance(ev, dict):
                    raise ValueError
            except ValueError:
                bad.append((len(live), line))
                continue
            ev["_raw"] = line
            live.append(ev)
        whole = merge_archive(live, read_archive(root))
        st = fold(whole)
        move = {iid for iid, it in st["items"].items() if it["status"] in CLOSED and (it.get("updated") or "") < cutoff}
        keep, arch, moved, good, prev, seen, moved_ids = [], [], 0, 0, "", 0, set()
        for ev in whole:
            if "_raw" in ev:
                while bad and bad[0][0] <= seen:
                    keep.append(bad.pop(0)[1])
                seen += 1
            if "_raw" in ev and not (ev.get("event") and ev.get("id") in move):
                keep.append(ev["_raw"])
                good += 1   # anchors count readable live events only, as read_live_events does
                prev = _key(ev)
                continue
            row = {k: v for k, v in ev.items() if not k.startswith("_")}
            row["_after"], row["_prev"] = good, prev
            arch.append(json.dumps(row, ensure_ascii=False))
            if "_raw" in ev:
                moved += 1
                moved_ids.add(ev.get("id"))
        keep.extend(line for _, line in bad)
        before = os.path.getsize(log_path(root))
        after = sum(len(l.encode("utf-8")) + 1 for l in keep)
        if a.write and moved:
            saved = {p: (open(p, "rb").read() if os.path.exists(p) else None) for p in (archive_path(root), log_path(root))}
            for path, lines in ((archive_path(root), arch), (log_path(root), keep)):   # archive first: a crash leaves duplicates, which merge_archive drops
                tmp = path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write("".join(l + "\n" for l in lines))
                os.replace(tmp, path)
            again = fold(read_events(root))
            if _state_dump(again) != _state_dump(st):   # B-1247: the whole folded state, not just the order and the ids
                for path in (log_path(root), archive_path(root)):   # put both files back as they were, live log first
                    if saved[path] is None:
                        os.remove(path)
                    else:
                        with open(path + ".tmp", "wb") as f:
                            f.write(saved[path])
                        os.replace(path + ".tmp", path)
                need(False, "the archive would have changed the folded state, so both files were put back; report this (B-1232)")
    gone = sorted(i for i in move)
    if a.write and moved:
        a.commit_subject = "Lug archive: %d lug%s moved" % (len(moved_ids), "" if len(moved_ids) == 1 else "s")
    return "archive: %d lug(s) closed before %s, %d event(s); live log %d -> %d bytes%s%s" % (
        len(gone), cutoff[:10], moved, before, after if moved else before,
        "" if a.write else " (dry run; --write --by WHO moves them)",
        ("\n  " + ", ".join(gone[:20]) + (" and %d more" % (len(gone) - 20) if len(gone) > 20 else "")) if gone and moved else "")


def _state_dump(st):
    """The folded state as text without the line numbers (`_line`, which an archive changes by design)."""
    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if not str(k).startswith("_")}
        if isinstance(x, (list, tuple)):
            return [strip(v) for v in x]
        if isinstance(x, set):
            return sorted(strip(v) for v in x)
        return x
    return json.dumps(strip(st), sort_keys=True, default=str)


class _NoLock:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def do_link(root, a):
    with Locked(root) as lk:
        st = load(root)
        it = open_item(st, a.id)
        ini = get_init(st, a.initiative)
        need(not ini["closed"], "%s is closed; no lug can join it" % a.initiative)
        need(it.get("initiative") != a.initiative, "%s already belongs to %s" % (a.id, a.initiative))
        need(not it.get("initiative") or (a.reason and a.reason.strip()), "%s belongs to %s; moving it needs --reason" % (a.id, it.get("initiative")))
        need(not it.get("goal") or str(it["goal"]) == str(ini["goal"]) or (a.reason and a.reason.strip()),
             "%s serves goal %s but %s serves goal %s; give --reason to move it (its goal then becomes %s)" % (a.id, it["goal"], a.initiative, ini["goal"], ini["goal"]))
        ev = {"event": "link", "id": a.id, "initiative": a.initiative, "from": it.get("initiative"), "by": a.by,
              "reason": (a.reason or "").strip() or "grouped under %s" % a.initiative}
        lk.append(ev)
        if str(it.get("goal") or "") != str(ini["goal"]):
            lk.append({"event": "edit", "id": a.id, "changes": {"goal": ini["goal"]}, "by": a.by,
                       "reason": "goal taken from %s" % a.initiative})
        return "%s -> %s %s" % (a.id, a.initiative, ini["title"])


def do_claim(root, a):
    need(a.lease and a.lease > 0, "--lease must be a positive number of minutes")
    with Locked(root) as lk:
        st = load(root)
        it = open_item(st, a.id)
        need(it["status"] not in CLOSED, "%s is %s and cannot be claimed" % (a.id, it["status"]))
        need(it["status"] != "blocked", "%s is blocked" % a.id)
        c = live_claim(it)
        need(not c or c["by"] == a.by, "%s is claimed by %s until %s" % (a.id, c and c["by"], c and c["until"]))
        if it["kind"] == "autopilot":
            ini = st["inits"].get(it.get("initiative"))
            need(ini is not None, "%s is in no initiative, so it has no autopilot budget" % a.id)
            need(ini["owner_signoff"].get("status") == "yes", "%s has no owner sign-off yet, so %s has no autopilot budget" % (ini["id"], a.id))
        t = now()
        until = iso(secs(t) + int(round(a.lease * 60)))
        lk.append({"event": "claim", "id": a.id, "by": a.by, "lease": a.lease, "until": until, "renew": bool(c)})
        return "%s %s by %s until %s%s" % (a.id, "renewed" if c else "claimed", a.by, until, name_line(it))


def do_release(root, a):
    with Locked(root) as lk:
        st = load(root)
        it = open_item(st, a.id)
        c = it.get("claim")
        need(c, "%s is not claimed" % a.id)
        need(c["by"] == a.by or not live_claim(it), "%s is claimed by %s until %s; only they can release it" % (a.id, c["by"], c["until"]))
        lk.append({"event": "release", "id": a.id, "by": a.by, "reason": (a.reason or "").strip() or "released"})
        return "%s released" % a.id


# ---------- writing check ----------
PLACEHOLDERS = {"tbd", "tba", "todo", "to do", "n/a", "na", "none", "x", "xx", "xxx", "misc", "-", "--", "?", "??", "...",
                "placeholder", "fill in", "fill me in", "later", "etc", "same", "see above", "lorem ipsum"}
PLACEHOLDER_RE = re.compile(r"(\btbd\b|\btba\b|\btodo\s*:|\bn/a\b|\.\.\.|…|\blorem\b|\bipsum\b|\bxxx+\b|\bfill (me )?in\b|\bplaceholder\b)", re.I)
# "TODO" in capitals is a marker left to fill in; a lower-case "todo" can be the product's own word (a todo list)
TODO_RE = re.compile(r"\bTODO\b")
MIN_WORDS = {"title": 4, "outcome": 8, "why_now": 6, "scope_in": 3, "scope_out": 2, "done_when": 8}
VAGUE_RE = re.compile(r"\b(better|improved?|improves|nicer|good|great|easier|faster|robust|properly|appropriate(ly)?|as needed|somehow|"
                      r"more or less|ideally|hopefully|reasonabl[ey]|polished|optimi[sz]ed|enhanced?|streamlined?)\b", re.I)
CHECK_RE = re.compile(r"(\d|\b(pass(es|ed)?|test(s|ed)?|prints?|shows?|returns?|lists?|renders?|live|deployed|merged|exists?|"
                      r"written( down)?|recorded|claimed|signed|confirmed|sent|published|counts?|measured|logged|answers?|"
                      r"opens?|loads?|every|all|each|at least|at or above|or more|no more than|zero|none of|one|two|three|"
                      r"four|five|ten|first)\b)", re.I)


def words(s):
    return len(re.findall(r"[A-Za-z0-9][\w'/-]*", s or ""))


def text_problem(field, text):
    """Why this text is not a written section, or None when it is."""
    s = (text or "").strip()
    if not s:
        return "%s is empty" % INIT_LABELS.get(field, field)
    low = re.sub(r"[\s.!]+$", "", s.lower())
    if low in PLACEHOLDERS or PLACEHOLDER_RE.search(s) or TODO_RE.search(s):
        return "%s is placeholder text (%r)" % (INIT_LABELS.get(field, field), s[:40])
    n = MIN_WORDS.get(field)
    if n and words(s) < n:
        return "%s is too short to stand on its own (%d words, at least %d)" % (INIT_LABELS.get(field, field), words(s), n)
    return None


def checkable_problem(text):
    """A done_when must say what someone can look at and confirm: a number, or a concrete observable result,
    and no vague comparative ("better", "improved") unless a number pins it down."""
    s = text or ""
    if not CHECK_RE.search(s):
        return "done when is not checkable: name a result someone can look at (a count, a test that passes, a page that is live, something written down)"
    v = VAGUE_RE.search(s)
    if v and not re.search(r"\d", s):
        return "done when is not checkable: %r is a judgment, not a check; pin it to a number or an observable result" % v.group(0)
    return None


def agreed_goals(root):
    """Goal numbers agreed with the owner, read from .wheel/spoke.md ("## Owner's goals" or "## Goals"), with their
    short labels. Empty when the project has no spoke file (then any whole number is accepted)."""
    p = os.path.join(root, ".wheel", "spoke.md")
    goals, on = {}, False
    if not os.path.exists(p):
        return goals
    cur = None
    for line in open(p, encoding="utf-8"):
        if line.startswith("## "):
            on = bool(re.match(r"##\s+(owner'?s\s+)?(agreed\s+)?goals\b", line.strip(), re.I))
            cur = None
            continue
        h = re.match(r"\s+Handling:\s*(.+)", line) if on and cur else None   # B-1127: one plain line beneath a goal
        if h:
            goals[cur]["handling"] = h.group(1).strip()
            continue
        m = re.match(r"\s*(\d+)\.\s+(.*)", line) if on else None
        if m:
            cur = m.group(1)
            body = m.group(2).strip()
            b = re.match(r"\*\*(.+?)\*\*\s*(.*)", body)
            label = b.group(1).rstrip(":") if b else body.split(":")[0]
            text = re.sub(r"\s*\*?\(later\)\*?\s*$", "", (b.group(2) if b else body)).strip()
            goals[m.group(1)] = {"label": label.strip(), "text": text[:1].upper() + text[1:], "later": "(later)" in body,
                              "done": bool(re.search(r"\(done\)|\[x\]|\u2713", body, re.I)), "handling": None}
    return goals


def is_live(root):
    """B-1101: the project publishes live (.wheel/config.json publishes_live)."""
    try:
        return bool((json.load(open(os.path.join(root, ".wheel", "config.json"), encoding="utf-8")) or {}).get("publishes_live"))
    except (OSError, ValueError, AttributeError):
        return False


def live_problems(ini):
    """B-1101: what an initiative on a live project lacks: a launch envelope, a pre-flight ask list, and a done-when that
    ends in a live probe (the step that proves it on the running product)."""
    out = []
    for f in LIVE_FIELDS:
        s = (ini.get(f) or "").strip()
        label = LIVE_LABELS[f]
        if not s:
            out.append("%s is missing: a live project's initiative needs it so one sign-off covers the launch (--%s)" % (label, f))
        elif text_problem(f, s) or words(s) < LIVE_MIN_WORDS[f]:
            out.append("%s is placeholder or too short (at least %d words)" % (label, LIVE_MIN_WORDS[f]))
    if not PROBE_RE.search(ini.get("done_when") or ""):
        out.append("done when must name a live probe (a live check, live URL, smoke check or probe that proves it on the running product)")
    return out


def init_problems(ini, goals, live=False):
    out = []
    for f in INIT_FIELDS:
        if f == "goal":
            g = str(ini.get("goal") or "").strip()
            if not g:
                out.append("goal is missing")
            elif not g.isdigit():
                out.append("goal must be an agreed goal number, not %r" % g)
            elif goals and g not in goals:
                out.append("goal %s is not one of the agreed goals (%s)" % (g, ", ".join(sorted(goals))))
            continue
        p = text_problem(f, ini.get(f))
        if p:
            out.append(p)
    if not any(p.startswith("done when") for p in out):
        p = checkable_problem(ini.get("done_when"))
        if p:
            out.append(p)
    if live:
        out += live_problems(ini)
    return out


# production and deploy work is the owner's: an autopilot lug must not apply a migration to production, deploy to
# production, change production data or settings, or need credentials (trial 1 of the spoke wake)
OWNER_WORK = [
    (re.compile(r"\bmigrat\w*\b[^.;]{0,60}\bprod(uction)?\b|\bprod(uction)?\b[^.;]{0,60}\bmigrat\w*\b", re.I),
     "applies a migration to production"),
    (re.compile(r"\bdeploy\w*\b[^.;]{0,60}\bprod(uction)?\b|\bprod(uction)?\b[^.;]{0,40}\bdeploy\w*\b|\bpromote\w*\b[^.;]{0,30}\bprod(uction)?\b", re.I),
     "deploys to production"),
    (re.compile(r"\bprod(uction)?\s+(data|database|db|settings?|config\w*|secrets?|env\w*)\b", re.I),
     "changes production data or settings"),
    (re.compile(r"\bcredentials?\b|\bapi[ -]?keys?\b|\bpasswords?\b", re.I), "needs credentials"),
]
NEGATION = re.compile(r"\b(no|not|without|never|nor|doesn'?t|don'?t)\b[^.;]{0,25}$", re.I)


def owner_work_reason(*texts):
    """Why an autopilot lug's title or check looks like owner work, or None."""
    for text in texts:
        for rx, why in OWNER_WORK:
            for m in rx.finditer(text or ""):
                if not NEGATION.search(text[: m.start()]):
                    return why
    return None


COMMAND_RE = re.compile(r"`([^`\n]+)`")


def check_command(check):
    """The first backticked command in a check (a span whose first word looks like a program or path), or None.
    A check with none cannot be failed by a checker, so no wake may pick the lug (B-131)."""
    for m in COMMAND_RE.finditer(check or ""):
        span = m.group(1).strip()
        if re.match(r"[A-Za-z0-9_./~$-][^\s]*(\s|$)", span) and re.search(r"[A-Za-z]", span):
            return span
    return None


# B-1680: words in a check that mean the owner must look himself, so a checker does not close it for them (the same
# pattern as the hub's tools/verify.py OWNER_EYES; backlog_test.py holds the two equal).
OWNER_EYES = re.compile(r"\b(walk-?through|by eyes?|eyeball\w*|in his words|his (eyes|words|yes|phone|review|pick|call)"
                        r"|he (says|sees|confirms|approves|likes|picks|chooses|answers|signs|decides)|signs? off"
                        r"|looks? (right|good|clean|designed)|reads? (right|well|clearly)|feels?|visual(ly)?|screenshots?"
                        r"|judge[sd]?|decides?|taste|by hand|manually"
                        # "owner" counts only as an ask for their eyes or word, never as a mention (B-1686)
                        r"|owner(,? (has|have|is|will|must|then|also|later))? (confirm(s|ed)?|sees?|seen|saw|approve[sd]?|says?|said|likes?"
                        r"|picks?|picked|chooses?|chose|chosen|answers?|answered|signs?|signed|decided|accepts?|reads|looks?|looked"
                        r"|checks|adopts?|taps?|opens?|tries|ticks?|marks|replies|tells|runs|clicks|scans|enters)"
                        r"|owner(,? (has|have|is|will|must|then|also|later))? (reviews?|reviewed|agree[sd]?|verif(y|ies|ied)"
                        r"|(review|agree|verify|confirm|see|approv|say|lik|pick|choos|answer|sign|decid|accept|read|look|check"
                        r"|adopt|tapp|open|try|tick|mark|reply|tell|runn|click|scann|enter)e?ing)"
                        r"|owner (decisions?|look|verdict|go[- ]ahead)|owner['’]s( [\w-]+){0,3} (decision|look|review)"
                        r"|owner can (see|open|read|tap|use)|owner to (see|approve|confirm|check|review|pick|choose|decide|sign)"
                        r"|owner['’]s (own )?(eyes?|yes|no|ok(ay)?|word|say|phone|iphone|ipad|device|screen|browser|review|pick|call"
                        r"|choice|answer|approval|sign[- ]?off|go[- ]ahead|verdict|confirmation|decision|reply|tap)"
                        r"|in (the )?owner['’]s (own )?words|owner (yes|ok|okay|approval|confirmation|sign[- ]?off|eyes|review|pick)"
                        r"|owner[- ](confirm|approv|sign)(s|ed)|by the owner|asks? the owner|show(s|n)? (it )?(to )?the owner"
                        r"|(yes|ok|okay|approval|confirmation|word|answer) from the owner)\b", re.I)


# B-1686: a command written without backticks ("the command false exits 0") is still one a checker can run
BARE_COMMAND_RE = re.compile(
    r"\bcommand\b(?! line\b)[^.;\n]{0,80}?\b(exits?|returns?|succeeds|passes|fails)\b"
    r"|\b(python3?|bash|sh)\s+(-\S+\s+)*[\w./~$-]+\.(py|sh)\b"
    r"|\b(python3?\s+-m\s+\w+|(bun|npm|pnpm|yarn)( run)? test)\b"
    # pytest as a command: with arguments, a result, or alone; "explains pytest usage" is prose
    r"|\bpytest(?=\s+(-\S|[\w.~-]*/|[\w./-]+\.py\b))"
    r"|\bpytest\b[^.;\n]{0,40}?\b(exits?|passes|pass|succeeds|fails|green)\b"
    r"|\b(run|runs|running|under|with)\s+pytest\b|^\s*pytest\s*$"
    r"|[\w./~-]+\.(py|sh)\b[^.;\n]{0,40}?\b(exits?|passes)\b"
    r"|\bexits?\s+(with\s+)?((code|status)\s+)?(0|zero|non-?zero)\b", re.I)


# what a lug made from a message says until its check is written (B-1686): a pointer to the ask, not a command to prove
UNWRITTEN_CHECK_RE = re.compile(r"A runnable check is still to be written: a command that fails until the work is done\."
                                r"|`(python3 )?\.wheel/hooks/msg\.py read m-[\w-]+`")


def held_command(it):
    """B-1680: the lug's check, now or at any time before, held a command a checker can run, backticked or not. Earlier
    wordings count, so rewording a check to prose just before closing changes nothing, and words asking for the owner's
    eyes beside the command do not lift the proof (B-1686). Only the forms matched here are seen: a command written without
    backticks and run by node, bun, make, cargo, go or npx still closes without proof."""
    checks = [it.get("check")] + [e.get("check") if e.get("event") == "add" else (e.get("changes") or {}).get("check")
                                  for e in it["history"] if e.get("event") in ("add", "edit")]
    checks = [UNWRITTEN_CHECK_RE.sub(" ", str(c or "")) for c in checks]
    return any(check_command(c) or BARE_COMMAND_RE.search(c) for c in checks)


def account_hub_path():
    """The hub-path file of the account that runs this (B-1686)."""
    return os.path.join(account_home(), ".config", "wheel", "hub-path")


ACCOUNT_HUB_PATH = account_hub_path()


def checker_hub(root):
    """B-1680: the hub checkout whose tools/lug_done.py can check and close a lug of the store at root, or None (a kit
    install with no hub on this machine: it keeps the plain close for lugs that are not autopilot's). B-1686: the
    environment can name a hub, never hide the one the account's own hub-path file names."""
    if is_hub(root):
        return root
    found = [os.environ.get("WHEEL_HUB")]
    for path in (os.environ.get("WHEEL_HUB_PATH_FILE") or os.path.expanduser("~/.config/wheel/hub-path"), ACCOUNT_HUB_PATH):
        try:
            with open(path, encoding="utf-8") as f:
                found.append(f.read().strip())
        except OSError:
            pass
    return next((h for h in found if h and os.path.isfile(os.path.join(h, "tools", "lug_done.py"))), None)


def value_cap(goals, goal):
    """Highest value a lug on this goal may hold: goal 1 up to 5, goal 2 up to 4, ... down to 1; a "(later)" goal up to 2.
    None when the goal is not a known number (lint reports that on its own)."""
    g = str(goal or "").strip()
    if not goals or not g.isdigit() or g not in goals:
        return None
    cap = max(1, 6 - int(g))
    return min(cap, 2) if goals[g].get("later") else cap


def lint(root, st):
    goals = agreed_goals(root)
    errors, pending = [], []
    for iid in sorted(st["inits"]):
        ini = st["inits"][iid]
        for p in init_problems(ini, goals):
            errors.append((iid, p))
        if ini["closed"] and ini["open"] and not (ini.get("measure") and not ini.get("result")):   # an analysis or tune follow-up may outlive the close
            errors.append((iid, "closed with %d open lug(s)" % ini["open"]))
        if not ini["closed"] and ini["lugs"] == 0:
            errors.append((iid, "holds no lugs: link the lugs that deliver it, or close it"))
        if ini["owner_signoff"].get("status") != "yes" and not ini["closed"]:
            pending.append((iid, "owner sign-off pending: its lugs get no autopilot budget until the owner says yes"))
    for it in open_items(st):
        lid = it["id"]
        if not str(it.get("goal") or "").strip():
            errors.append((lid, "lug has no goal"))
        elif goals and str(it["goal"]) not in goals:
            errors.append((lid, "lug's goal %s is not one of the agreed goals" % it["goal"]))
        ini = st["inits"].get(it.get("initiative"))
        if not it.get("initiative"):
            errors.append((lid, "lug is in no initiative (lug link %s I-###)" % lid))
        elif ini is None:
            errors.append((lid, "lug points at %s, which does not exist" % it["initiative"]))
        elif str(ini["goal"]) != str(it.get("goal")):
            errors.append((lid, "lug serves goal %s but its initiative %s serves goal %s" % (it.get("goal"), ini["id"], ini["goal"])))
        if it["kind"] == "autopilot":
            c = (it.get("check") or "").strip()
            if not c:
                errors.append((lid, "autopilot lug has no check"))
            elif text_problem("check", c) or words(c) < 3:
                errors.append((lid, "autopilot lug's check is not a real check (%r)" % c[:40]))
            elif not check_command(c):
                errors.append((lid, "autopilot lug's check holds no backticked command a checker can run and fail (B-131): write one, e.g. `python3 tools/x_test.py`"))
            why = owner_work_reason(it.get("title"), c)
            if why:
                errors.append((lid, "autopilot lug looks like owner work: %s" % why))
        if it.get("tier") not in (None,) + TIERS:
            errors.append((lid, "tier %r is not one of %s" % (it.get("tier"), ", ".join(TIERS))))
        elif tier_problem(it):
            errors.append((lid, tier_problem(it)))
        if it.get("urgency") not in (None,) + URGENCIES:
            errors.append((lid, "urgency %r is not one of %s" % (it.get("urgency"), ", ".join(URGENCIES))))
        elif not it.get("urgency_set"):
            errors.append((lid, "lug has no urgency: set next_session or whenever (plans/backlog-rubric.md)"))
        cap = value_cap(goals, it.get("goal"))
        if cap and it["value"] > cap:
            errors.append((lid, "value %d is above %d, the most a goal-%s lug can hold (a later goal never outranks an earlier one; plans/backlog-rubric.md)" % (it["value"], cap, it.get("goal"))))
        t = (it.get("title") or "").strip()
        if not t or re.sub(r"[\s.!]+$", "", t.lower()) in PLACEHOLDERS or PLACEHOLDER_RE.search(t) or TODO_RE.search(t):
            errors.append((lid, "lug title is empty or placeholder"))
    return errors, pending


STORE_CHECK_RE = re.compile(r"backlog\.jsonl|\blug\.py\b|\bbacklog\.py\s+(?:status|edit|rank|link|claim|release|add)\b|\blug (?:status|edit|rank|link) ", re.I)


NEEDS_RE = re.compile(r"\b(?:needs?|requires?|depends?\s+on|blocked\s+by|waits?\s+(?:for|on)|builds?\s+on|after)\s+"
                      r"((?:B-\d+(?:\s*(?:,|&|and)\s*)?)+)", re.I)


def order_warnings(st):
    """A lug whose title or check says it needs another open lug that ranks below it will be picked first and cannot
    finish (W-147). Advice, not an error: the owner may have ranked it so on purpose."""
    out, rank = [], {iid: n for n, iid in enumerate(st["order"], 1)}
    for it in open_items(st):
        seen = []
        for text in (it.get("title"), it.get("check")):
            for m in NEEDS_RE.finditer(text or ""):
                for dep in re.findall(r"B-\d+", m.group(1), re.I):
                    dep = dep.upper()
                    if dep != it["id"] and dep in rank and dep not in seen and rank[dep] > rank[it["id"]]:
                        seen.append(dep)
        for dep in seen:
            out.append((it["id"], "warning: says it needs %s, but ranks above it (rank %d, %s is rank %d); move it below with "
                                  "lug move %s --below %s" % (dep, rank[it["id"]], dep, rank[dep], it["id"], dep)))
    return out


def warnings_of(st):
    """Advice that does not fail lint: an autopilot lug whose check reads or edits the lug store
    (.wheel/backlog.jsonl) draws a warning, because a builder may not touch the store (failure kind F-012);
    a lug that says it needs a lug ranked below it draws a warning too."""
    out = []
    for it in open_items(st):
        if it["kind"] == "autopilot" and STORE_CHECK_RE.search(it.get("check") or ""):
            out.append((it["id"], "warning: autopilot check names the lug store (.wheel/backlog.jsonl) or lug.py, which a builder cannot edit; "
                                  "reword the check to something the builder's own files can show"))
    for it in open_items(st):
        code = gain_code_words(it.get("gain"))
        if code:
            out.append((it["id"], "warning: its gain names code (%s) rather than what the owner gets; say what he will see "
                                  "or have, e.g. \"minder: you see which project each lug serves\" (lug edit %s --gain ...)"
                        % (", ".join(code[:3]), it["id"])))
    return out + order_warnings(st)


def tier_report(root):
    """B-1368: per-tier pass rate from the wake cycle files (.wheel/cycles/*.json): lugs built, passed on the first
    attempt, passed after a retry (same or higher tier), and failed. A lug's tier is the one its cycle record names (else the store's)."""
    import glob
    try:
        tiers = {i: tier_of(v) for i, v in load(root)["items"].items()}
    except Exception:  # noqa: BLE001
        tiers = {}
    rows = {}
    for f in sorted(glob.glob(os.path.join(root, ".wheel", "cycles", "*.json"))):
        try:
            cyc = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(cyc, dict) or not isinstance(cyc.get("lugs"), list):
            continue   # valid JSON that is not a cycle record (kit review of v117)
        for l in cyc["lugs"]:
            if not isinstance(l, dict):
                continue
            at = [x for x in (l.get("attempts") or []) if isinstance(x, dict) and x.get("check")]
            if not at:
                continue
            tier = l.get("tier") or tiers.get(l.get("id")) or "sonnet"
            if tier == "haiku":   # B-1455: haiku is measured only on what a haiku builder built
                built = [i for i, x in enumerate(at) if str(x.get("builder_model") or "none").split()[0] != "none"]
                if not built:
                    continue
                at = at[built[0]:]
                model = str(at[0]["builder_model"]).lower()
                if "haiku" not in model:
                    if "sonnet" not in model:
                        continue
                    tier = "sonnet"
            r = rows.setdefault(tier, {"lugs": 0, "first_pass": 0, "escalated_pass": 0, "failed": 0})
            r["lugs"] += 1
            if at[0].get("check") == "pass":
                r["first_pass"] += 1
            elif any(x.get("check") == "pass" for x in at[1:]):
                r["escalated_pass"] += 1
            else:
                r["failed"] += 1
    for r in rows.values():
        r["pass_rate"] = round((r["first_pass"] + r["escalated_pass"]) / r["lugs"], 2) if r["lugs"] else None
        r["first_try_rate"] = round(r["first_pass"] / r["lugs"], 2) if r["lugs"] else None
    return rows


def new_lugs_without_tier(root, days=7, now=None):
    """B-1455: of the lugs added in the last `days` days (live and archive logs), how many carry no tier. A later tier
    edit counts as tiered; an edit that clears it counts as untiered again. Returns {"adds", "without_tier", "share"}."""
    import datetime
    now = now or datetime.datetime.now(datetime.timezone.utc)
    cut = now - datetime.timedelta(days=days)
    adds, tier = {}, {}
    for path in (archive_path(root), log_path(root)):
        try:
            lines = open(path, encoding="utf-8").read().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if not isinstance(ev, dict):
                continue
            if ev.get("event") == "add" and str(ev.get("id", "")).startswith("B-") and ev["id"] not in adds:
                adds[ev["id"]] = ev.get("at")
                tier[ev["id"]] = ev.get("tier") in TIERS
            elif ev.get("event") == "edit" and ev.get("id") in tier and isinstance(ev.get("changes"), dict) and "tier" in ev["changes"]:
                tier[ev["id"]] = ev["changes"]["tier"] in TIERS
    recent = []
    for i, at in adds.items():
        try:
            when = datetime.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=datetime.timezone.utc)
        if when >= cut:
            recent.append(i)
    miss = [i for i in recent if not tier[i]]
    return {"adds": len(recent), "without_tier": len(miss), "share": round(len(miss) / len(recent), 2) if recent else None, "days": days}


def do_tiers(root, a):
    rows = tier_report(root)
    if getattr(a, "json", False):
        return json.dumps(dict(rows, new_lugs_without_tier=new_lugs_without_tier(root)), indent=1)
    if not rows:
        return "no tiered builds recorded yet"
    return "\n".join("%-7s %d lug(s): %d first try, %d after a retry, %d failed (pass rate %s)" % (t, r["lugs"], r["first_pass"], r["escalated_pass"], r["failed"], r["pass_rate"]) for t, r in sorted(rows.items()))


def base_lint_errors(root, ref):
    """B-1368: the lint errors the store had at ref (a git ref holding .wheel/backlog.jsonl), as a set of (id, problem).
    The live log is read from git; the archive, config and spoke file are copied from the working tree."""
    import shutil, tempfile
    r = subprocess.run(["git", "-C", root, "show", "%s:.wheel/backlog.jsonl" % ref], capture_output=True, text=True)
    if r.returncode != 0:
        raise Refused("lint --new: cannot read .wheel/backlog.jsonl at %s: %s" % (ref, r.stderr.strip()[:120]))
    tmp = tempfile.mkdtemp(prefix="lint-base-")
    try:
        os.makedirs(os.path.join(tmp, ".wheel"))
        open(log_path(tmp), "w", encoding="utf-8").write(r.stdout)
        for src in (archive_path(root), os.path.join(root, ".wheel", "config.json"), os.path.join(root, ".wheel", "spoke.md")):
            if os.path.exists(src):
                shutil.copy(src, os.path.join(tmp, ".wheel", os.path.basename(src)))
        return set(lint(tmp, load(tmp))[0])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def base_added_ids(root, ref):
    """B-1368: the lug ids the logs at ref (live and archive) already name, in any event, so only lugs this branch
    introduces are new; a lug archived at the base and reopened later is not."""
    ids = set()
    for name in ("backlog.jsonl", "backlog-archive.jsonl"):
        r = subprocess.run(["git", "-C", root, "show", "%s:.wheel/%s" % (ref, name)], capture_output=True, text=True)
        for line in (r.stdout.splitlines() if r.returncode == 0 else []):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if isinstance(ev, dict) and ev.get("id"):
                ids.add(ev.get("id"))
    return ids


def do_lint(root, a):
    st = load(root)
    errors, pending = lint(root, st)
    if getattr(a, "new", False):   # B-1368: judge only the problems this branch adds, not the store's old ones
        base = getattr(a, "base", None)
        if not base:   # the branch's fork point from the default branch; refuse rather than treat HEAD as the base
            for ref in ("main", "origin/main", "master", "origin/master"):
                mb = subprocess.run(["git", "-C", root, "merge-base", "HEAD", ref], capture_output=True, text=True)
                if mb.returncode == 0 and mb.stdout.strip():
                    base = mb.stdout.strip()
                    break
            if not base:
                return "lint --new: no main, origin/main, master or origin/master to fork from; pass --base REF", 2
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        if head and base == head and not getattr(a, "base", None):   # v118 review: lug writes are committed at once, so the fork point can be HEAD itself
            dirty = subprocess.run(["git", "-C", root, "status", "--porcelain", "--", ".wheel/backlog.jsonl"], capture_output=True, text=True).stdout.strip()
            if not dirty:
                print("lint --new: the fork point is HEAD and the store has no uncommitted change, so nothing can show as new; pass --base REF (the session's start commit)", file=sys.stderr)
        old = base_lint_errors(root, base)
        errors = [e for e in errors if e not in old]
    warns = warnings_of(st)
    if getattr(a, "new", False):   # a lug this branch adds with no tier mark draws a warning; old lugs never do
        seen = base_added_ids(root, base)
        for it in open_items(st):
            if it["id"] not in seen and not tier_of(it):
                warns.append((it["id"], "warning: new lug has no model tier; set one with lug edit %s --tier haiku|sonnet "
                                        "(haiku for small, file-named, checkable work)" % it["id"]))
    if a.json:
        return json.dumps({"errors": [{"id": i, "problem": p} for i, p in errors],
                           "warnings": [{"id": i, "problem": p} for i, p in warns],
                           "pending": [{"id": i, "problem": p} for i, p in pending]}, ensure_ascii=False, indent=1), (1 if errors else 0)
    lines = ["%s: %s" % e for e in errors] + ["%s: %s" % p for p in pending] + ["%s: %s" % w for w in warns]
    lines.append("lint: %d problem(s), %d sign-off(s) pending, %d warning(s) (%d initiatives, %d open lugs)" % (len(errors), len(pending), len(warns), len(st["inits"]), len(st["order"])))
    return "\n".join(lines), (1 if errors else 0)


# ---------- verify ----------
REQUIRED = {
    "add": ("id", "title", "value", "effort", "kind", "status", "rank"),
    "status": ("id", "status", "reason"),
    "rank": ("id", "rank", "reason"),
    "edit": ("id", "changes", "reason"),
    "link": ("id", "initiative"),
    "claim": ("id", "by", "until"),
    "release": ("id", "by"),
    "init_add": ("id",) + INIT_FIELDS,
    "init_edit": ("id", "changes", "reason"),
    "init_signoff": ("id", "who"),
    "init_close": ("id", "reason"),
    "init_reading": ("id", "outcome"),
    "init_verdict": ("id", "verdict", "reason"),
}


def verify(root):
    """Replay the whole log and report every problem as (line, message)."""
    problems = []
    events = read_events(root, problems)
    st = new_state()
    for ev in events:
        n, kind, iid = ev.get("_line"), ev.get("event"), ev.get("id")
        if kind not in EVENTS:
            problems.append((n, "unknown event %r" % kind))
            continue
        miss = [k for k in REQUIRED[kind] if ev.get(k) in (None, "")]
        if not ev.get("at"):
            miss.append("at")
        if miss:
            problems.append((n, "%s %s is missing %s" % (kind, iid, ", ".join(miss))))
            if "id" in miss:
                continue
        if kind == "add":
            if iid in st["items"]:
                problems.append((n, "lug id %s is used twice" % iid))
                continue
            if not re.match(r"^B-\d+$", str(iid)):
                problems.append((n, "lug id %r is not B-###" % iid))
            if ev.get("status") not in ("proposed", "ready"):
                problems.append((n, "%s is added as %r (a new lug starts proposed or ready)" % (iid, ev.get("status"))))
            r = ev.get("rank")
            if not isinstance(r, int) or not 1 <= r <= len(st["order"]) + 1:
                problems.append((n, "%s is added at rank %r, outside 1..%d" % (iid, r, len(st["order"]) + 1)))
            if ev.get("kind") not in KINDS:
                problems.append((n, "%s has kind %r" % (iid, ev.get("kind"))))
            if ev.get("class") not in (None,) + CLASSES:
                problems.append((n, "%s has class %r" % (iid, ev.get("class"))))
            if ev.get("urgency") not in (None,) + URGENCIES:
                problems.append((n, "%s has urgency %r" % (iid, ev.get("urgency"))))
            if ev.get("anchor") and ev["anchor"] not in st["order"]:
                problems.append((n, "%s is placed next to %s, which is not an open lug" % (iid, ev["anchor"])))
            if ev.get("initiative") and ev["initiative"] not in st["inits"]:
                problems.append((n, "%s joins %s, which does not exist yet" % (iid, ev["initiative"])))
        elif kind == "init_add":
            if iid in st["inits"]:
                problems.append((n, "initiative id %s is used twice" % iid))
                continue
            if not re.match(r"^I-\d+$", str(iid)):
                problems.append((n, "initiative id %r is not I-###" % iid))
        elif kind.startswith("init_"):
            ini = st["inits"].get(iid)
            if ini is None:
                problems.append((n, "%s refers to %s, which does not exist" % (kind, iid)))
                continue
            if kind == "init_close" and progress(st, iid)["open"]:
                problems.append((n, "%s closed while %d lug(s) were open" % (iid, progress(st, iid)["open"])))
            if ini["closed"] and kind not in ("init_signoff", "init_reading", "init_verdict"):
                problems.append((n, "%s on %s after it was closed" % (kind, iid)))
        else:
            it = st["items"].get(iid)
            if it is None:
                problems.append((n, "%s refers to %s, which does not exist" % (kind, iid)))
                continue
            if kind == "status":
                if ev.get("from") and ev["from"] != it["status"]:
                    problems.append((n, "%s says it moved from %s, but it was %s (events out of order?)" % (iid, ev["from"], it["status"])))
                if ev.get("status") not in allowed_moves(it):
                    problems.append((n, "%s moved %s -> %s, which the flow does not allow" % (iid, it["status"], ev.get("status"))))
                elif ev["status"] == "done" and it["kind"] == "autopilot":
                    builders = {e.get("by") for e in it["history"] if e.get("event") == "status" and e.get("status") in ("doing", "checking")}
                    if ev.get("by") in builders:
                        problems.append((n, "%s (autopilot) was closed by its builder %s" % (iid, ev.get("by"))))
            elif kind == "rank":
                if iid not in st["order"]:
                    problems.append((n, "%s is ranked while closed" % iid))
                elif not isinstance(ev.get("rank"), int) or not 1 <= ev["rank"] <= len(st["order"]):
                    problems.append((n, "%s ranked %r, outside 1..%d" % (iid, ev.get("rank"), len(st["order"]))))
            elif kind == "link":
                ini = st["inits"].get(ev.get("initiative"))
                if ini is None:
                    problems.append((n, "%s links to %s, which does not exist" % (iid, ev.get("initiative"))))
                elif ini["closed"]:
                    problems.append((n, "%s links to %s after it was closed" % (iid, ev.get("initiative"))))
            elif kind == "claim":
                c = live_claim(it, ev.get("at"))
                if c and c["by"] != ev.get("by"):
                    problems.append((n, "%s claimed by %s while %s held it until %s" % (iid, ev.get("by"), c["by"], c["until"])))
                if it["status"] in CLOSED:
                    problems.append((n, "%s claimed while %s" % (iid, it["status"])))
            elif kind == "release" and not it.get("claim"):
                problems.append((n, "%s released while not claimed" % iid))
        apply(st, ev)
        if kind in ("add", "status", "rank") and len(set(st["order"])) != len(st["order"]):
            problems.append((n, "two open lugs share a place in the order"))
    st = fold(events)
    ranks = [st["items"][i]["rank"] for i in st["order"]]
    if ranks != list(range(1, len(ranks) + 1)):
        problems.append((0, "open lug ranks are not 1..%d" % len(ranks)))
    for it in st["items"].values():
        if (it["status"] in CLOSED) == (it["id"] in st["order"]):
            problems.append((0, "%s is %s but %s the ranked order" % (it["id"], it["status"], "in" if it["id"] in st["order"] else "not in")))
        if it.get("initiative") and it["initiative"] not in st["inits"]:
            problems.append((0, "%s points at %s, which does not exist" % (it["id"], it["initiative"])))
    return problems, len(events)


def do_verify(root):
    problems, n = verify(root)
    out = ["line %s: %s" % (ln, msg) if ln else "state: %s" % msg for ln, msg in problems]
    out.append("verify: %d event(s) replayed, %s" % (n, "%d problem(s)" % len(problems) if problems else "clean"))
    return "\n".join(out), (1 if problems else 0)


# ---------- initiatives ----------
def init_args(a):
    return {f: getattr(a, f, None) for f in INIT_FIELDS}


def code_arg(a):
    """B-714: --code as given, in capitals; None when not given. Refused unless it is 2-5 capitals or digits."""
    c = getattr(a, "code", None)
    if c is None:
        return None
    c = c.strip().upper()
    need(CODE_RE.match(c), "--code is 2-5 capitals or digits starting with a letter, e.g. MND")
    return c


KEEP_EVERY = ("hourly", "daily", "weekly")


def keep_args(a):
    """The keep section from --keep-true, --keep-check, --keep-every (B-351): what must stay true, the read-only command
    that proves it (exit 0 = still true) and how often to look. None when none were given."""
    k = {"true": getattr(a, "keep_true", None), "check": getattr(a, "keep_check", None), "every": getattr(a, "keep_every", None)}
    k = {n: v.strip() for n, v in k.items() if isinstance(v, str) and v.strip()}
    return k or None


def keep_problems(keep):
    """Plain problems with a keep section; none when it is complete and its check can run as a scout."""
    if not isinstance(keep, dict):
        return ["keep section is missing: say what must stay true, the command that checks it and how often (hourly, daily, weekly)"]
    out = []
    if len(str(keep.get("true") or "").split()) < 4:
        out.append("keep (true) must say in a few words what has to stay true")
    if keep.get("every") not in KEEP_EVERY:
        out.append("keep (every) must be one of %s" % ", ".join(KEEP_EVERY))
    try:
        cmd = shlex.split(keep.get("check") or "")
    except ValueError:
        cmd = []
    if not cmd:
        out.append("keep (check) must be a command that exits 0 while it stays true")
    return out


def keep_scout(ini):
    """The standing scout spec that keeps a closed initiative's keep section true (severity normal, so the watchman runs it
    at normal tension)."""
    k = ini["keep"]
    return {"name": "keep-" + ini["id"].lower(), "severity": "normal",
            "purpose": ("Keeps %s (%s) true after it closed: %s. Look %s." % (ini["id"], ini.get("title"), k["true"], k["every"]))[:300],
            "checks": [{"id": "c1", "what": k["true"][:120], "cmd": shlex.split(k["check"]), "expect": {"exit": 0}}]}


def retier(root):
    """The hub (it carries tools/kit/MANIFEST.json and tools/priorities.py) tiers its initiatives as they are written;
    any other project skips silently, even one with a tools/priorities.py of its own."""
    import subprocess
    p = os.path.join(root, "tools", "priorities.py")
    if not os.path.isfile(os.path.join(root, "tools", "kit", "MANIFEST.json")) or not os.path.isfile(p):
        return ""
    try:
        r = subprocess.run([sys.executable, "-B", p, "--write"], cwd=root, capture_output=True, text=True, timeout=60)
    except Exception:
        return "; priorities not recomputed"
    return "; priorities recomputed" if r.returncode == 0 else "; priorities not recomputed"


# ---------- B-1149: an initiative measures itself ----------
# measure = {question, cmd (prints one number), baseline (that command's own reading when the section was written),
# target, by (YYYY-MM-DD), uses_cmd + uses (optional: due after N more uses, or by the date, whichever comes first)}
MEASURE_VERDICTS = ("keep", "tune", "retire")
MEASURE_DAYS = 14   # the default wait after a tune before the next reading


def measure_args(a):
    m = {"question": getattr(a, "measure_question", None), "cmd": getattr(a, "measure_cmd", None),
         "target": getattr(a, "measure_target", None), "by": getattr(a, "measure_by", None),
         "uses_cmd": getattr(a, "measure_uses_cmd", None), "uses": getattr(a, "measure_uses", None)}
    m = {k: (v.strip() if isinstance(v, str) else v) for k, v in m.items() if v not in (None, "")}
    return m or None


METER_TIMEOUT = 30   # seconds: a meter reads files, it does not build or test


def meter_problem(cmd):
    """Why a meter may not run unattended in the project's main folder, or None (kit 104 review). It is a command a scout may
    run (read-only, no test runner), or python3, node or bun on a script file of this project, which is trusted, not checked:
    never a shell, inline code or a module."""
    try:
        argv = shlex.split(cmd or "")
    except ValueError:
        argv = []
    if not argv:
        return "no command"
    sc = _scouts_mod()
    p = sc.command_problem(argv)
    if any(tuple(argv[:len(r)]) == r for r in sc.RUNNERS):
        return "a meter reads, it does not run tests"
    if p is None:
        return None
    if argv[0] in ("python3", "node", "bun"):
        rest = [a for a in argv[1:] if a not in ("-B", "-I")] if argv[0] == "python3" else argv[1:]
        if not rest or not re.match(r"^[A-Za-z0-9_.][A-Za-z0-9_./-]*\.(py|mjs|js|ts)$", rest[0]):
            return "%s runs a script file of this project here (tools/NAME.py), not inline code, a module or a flag" % argv[0]
        bad = next((a for a in rest if sc.BAD_CHARS.search(a) or sc.SECRETISH.search(a)), None)
        return "argument %r is not allowed (absolute path, .., shell characters or an env/key file)" % bad[:40] if bad else None
    return p


def read_number(cmd, timeout=METER_TIMEOUT, cwd=None):
    """Run a command (no shell) that prints one number; returns (number, None) or (None, why)."""
    import subprocess
    p = meter_problem(cmd)
    if p:
        return None, p
    try:
        argv = shlex.split(cmd or "")
    except ValueError:
        argv = []
    if not argv:
        return None, "no command"
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    except Exception as e:
        return None, "could not run: %s" % str(e)[:80]
    if r.returncode != 0:
        return None, "exit %d" % r.returncode
    lines = [l.strip() for l in r.stdout.splitlines() if l.strip()]
    try:
        return float(lines[-1].rstrip("%")), None
    except (IndexError, ValueError):
        return None, "printed no number"


def measure_problems(m):
    if not isinstance(m, dict):
        return ["measure section is missing: the question, a command that prints the number, a target and a trigger (--measure-question, --measure-cmd, --measure-target, --measure-by)"]
    out = []
    if len(str(m.get("question") or "").split()) < 4:
        out.append("measure (question) must say in a few words what is being measured")
    try:
        if not shlex.split(m.get("cmd") or ""):
            raise ValueError
    except ValueError:
        out.append("measure (cmd) must be a command that prints the number")
    for k in ("baseline", "target"):
        if not isinstance(m.get(k), (int, float)):
            out.append("measure (%s) must be a number%s" % (k, " (the tool reads it by running the command)" if k == "baseline" else ""))
    if isinstance(m.get("baseline"), (int, float)) and m.get("target") == m.get("baseline"):
        out.append("measure (target) equals the baseline: say what number counts as better")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(m.get("by") or "")):
        out.append("measure (by) must be a date, YYYY-MM-DD: the latest day the reading happens")
    if m.get("uses") is not None and not (isinstance(m.get("uses"), int) and m["uses"] > 0 and m.get("uses_cmd") and isinstance(m.get("uses_base"), (int, float))):
        out.append("measure (uses) needs a whole number above 0 and --measure-uses-cmd, a command that prints the running count of uses")
    return out


def build_measure(a, current=None, root=None):
    """The measure section from the --measure-* flags over the current one; the baseline is read by running the command,
    never typed in, in the project's main folder, where every later reading runs. Refused when the command does not print a
    number. Called before the lock: a slow meter must not hold up every other lug write."""
    m = measure_args(a)
    if not m:
        return None
    m = dict(current or {}, **m)
    if "target" in m:
        try:
            m["target"] = float(m["target"])
        except (TypeError, ValueError):
            raise Refused("measure (target) must be a number")
    if m.get("uses") is not None:
        try:
            m["uses"] = int(m["uses"])
        except (TypeError, ValueError):
            raise Refused("measure (uses) must be a whole number")
    if m.get("cmd") and (not current or m["cmd"] != current.get("cmd") or "baseline" not in m):
        v, why = read_number(m["cmd"], cwd=root)
        need(v is not None, "the measure command did not print a number (%s): %s. It runs in %s, so a script it needs is landed there first" % (why, m["cmd"], root or "this folder"))
        m["baseline"] = v
    if m.get("uses_cmd") and (not current or m["uses_cmd"] != current.get("uses_cmd") or "uses_base" not in m):
        v, why = read_number(m["uses_cmd"], cwd=root)
        need(v is not None, "the uses command did not print a number (%s): %s" % (why, m["uses_cmd"]))
        m["uses_base"] = v
    need(not measure_problems(m), "the measure section is not complete:\n  - " + "\n  - ".join(measure_problems(m)))
    return m


def measure_met(m, value):
    up = m["target"] > m["baseline"]
    return value >= m["target"] if up else value <= m["target"]


def measure_due(ini, today, uses_now=None):
    """Why this initiative's check is due (the date came, or the uses did), or None."""
    m = ini.get("measure")
    if not m or ini["owner_signoff"].get("status") != "yes" or ini.get("result") or ini.get("analysis"):
        return None
    if str(m.get("by") or "9999") <= today:
        return "date %s came" % m["by"]
    if m.get("uses") and uses_now is not None and uses_now - m["uses_base"] >= m["uses"]:
        return "%d uses reached" % m["uses"]
    return None


def add_lug_event(lk, st, title, ini, check, by, source, value=4, effort=2, klass="maintain"):
    """File one ready autopilot lug in an initiative from inside a locked write (the initiative may already be closed)."""
    events = read_events(lk.root)
    lid = next_id(events)
    lk.append({"event": "add", "id": lid, "title": title, "goal": ini["goal"], "value": value, "effort": effort, "kind": "autopilot",
               "source": source, "check": check, "status": "ready", "rank": len(st["order"]) + 1, "placed": "score", "by": by,
               "reason": "measure of %s" % ini["id"], "initiative": ini["id"], "class": klass, "urgency": "whenever"})
    return lid


def do_measure_run(root, a):
    """The scheduled script (no model): run each due check once and record its reading. Met: kept, nobody told. A miss, or
    a second inconclusive reading in a row: one analysis lug that ends in keep, tune or retire."""
    today = now()[:10]
    out = []

    def due(ini, uses_now):
        last = (ini["readings"] or [{}])[-1]
        if last.get("at") and secs(last["at"]) is not None and secs(now()) - secs(last["at"]) < 20 * 3600:
            return None   # once per day, however often the script runs
        return measure_due(ini, today, uses_now)
    read = []   # every command runs before the lock is taken: no other lug write waits on a meter
    st = load(root)
    for iid in sorted(st["inits"]):
        ini = st["inits"][iid]
        m = ini.get("measure")
        if not m or ini.get("result") or ini.get("analysis"):
            continue
        uses_now = read_number(m["uses_cmd"], cwd=root)[0] if m.get("uses_cmd") and m.get("uses") else None
        if due(ini, uses_now):
            read.append((iid, m, uses_now) + read_number(m["cmd"], cwd=root))
    if not read:
        return "no measure is due"
    with Locked(root) as lk:
        st = load(root)
        for iid, m, uses_now, v, err in read:
            ini = st["inits"].get(iid)
            why = ini and ini.get("measure") == m and due(ini, uses_now)
            if not why:
                continue   # another session read it, or changed the meter, meanwhile
            ev = {"event": "init_reading", "id": iid, "by": a.by, "trigger": why}
            if v is None:
                prev_bad = bool(ini["readings"]) and ini["readings"][-1]["outcome"] == "inconclusive"
                ev.update(outcome="inconclusive", note=err)
                if prev_bad:
                    lid = add_lug_event(lk, st, "Analyze %s Meter Unreadable" % iid, ini,
                                        "`python3 .wheel/hooks/lug.py initiative show %s --json` shows a verdict (keep, tune or retire)" % iid,
                                        a.by, "two readings of %s's measure were inconclusive: %s" % (iid, err))
                    ev["analysis"] = lid
                out.append("%s: reading inconclusive (%s)%s" % (iid, err, "; analysis " + ev.get("analysis", "") if ev.get("analysis") else "; tries again tomorrow"))
            else:
                met = measure_met(m, v)
                ev.update(value=v, outcome="met" if met else "missed")
                if met:
                    out.append("%s: %s = %g, target %g met: kept" % (iid, m["question"], v, m["target"]))
                else:
                    lid = add_lug_event(lk, st, "Analyze %s Measure Miss" % iid, ini,
                                        "`python3 .wheel/hooks/lug.py initiative show %s --json` shows a verdict (keep, tune or retire)" % iid,
                                        a.by, "%s read %g against target %g (baseline %g)" % (iid, v, m["target"], m["baseline"]))
                    ev["analysis"] = lid
                    out.append("%s: %s = %g, target %g missed: analysis %s" % (iid, m["question"], v, m["target"], lid))
            lk.append(ev)
            st = load(root)
    return "\n".join(out) or "no measure is due"


def do_init_verdict(root, a):
    need(a.verdict in MEASURE_VERDICTS, "verdict must be one of %s" % ", ".join(MEASURE_VERDICTS))
    need(a.reason and a.reason.strip(), "a verdict needs --reason: what the analysis found")
    uses_base = None
    if a.verdict == "tune":   # before the lock, as every meter
        m = get_init(load(root), a.id).get("measure") or {}
        uses_base = read_number(m["uses_cmd"], cwd=root)[0] if m.get("uses_cmd") else None
    with Locked(root) as lk:
        st = load(root)
        ini = get_init(st, a.id)
        asked = (ini.get("result") or {}).get("owner_decision") == "pending"
        if asked:   # a retire waits for the owner: his yes retires it, his no is a keep or a tune
            need((a.who or "").strip(), "%s waits for the owner's word on its retire verdict: record it with --who (retire for his yes, keep or tune for his no)" % a.id)
        need(asked or ini.get("analysis"), "%s has no analysis waiting for a verdict (analysis starts when a reading misses or two are inconclusive)" % a.id)
        ev = {"event": "init_verdict", "id": a.id, "verdict": a.verdict, "reason": a.reason.strip(), "by": a.by}
        msg = "%s measure: %s" % (a.id, a.verdict)
        if a.verdict == "tune":
            need(a.followup and a.followup.strip() and a.followup_check and "`" in a.followup_check,
                 "tune files one follow-up lug: give --followup TITLE and --followup-check (a backticked command that proves it)")
            by_date = (a.next_by or "").strip() or time.strftime("%Y-%m-%d", time.gmtime(secs(now()) + MEASURE_DAYS * 86400))
            need(re.match(r"^\d{4}-\d{2}-\d{2}$", by_date), "--next-by must be a date, YYYY-MM-DD")
            lid = add_lug_event(lk, st, a.followup.strip(), ini, a.followup_check.strip(), a.by, "tune verdict on %s: %s" % (a.id, a.reason.strip()), klass="build")
            nm = {"by": by_date}
            if uses_base is not None:
                nm["uses_base"] = uses_base
            ev.update(measure=nm, followup=lid)
            msg += "; follow-up %s filed, next reading by %s" % (lid, by_date)
        elif a.verdict == "retire" and not (a.who or "").strip():
            msg += "; waits for the owner's yes (it reaches the attention list)"
        if (a.who or "").strip():
            ev["who"] = a.who.strip()
        lk.append(ev)
        return msg


def measure_line(ini):
    m = ini.get("measure")
    if not m:
        r = ini.get("result")
        return "no measure" + (" (%s)" % r["how"] if r else "")
    last = (ini.get("readings") or [None])[-1]
    s = "%s: baseline %g, target %g, by %s" % (m["question"], m["baseline"], m["target"], m["by"])
    if m.get("uses"):
        s += " or %d uses" % m["uses"]
    if last:
        s += "; last reading %s%s (%s)" % ("" if last.get("value") is None else "%g " % last["value"], last["outcome"], (last.get("at") or "")[:10])
    r = ini.get("result")
    if r:
        s += "; result: %s%s" % (r["kind"], " (owner yes pending)" if r.get("owner_decision") == "pending" else "")
    elif ini.get("analysis"):
        s += "; analysis %s waits for a verdict" % ini["analysis"]
    return s


def measure_report(root, days=7, today=None):
    """B-1149: every reading and verdict of the last days, for the weekly review; plain lines, empty when none."""
    st = load(root)
    cut = secs(today or now()) - days * 86400
    out = []
    for iid in sorted(st["inits"]):
        ini = st["inits"][iid]
        recent = [r for r in ini.get("readings") or [] if secs(r.get("at")) and secs(r["at"]) >= cut]
        if recent:
            out.append("%s %s: %s" % (iid, ini["title"], measure_line(ini)))
    return out


def retire_asks(st):
    """The decisions only the owner can make: a retire verdict waiting for his yes."""
    return [i for i in st["inits"].values() if (i.get("result") or {}).get("owner_decision") == "pending"]


INIT_PROMPTS = ("Before sign-off, read it as a fresh reader (W-147 took seven review passes):\n"
                "  1. Is each claim in the outcome proven by the done-when?\n"
                "  2. Is everything in scope-in covered by a lug?\n"
                "  3. Does any lug sit above a lug it needs? (lug lint warns on \"needs B-###\" ranked below)")


def do_init_add(root, a):
    fields = {k: (v.strip() if isinstance(v, str) else v) for k, v in init_args(a).items()}
    extra = {k: (getattr(a, k, None) or "").strip() for k in LIVE_FIELDS}
    probs = init_problems(dict(fields, **extra), agreed_goals(root), is_live(root))
    need(not probs, "the initiative is not written well enough yet:\n  - " + "\n  - ".join(probs))
    keep = keep_args(a)
    need(keep is None or not keep_problems(keep), "the keep section is not complete:\n  - " + "\n  - ".join(keep_problems(keep)))
    measure = build_measure(a, root=root)
    code = code_arg(a)
    with Locked(root) as lk:
        events = read_events(root)
        iid = next_id(events, "I-", ("init_add",))
        ev = dict({"event": "init_add", "id": iid}, **fields)
        ev.update({k: v for k, v in extra.items() if v})
        if measure:
            ev["measure"] = measure
        if keep:
            ev["keep"] = keep
        if code:
            ev["code"] = code
        ev.update(by=a.by, reason=(a.reason or "").strip() or "new initiative for goal %s" % fields["goal"])
        lk.append(ev)
    return "%s %s (goal %s; owner sign-off pending)%s\n%s" % (iid, fields["title"], fields["goal"], retier(root), INIT_PROMPTS)


def do_init_edit(root, a):
    need(a.reason and a.reason.strip(), "every edit needs --reason")
    old = get_init(load(root), a.id).get("measure") if measure_args(a) else None
    measure = build_measure(a, old, root)
    with Locked(root) as lk:
        st = load(root)
        ini = get_init(st, a.id)
        need(not ini["closed"], "%s is closed" % a.id)
        need(not measure or ini.get("measure") == old, "%s's measure changed while its command ran: look again, then edit" % a.id)
        ch = {k: v.strip() for k, v in dict(init_args(a), **{f: getattr(a, f, None) for f in LIVE_FIELDS}).items() if v is not None and v.strip() != (ini.get(k) or "")}
        code = code_arg(a)
        if code and code != ini.get("code"):
            ch["code"] = code   # not a signed field: the area code is how lugs are shown, not what was agreed
        keep = keep_args(a)
        if keep:
            keep = dict(ini.get("keep") or {}, **keep)
            need(not keep_problems(keep), "the keep section is not complete:\n  - " + "\n  - ".join(keep_problems(keep)))
            if keep != ini.get("keep"):
                ch["keep"] = keep
        if measure and measure != ini.get("measure"):
            ch["measure"] = measure   # not a signed field: the meter is how it is judged, not what was agreed
        need(ch, "nothing to change")
        goals, live = agreed_goals(root), is_live(root)
        probs = init_problems(dict(ini, **ch), goals, live)
        if not any(k in SIGNED_FIELDS for k in ch):
            # B-1568: nothing signed changes, so refuse only what this edit introduces: gaps the initiative already
            # had (say, no launch envelope) would otherwise force a signed edit, which resets the owner's sign-off
            before = init_problems(ini, goals, live)
            touched = tuple(INIT_LABELS[k] for k in ch if k in INIT_LABELS)
            probs = [p for p in probs if p not in before or p.startswith(touched)]
        need(not probs, "the initiative would not be written well enough:\n  - " + "\n  - ".join(probs))
        lk.append({"event": "init_edit", "id": a.id, "changes": ch, "by": a.by, "reason": a.reason.strip()})
        moved = []
        if "goal" in ch:
            # an initiative serves one goal and so do its open lugs: they follow it, in the same locked write
            moved = [l["id"] for l in lugs_of(st, a.id) if l["status"] not in CLOSED and str(l.get("goal")) != str(ch["goal"])]
            for lid in moved:
                lk.append({"event": "edit", "id": lid, "changes": {"goal": ch["goal"]}, "by": a.by,
                           "reason": "goal follows %s (%s)" % (a.id, a.reason.strip())})
        reset = any(k in SIGNED_FIELDS for k in ch) and ini["owner_signoff"].get("status") == "yes"
        return "%s edited: %s%s%s" % (a.id, ", ".join(sorted(ch)),
                                      "; goal moved on %d open lug(s): %s" % (len(moved), ", ".join(moved)) if moved else "",
                                      "; owner sign-off back to pending" if reset else "") + "\n" + INIT_PROMPTS


def do_init_signoff(root, a):
    need(a.who and a.who.strip(), "--who is required: the owner, and where they said yes")
    with Locked(root) as lk:
        st = load(root)
        ini = get_init(st, a.id)
        need(ini["owner_signoff"].get("status") != "yes", "%s is already signed off by %s" % (a.id, ini["owner_signoff"].get("who")))
        probs = init_problems(ini, agreed_goals(root), is_live(root))
        need(not probs, "%s cannot be signed off until it is written well enough:\n  - %s" % (a.id, "\n  - ".join(probs)))
        mp = measure_problems(ini.get("measure"))
        need(not mp, "%s cannot be signed off without a way to judge it afterwards:\n  - %s" % (a.id, "\n  - ".join(mp)))
        lk.append({"event": "init_signoff", "id": a.id, "who": a.who.strip(), "by": a.by, "reason": (a.reason or "").strip() or "owner said yes"})
        return "%s signed off by %s" % (a.id, a.who.strip())


def do_init_close(root, a):
    need(a.reason and a.reason.strip(), "closing an initiative needs --reason")
    with Locked(root) as lk:
        st = load(root)
        ini = get_init(st, a.id)
        need(not ini["closed"], "%s is already closed" % a.id)
        open_ids = [l["id"] for l in lugs_of(st, a.id) if l["status"] not in CLOSED]
        need(not open_ids, "%s cannot close while lugs are open: %s" % (a.id, ", ".join(open_ids)))
        need((ini.get("result") or {}).get("owner_decision") != "pending", "%s waits for the owner's word on its retire verdict: record it with lug initiative verdict %s retire --who" % (a.id, a.id))
        um = ""
        if not ini.get("result"):
            um = (getattr(a, "unmeasured", None) or "").strip()
            need(not ini.get("measure") or ini.get("analysis") is None, "%s has an analysis (%s) waiting for a verdict: record it with lug initiative verdict" % (a.id, ini.get("analysis")))
            need(not ini.get("measure"), "%s cannot close without a recorded result: its measure (%s) has not read yet, due by %s" % (a.id, (ini.get("measure") or {}).get("question"), (ini.get("measure") or {}).get("by")))
            need(um, "%s cannot close without a recorded result: it has no measure; add one (--measure-*) or close with --unmeasured WHY there is no meter" % a.id)
        spec = None
        if ini.get("keep"):
            need(not keep_problems(ini["keep"]), "%s keep section is not complete: %s" % (a.id, "; ".join(keep_problems(ini["keep"]))))
            spec = keep_scout(ini)
            clean, sp = _scouts_mod().validate(spec)
            need(clean is not None, "%s keep check cannot run as a scout: %s" % (a.id, "; ".join(sp)))
        if um:
            lk.append({"event": "init_edit", "id": a.id, "changes": {"unmeasured": um}, "by": a.by, "reason": "closing without a meter: " + um})
        lk.append({"event": "init_close", "id": a.id, "by": a.by, "reason": a.reason.strip(), "done": ini["done"], "counted": ini["counted"]})
        msg = "%s closed: %d of %d lugs done" % (a.id, ini["done"], ini["counted"])
        if spec:
            name, how, sp = _scouts_mod().write_scout(root, spec, "initiative-close")
            msg += "; keep section %s as scout %s (%s)" % (how, name, "normal, runs " + ini["keep"]["every"]) if name else "; keep scout refused: %s" % "; ".join(sp)
        else:
            msg += "; no keep section, so no standing scout (add one before closing the next)"
        return msg


def _scouts_mod():
    import importlib.util
    sp = importlib.util.spec_from_file_location("scouts_kit", os.path.join(os.path.dirname(os.path.abspath(__file__)), "scouts.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def init_brief(ini):
    d = {k: ini.get(k) for k in ("id",) + INIT_FIELDS + LIVE_FIELDS + ("keep",) + ("owner_signoff", "closed", "status", "done", "counted", "dropped", "open")}
    d.update(measure=ini.get("measure"), readings=ini.get("readings"), analysis=ini.get("analysis"), result=ini.get("result"))
    return d


def do_init_show(root, a):
    st = load(root)
    inits = [get_init(st, a.id)] if a.id else [st["inits"][k] for k in sorted(st["inits"])]
    if a.json:
        return json.dumps([init_brief(i) for i in inits], ensure_ascii=False, indent=1)
    if not inits:
        return "No initiatives."
    return "\n\n".join(init_block(st, i, table=False) for i in inits)


# ---------- views ----------
def open_items(st):
    return [st["items"][i] for i in st["order"]]


def cell(s):
    return str(s if s is not None else "").replace("|", "/").replace("\n", " ")


def render_md(st):
    done = sorted([i for i in st["items"].values() if i["status"] == "done"], key=lambda i: i["closed"] or "", reverse=True)[:10]
    lines = ["# Lugs", "", "Force-ranked, one unique rank per open lug. Generated from .wheel/backlog.jsonl by backlog.py render; do not edit by hand. "
             "The roadmap (goal, initiative, lugs, history) is in .wheel/ROADMAP.md.", ""]
    if st["order"]:
        # B-714: the area code sits beside the id, in its own column, so readers that take the id cell keep working
        lines += ["| rank | id | area | title | kind | status | value/effort | initiative |", "|---:|---|---|---|---|---|---|---|"]
        for it in open_items(st):
            lines.append("| %s | %s | %s | %s | %s | %s | %d/%d | %s |" % (it["rank"], it["id"], area_of(st, it) or "-", cell(it["title"]), it["kind"], it["status"], it["value"], it["effort"], it.get("initiative") or "-"))
    else:
        lines.append("Nothing open.")
    lines += ["", "## Recently done", ""]
    if done:
        lines += ["- %s %s (%s)" % (label_of(st, i), i["title"], (i["closed"] or "")[:10]) for i in done]
    else:
        lines.append("Nothing done yet.")
    return "\n".join(lines) + "\n"


def signoff_text(ini):
    s = ini["owner_signoff"]
    if s.get("status") == "yes":
        return "signed off by %s on %s" % (s.get("who"), (s.get("at") or "")[:10])
    if s.get("reset"):
        return "pending (the text changed on %s after it was signed off)" % s["reset"][:10]
    return "pending"


def init_block(st, ini, table=True):
    head = "### %s %s" % (ini["id"], ini["title"])
    state = "%s of %s lug%s done" % (ini["done"], ini["counted"], "" if ini["counted"] == 1 else "s")
    if ini["dropped"]:
        state += " (%d dropped, not counted)" % ini["dropped"]
    bits = [state, ini["status"] + (", closed %s" % ini["closed"][:10] if ini["closed"] else ""), "owner sign-off: " + signoff_text(ini)]
    out = [head, "", "*" + " · ".join(bits) + "*", "",
           "- **Outcome:** " + (ini["outcome"] or ""),
           "- **Why now:** " + (ini["why_now"] or ""),
           "- **In scope:** " + (ini["scope_in"] or ""),
           "- **Not in scope:** " + (ini["scope_out"] or ""),
           "- **Done when:** " + (ini["done_when"] or ""),
           "- **Measure:** " + measure_line(ini)]
    for f in LIVE_FIELDS:
        if ini.get(f):
            out.append("- **%s:** %s" % (LIVE_LABELS[f].capitalize(), ini[f]))
    if table:
        lugs = lugs_of(st, ini["id"])
        live = sorted([l for l in lugs if l["status"] not in CLOSED], key=lambda l: l["rank"])
        closed = sorted([l for l in lugs if l["status"] in CLOSED], key=lambda l: l["closed"] or "")
        out.append("")
        if live:
            out += ["| rank | lug | kind | status |", "|---:|---|---|---|"]
            for l in live:
                st_txt = l["status"] + (" (claimed by %s)" % live_claim(l)["by"] if live_claim(l) else "")
                out.append("| %s | %s %s | %s | %s |" % (l["rank"], l["id"], cell(l["title"]), "you" if l["kind"] == "owner" else "autopilot", st_txt))
        for l in closed:
            out.append("- %s %s %s, %s (%s)" % ("Done:" if l["status"] == "done" else "Dropped:", l["id"], l["title"], (l["closed"] or "")[:10], l.get("status_by") or "?"))
        if not lugs:
            out.append("No lugs yet.")
    return "\n".join(out)


def roadmap_data(root, st):
    goals = agreed_goals(root)
    keys = sorted(set(goals) | {str(i["goal"]) for i in st["inits"].values()}, key=lambda g: (not g.isdigit(), int(g) if g.isdigit() else 0, g))
    data = {"goals": [], "unlinked": [], "history": []}
    for g in keys:
        inits = sorted([i for i in st["inits"].values() if str(i["goal"]) == g], key=lambda i: i["id"])
        data["goals"].append({"goal": g, "label": goals.get(g, {}).get("label"), "text": goals.get(g, {}).get("text"),
                              "later": goals.get(g, {}).get("later", False),
                              "initiatives": [dict(init_brief(i), lugs=[brief(l, st) for l in sorted(lugs_of(st, i["id"]), key=lambda l: (l["rank"] is None, l["rank"] or 0, l["id"]))]) for i in inits]})
    data["unlinked"] = [brief(l, st) for l in open_items(st) if l.get("initiative") not in st["inits"]]
    for l in sorted([l for l in st["items"].values() if l["status"] in CLOSED], key=lambda l: l["closed"] or "", reverse=True):
        data["history"].append({"date": (l["closed"] or "")[:10], "id": l["id"], "title": l["title"], "status": l["status"],
                                "who": l.get("status_by"), "reason": l.get("status_reason"), "initiative": l.get("initiative"),
                                "urgency": urgency_of(l)})
    for i in sorted([i for i in st["inits"].values() if i["closed"]], key=lambda i: i["closed"], reverse=True):
        data["history"].append({"date": i["closed"][:10], "id": i["id"], "title": i["title"], "status": "closed",
                                "who": i["history"][-1].get("by") if i["history"] else None, "reason": i.get("close_reason")})
    data["history"].sort(key=lambda h: h["date"], reverse=True)
    return data


def roadmap_md(root, st):
    data = roadmap_data(root, st)
    out = ["# Roadmap", "",
           "Goal, then the initiatives that serve it, then their lugs, then what is finished. Generated from .wheel/backlog.jsonl "
           "by backlog.py roadmap; do not edit by hand. Progress counts done lugs against lugs not dropped.", ""]
    for g in data["goals"]:
        name = "Goal %s" % g["goal"] + (": %s" % g["label"] if g["label"] else "") + (" (later)" if g["later"] else "")
        out += ["## " + name, ""]
        if g["text"]:
            out += [g["text"], ""]
        inits = [st["inits"][i["id"]] for i in g["initiatives"]]
        if not inits:
            out += ["No initiative yet.", ""]
        for ini in inits:
            out += [init_block(st, ini), ""]
    if data["unlinked"]:
        out += ["## Lugs not yet in an initiative", "", "| rank | lug | kind | status | goal |", "|---:|---|---|---|---|"]
        out += ["| %s | %s %s | %s | %s | %s |" % (l["rank"], l["id"], cell(l["title"]), l["kind"], l["status"], l.get("goal") or "-") for l in data["unlinked"]]
        out.append("")
    out += ["## Completed history", ""]
    if data["history"]:
        for h in data["history"]:
            verb = {"done": "done", "dropped": "dropped", "closed": "initiative closed"}[h["status"]]
            out.append("- %s · %s %s · %s by %s%s" % (h["date"], h["id"], h["title"], verb, h["who"] or "?",
                                                     " (%s)" % h["reason"] if h.get("reason") and h["status"] != "done" else ""))
    else:
        out.append("Nothing finished yet.")
    return "\n".join(out).rstrip() + "\n"


# ---------- the changelog (B-171) ----------

FIX_RE = re.compile(r"\b(fix(es|ed)?|bug|broke|broken|crash(es|ed)?|regression|fail(s|ed|ing)?|wrong|error|secur(e|ity)|vulnerab\w*|unauthenticated|unauthori[sz]ed|signed-in caller|authenticated|leak(s|ed)?|exposed?|injection|xss|csrf|rls)\b", re.I)
LANDING_RE = re.compile(r"^\s*land\b", re.I)   # moving finished work onto main: upkeep, not a fix
FIX_COMMIT_RE = re.compile(r"^(fix|hotfix|bugfix)\b|^fix(\(|:)|\bfix(es|ed)? (a |the )?(bug|crash|regression)\b", re.I)
GLANCE_DAYS = 7


def default_ref(root):
    """The branch finished work lands on: main, else master, else HEAD."""
    for ref in ("main", "master"):
        if subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", ref], capture_output=True).returncode == 0:
            return ref
    return "HEAD"


def _harness_file(rel, root, pol):
    """True for the harness's own bookkeeping (work-item logs, rendered views, saves), which says nothing about the
    project itself."""
    if rel.startswith(".wheel/") or rel == ".claude/settings.json":
        return True
    if pol is not None:
        try:
            import wheelstate
            return wheelstate.owned(rel, root, pol) is not None
        except Exception:  # noqa: BLE001
            pass
    return False


def main_commits(root, ref=None):
    """Non-merge commits on the project's main branch, oldest last: [{sha, at, subject, body, files}] with files limited
    to the project's own (harness bookkeeping left out). [] when there is no git history."""
    ref = ref or default_ref(root)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import wheelstate
        pol = wheelstate.policy()
    except Exception:  # noqa: BLE001
        pol = None
    r = subprocess.run(["git", "-C", root, "log", ref, "--no-merges", "--format=%x01%h%x00%cI%x00%s%x00%b%x02",
                        "--name-only"], capture_output=True, text=True, errors="replace")
    if r.returncode:
        return []
    rows = []
    for chunk in r.stdout.split("\x01")[1:]:
        head, _, names = chunk.partition("\x02")
        sha, at, subject, body = (head.split("\x00") + ["", "", "", ""])[:4]
        files = [f.strip() for f in names.splitlines() if f.strip()]
        rows.append({"sha": sha, "at": at, "subject": subject.strip(), "body": body.strip(),
                     "files": [f for f in files if not _harness_file(f, root, pol)]})
    return rows


def any_secs(iso_text):
    """Epoch seconds of an ISO timestamp with Z or an offset (git's %cI); 0 when unreadable."""
    import datetime
    try:
        return datetime.datetime.fromisoformat((iso_text or "").replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def local_day(iso_text):
    """The owner's local calendar date of a timestamp (ISO with Z or an offset)."""
    t = any_secs(iso_text)
    return time.strftime("%Y-%m-%d", time.localtime(t)) if t else (iso_text or "")[:10]


def change_kind(it, st):
    """Fix, Upkeep or New: what kind of change a finished lug is, from its words and class."""
    if LANDING_RE.search(it.get("title") or ""):
        return "Upkeep"
    if FIX_RE.search(" ".join([it.get("title") or "", it.get("reason") or ""])):
        return "Fix"
    return "Upkeep" if class_of(st, it) == "maintain" else "New"


def headline(title, limit=150):
    """A short headline and the rest as detail: the part before the first ': ' when it reads as a name of its own."""
    title = redact(" ".join((title or "").split()))
    head, sep, rest = title.partition(": ")
    if sep and 20 <= len(head) <= limit and rest:
        return head, rest
    if len(title) <= limit:
        return title, ""
    cut = title.rfind(" ", 0, limit)
    return title[:cut if cut > 40 else limit].rstrip(",;") + "...", title


def redact(text):
    """Secret-shaped text out of a changelog line (a lug's words may quote a leaked key): the pre-commit gate's own
    patterns, each match replaced; a line it still flags is withheld whole. The changelog is tracked, so it must never
    carry what the gate refuses."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import precommit
    except Exception:  # noqa: BLE001
        return text
    for _, rx in precommit.BUILTIN:
        text = rx.sub("[secret removed]", text)
    text = precommit.ASSIGN.sub(lambda m: m.group(0) if precommit.PLACEHOLDER.search(m.group(3))
                                else m.group(0).replace(m.group(3), "[secret removed]"), text)
    flagged = precommit.builtin_scan(text)
    if not flagged:
        global _SCANNER
        if _SCANNER is None:   # the hub's fuller scanner, the one the gate runs when it can find it
            try:
                _SCANNER = precommit.load_scanner(precommit.toplevel(os.getcwd()) or os.getcwd(), False) or False
            except Exception:  # noqa: BLE001
                _SCANNER = False
        if _SCANNER:
            try:
                flagged = _SCANNER.scan_text(text, True)
            except Exception:  # noqa: BLE001
                flagged = []
    if flagged:
        return "[withheld: this text quotes something shaped like a secret; see the lug's history]"
    return text


_SCANNER = None


def clip(text, n):
    text = redact(" ".join((text or "").split()))
    return text if len(text) <= n else text[:n - 3].rstrip() + "..."


def file_list(files, n=6):
    seen = []
    for f in files:
        if f not in seen:
            seen.append(f)
    shown = ", ".join("`%s`" % f for f in seen[:n])
    return shown + (" and %d more" % (len(seen) - n) if len(seen) > n else "")


def landing_time(root, sha, ref):
    """When a commit reached ref: the time of the first-parent commit that brought it in (its merge), or its own commit
    time when it was made on ref itself. None when it is not on ref."""
    r = subprocess.run(["git", "-C", root, "rev-list", "--first-parent", "--ancestry-path", "%s..%s" % (sha, ref)],
                       capture_output=True, text=True)
    if r.returncode:
        return None
    lines = r.stdout.split()
    target = lines[-1] if lines else sha
    t = subprocess.run(["git", "-C", root, "show", "-s", "--format=%cI", target], capture_output=True, text=True)
    return t.stdout.strip() or None


def lug_commits(commits):
    """{lug id: [commits on main that name it and touch the project's own files]}."""
    by_lug = {}
    for c in commits:
        if c["files"]:
            for iid in set(LUG_NAMED.findall(c["subject"] + "\n" + c["body"])):
                by_lug.setdefault(iid, []).append(c)
    return by_lug


def mark_landed(root, by="changelog", commits=None):
    """Record on each finished lug when its work reached main (an edit event: landed = {at, sha}), once, from the
    history: the lug holds its own cradle-to-grave record (B-171). Returns the ids marked."""
    ref = default_ref(root)
    commits = main_commits(root, ref) if commits is None else commits
    by_lug = lug_commits(commits)
    marked = []
    with Locked(root) as lk:
        st = load(root)
        for it in st["items"].values():
            if it["status"] != "done" or it.get("landed") or it["id"] not in by_lug:
                continue
            times = [(landing_time(root, c["sha"], ref), c["sha"]) for c in by_lug[it["id"]]]
            times = [t for t in times if t[0]]
            if not times:
                continue
            at, sha = min(times, key=lambda t: any_secs(t[0]))
            lk.append({"event": "edit", "id": it["id"], "changes": {"landed": {"at": at, "sha": sha}}, "by": by,
                       "reason": "its work reached %s" % ref})
            marked.append(it["id"])
    return marked


def statement_of(it):
    """The lug's changelog line: the statement its closer wrote, else a headline made from its title."""
    return clip(it.get("statement") or headline(it.get("title"))[0], 200)


def changelog_entries(root, st, commits=None):
    """Every finished lug and every fix commit that names no lug, newest first. Each lug entry is dated by when its work
    reached main (the lug's landed record), else by when it closed."""
    commits = main_commits(root) if commits is None else commits
    by_lug = lug_commits(commits)
    out = []
    for it in st["items"].values():
        if it["status"] != "done":
            continue
        ini = st["inits"].get(it.get("initiative")) or {}
        landed = it.get("landed") or {}
        at = landed.get("at") or it["closed"] or ""
        out.append({"day": local_day(at), "at": at, "kind": change_kind(it, st), "statement": statement_of(it),
                    "lug": it["id"], "initiative": ini.get("id") or it.get("initiative"),
                    "initiative_title": ini.get("title"), "landed": bool(landed) or it["id"] in by_lug or bool(LANDING_RE.search(it.get("title") or "")),
                    "sha": landed.get("sha") or (by_lug.get(it["id"]) or [{}])[0].get("sha")})
    named = {c["sha"] for cs in by_lug.values() for c in cs}
    for c in commits:
        if c["sha"] in named or not c["files"] or not FIX_COMMIT_RE.search(c["subject"]):
            continue
        out.append({"day": local_day(c["at"]), "at": c["at"], "kind": "Fix", "statement": clip(c["subject"], 200),
                    "lug": None, "initiative": None, "initiative_title": None, "landed": True, "sha": c["sha"]})
    out.sort(key=lambda e: (e["day"], any_secs(e["at"])), reverse=True)
    return out


def entry_line(e):
    where = ("lug %s" % e["lug"]) if e["lug"] else ("commit %s" % e["sha"])
    ini = ("%s %s" % (e["initiative"], e["initiative_title"] or "")).strip() if e["initiative"] else "no initiative"
    return "- **%s** · %s · %s · %s%s" % (e["statement"].rstrip("."), e["kind"], ini, where,
                                          "" if e["landed"] else " (not on main yet)")


def changelog_md(root, st, commits=None, now_t=None):  # noqa: ARG001 (now_t: only when there are no entries)
    """.wheel/CHANGELOG.md: one line per change, newest on top. The details live on the lug (`lug history ID`); the
    same entries come as JSON from `lug changelog --json` (B-171)."""
    entries = changelog_entries(root, st, commits)
    name = os.path.basename(os.path.abspath(root))
    lines = ["# Changelog: %s" % name, "",
             "What reached this project, newest on top: one line per change (kind · initiative · lug). The details, "
             "proof and commits live on the lug: `lug history B-NNN`. JSON for other tools: `lug changelog --json`. "
             "Generated from the lugs; do not edit by hand.", ""]
    last = any_secs(entries[0]["day"] + "T12:00:00+00:00") if entries else (now_t or time.time())
    since = time.strftime("%Y-%m-%d", time.gmtime(last - GLANCE_DAYS * 86400))
    recent = [e for e in entries if e["day"] > since]
    lines += ["## The latest week at a glance (%d days to %s)" % (GLANCE_DAYS, entries[0]["day"] if entries else "today"), ""]
    if recent:
        kinds = {}
        for e in recent:
            kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
        lines.append("- %d change%s: %s" % (len(recent), "" if len(recent) == 1 else "s",
                                             ", ".join("%d %s" % (kinds[k], {"New": "new", "Fix": "fix", "Upkeep": "upkeep"}[k] + ("es" if k == "Fix" and kinds[k] > 1 else ""))
                                                       for k in ("New", "Fix", "Upkeep") if kinds.get(k))))
        per = {}
        for e in recent:
            key = ("%s %s" % (e["initiative"], e["initiative_title"] or "")).strip() if e["initiative"] else "no initiative"
            per[key] = per.get(key, 0) + 1
        for key, n in sorted(per.items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append("- %s: %d" % (key, n))
    else:
        lines.append("- Nothing has reached main yet.")
    day = None
    for e in entries:
        if e["day"] != day:
            day = e["day"]
            lines += ["", "## %s" % day, ""]
        lines.append(entry_line(e))
    if not entries:
        lines += ["", "Nothing finished yet."]
    return "\n".join(lines) + "\n"


def do_statement(root, a):
    """Set a lug's changelog statement: one plain sentence saying what is now true for the person who uses the project.
    Open or closed lugs alike (the closer writes it at done, or later)."""
    text = " ".join((a.text or "").split())
    need(text, "a statement needs text")
    need(len(text) <= 200, "keep a statement to one sentence (200 characters at most)")
    with Locked(root) as lk:
        st = load(root)
        it = st["items"].get(a.id)
        need(it is not None, "no lug %s" % a.id)
        if it.get("statement") == text:
            return "%s already says that" % a.id
        lk.append({"event": "edit", "id": a.id, "changes": {"statement": text}, "by": a.by,
                   "reason": a.reason or "changelog statement"})
    return "%s statement set" % a.id


def do_changelog(root, a):
    st = load(root)
    entries = changelog_entries(root, st)
    if getattr(a, "since", None):
        entries = [e for e in entries if e["day"] >= a.since]
    if a.json:
        return json.dumps(entries, ensure_ascii=False, indent=1)
    return changelog_md(root, st)


LUG_FILES = (".wheel/backlog.jsonl", ".wheel/BACKLOG.md", ".wheel/ROADMAP.md", ".wheel/CHANGELOG.md", ".wheel/backlog-archive.jsonl")


def _git(root, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    return subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True, env=env)


def row_line(ev):
    what = ev.get("event", "?")
    if what == "status":
        what = "status %s" % ev.get("status", "?")
    words_ = ev.get("title") or ev.get("reason") or ""
    words_ = words_ if len(words_) <= 90 else words_[:87].rstrip() + "..."
    return "%s %s (by %s)%s" % (ev.get("id", "?"), what, ev.get("by", "?"), ": " + words_ if words_ else "")


def commit_lug_rows(root, subject=None):
    """B-297: commit the work-item log and its views on the live checkout's main branch, alone, so the rows never ride in
    someone else's commit. Returns None when committed or nothing to do, else one line saying why the rows stay uncommitted
    (the next lug write, or the turn save, carries them). Call it holding the backlog lock."""
    if os.environ.get("WHEEL_LUG_NOCOMMIT") == "1":
        return None
    gd, cd = _git(root, "rev-parse", "--absolute-git-dir"), _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if gd.returncode or cd.returncode:
        return None  # not a git repository: nothing to commit into
    gdir = gd.stdout.strip()
    if os.path.realpath(gdir) != os.path.realpath(cd.stdout.strip()):
        return "the log's checkout is a linked worktree, not the main checkout"
    if os.path.realpath(_git(root, "rev-parse", "--show-toplevel").stdout.strip() or root) != os.path.realpath(root):
        return None  # the log is not at the top of a repository (a nested folder): leave git alone
    branch = _git(root, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip()
    if branch not in ("main", "master"):
        return "the main checkout is on %s, not main" % (branch or "a detached HEAD")
    for busy in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        if os.path.exists(os.path.join(gdir, busy)):
            return "a merge or rebase is in progress in the main checkout"
    tracked = set(_git(root, "ls-files", "--", *LUG_FILES).stdout.split())
    paths = [f for f in LUG_FILES if f in tracked or os.path.isfile(os.path.join(root, f))]
    fresh = [f for f in paths if f not in tracked]
    if fresh and _git(root, "add", "--", *fresh).returncode:
        paths = [f for f in paths if f in tracked]  # ignored files stay out
    if not paths or (_git(root, "diff", "--quiet", "HEAD", "--", *paths).returncode == 0 and not fresh):
        return None
    rows = []
    for line in _git(root, "diff", "--no-color", "-U0", "HEAD", "--", LUG_FILES[0]).stdout.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            try:
                rows.append(json.loads(line[1:]))
            except ValueError:
                pass
    ids = list(dict.fromkeys(str(r.get("id", "?")) for r in rows))
    subject = subject or "Lug rows: " + (", ".join(ids[:4]) + (" and %d more" % (len(ids) - 4) if len(ids) > 4 else "") if ids else "views re-rendered")
    body = "\n".join("- " + row_line(r) for r in rows[:40]) + ("\n- ... %d more rows" % (len(rows) - 40) if len(rows) > 40 else "")
    msg = subject + "\n\nCommitted by lug.py on its own (B-297), touching only the work-item log and its views.\n" + (("\n" + body + "\n") if body else "")
    for attempt in range(6):
        c = _git(root, "commit", "-q", "-m", msg, "--", *paths)
        if c.returncode == 0:
            return None
        err = (c.stderr or c.stdout).strip()
        if "index.lock" not in err:
            break
        time.sleep(0.3)
    return "git commit failed: %s" % (err.splitlines()[-1] if err else "no message")


def write_views(root):
    st = load(root)
    os.makedirs(os.path.join(root, ".wheel"), exist_ok=True)
    for name, text in (("BACKLOG.md", render_md(st)), ("ROADMAP.md", roadmap_md(root, st)),
                       ("CHANGELOG.md", changelog_md(root, st))):
        with open(os.path.join(root, ".wheel", name), "w", encoding="utf-8") as f:
            f.write(text)
    return st


def do_render(root):
    st = write_views(root)
    return "wrote .wheel/BACKLOG.md, .wheel/ROADMAP.md and .wheel/CHANGELOG.md in %s (%d open lugs, %d initiatives)" % (root, len(st["order"]), len(st["inits"]))


def do_roadmap(root, a):
    st = write_views(root)
    if a.json:
        return json.dumps(roadmap_data(root, st), ensure_ascii=False, indent=1)
    return roadmap_md(root, st)


def brief(it, st=None):
    d = {k: it.get(k) for k in ("rank", "id", "title", "kind", "status", "value", "effort", "goal", "initiative", "check", "source", "reason", "gain")}
    d["urgency"] = urgency_of(it)
    d["tier"] = tier_of(it)
    d["after"] = list(it.get("after") or [])
    d["class"] = class_of(st, it)
    d["area"] = area_of(st, it)       # B-714: where it lives (MND, KIT, a spoke's code); the id is unchanged
    d["label"] = label_of(st, it)
    c = live_claim(it)
    d["claimed_by"] = c["by"] if c else None
    d["branch"] = it.get("branch")
    if it["status"] in CLOSED:
        d.update(closed=it.get("closed"), closed_by=it.get("status_by"))
    return d


def do_show(root, a):
    st = load(root)
    rows = open_items(st)
    if a.all:
        rows = rows + sorted([i for i in st["items"].values() if i["rank"] is None], key=lambda i: i["id"])
    if a.json:
        return json.dumps([brief(i, st) for i in rows], ensure_ascii=False, indent=1)
    if not rows:
        return "Nothing open."
    return "\n".join("%s %-10s %-9s %-10s v%d/e%d %-6s %s%s" % (("#%d" % i["rank"]) if i["rank"] else "-", label_of(st, i), i["kind"], i["status"], i["value"], i["effort"], i.get("initiative") or "-", i["title"], "  [next session]" if urgency_of(i) == "next_session" else "") for i in rows)


def pickable(st, it, need_check=True):
    """Ready, unclaimed autopilot work under a signed-off initiative whose check holds a backticked command (B-131;
    need_check=False leaves that last test out, to list what only a missing command holds back)."""
    ini = st["inits"].get(it.get("initiative"))
    return (it["kind"] == "autopilot" and it["status"] == "ready" and not live_claim(it)
            and ini is not None and ini["owner_signoff"].get("status") == "yes" and not ini["closed"]
            and (not need_check or bool(check_command(it.get("check")))))


def do_top(root, a):
    st = load(root)
    klass = getattr(a, "klass", None)
    rows = [i for i in open_items(st) if i["status"] != "blocked" and (not a.kind or i["kind"] == a.kind) and (not a.pickable or pickable(st, i)) and (not getattr(a, "needs_check", False) or (pickable(st, i, False) and not check_command(i.get("check"))))
            and (not klass or class_of(st, i) == klass)]
    if getattr(a, "split", False):   # the prioritised backlog as two parts, each in rank order (-n applies to each part)
        parts = {c: [i for i in rows if class_of(st, i) == c][: a.n] for c in CLASSES}
        if a.json:
            return json.dumps({c: [brief(i, st) for i in parts[c]] for c in CLASSES}, ensure_ascii=False, indent=1)
        out = []
        for c in CLASSES:
            out.append("%s work (%d):" % (c.capitalize(), len(parts[c])))
            out += ["  #%d %s [%s, %s] %s" % (i["rank"], label_of(st, i), i["kind"], i["status"], i["title"]) for i in parts[c]] or ["  Nothing open."]
        return "\n".join(out)
    rows = rows[: a.n]
    if a.json:
        return json.dumps([brief(i, st) for i in rows], ensure_ascii=False, indent=1)
    return "\n".join("#%d %s [%s, %s, %s] %s" % (i["rank"], label_of(st, i), i["kind"], class_of(st, i), i["status"], i["title"]) for i in rows) or "Nothing open."


def do_history(root, iid):
    st = load(root)
    it = st["inits"].get(iid) or open_item(st, iid)
    out = ["%s %s" % (iid, it["title"])]
    for e in it["history"]:
        extra = {k: v for k, v in e.items() if k not in ("at", "event", "id", "title", "_line") and v not in (None, "")}
        out.append("%s %-12s %s" % (e.get("at"), e["event"], json.dumps(extra, ensure_ascii=False)))
    return "\n".join(out)


def do_test():
    here = os.path.dirname(os.path.abspath(__file__))
    cases = os.path.join(here, "fixtures", "backlog", "cases.py")
    if not os.path.exists(cases):
        return "no fixtures beside this copy; run the test from the wheel kit (tools/kit/backlog.py test)", 2
    import runpy
    mod = runpy.run_path(cases)
    return None, mod["run"](os.path.join(here, "backlog.py"))


def build_parser(prog="backlog.py"):
    p = argparse.ArgumentParser(prog=prog, description=__doc__.split("\n")[0])
    p.add_argument("--root", help="project root (default: nearest folder above with .wheel/)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def by(s, what="who is doing this (required on every write)"):
        s.add_argument("--by", required=True, help=what)
        return s
    s = by(sub.add_parser("add", help="add a lug"))
    s.add_argument("title")
    s.add_argument("--value", type=int, required=True)
    s.add_argument("--effort", type=int, required=True)
    s.add_argument("--kind", required=True)
    s.add_argument("--source", required=True)
    s.add_argument("--goal")
    s.add_argument("--initiative")
    s.add_argument("--check")
    s.add_argument("--reason")
    s.add_argument("--above")
    s.add_argument("--below")
    s.add_argument("--status")
    s.add_argument("--demoted", action="store_true", help="B-1509, set by intake: an owner lug only for lack of a runnable check")
    s.add_argument("--urgency", help="next_session | whenever (default)")
    s.add_argument("--class", dest="klass", help="build | maintain (derived from the initiative when not given)")
    s.add_argument("--tier", help="B-1368: haiku | sonnet, the model that builds it; set it on every lug (haiku needs named files and a runnable check)")
    s.add_argument("--gain", help="B-681: the product gain it predicts, PRODUCT: THE READING IT MOVES (required for a build lug on the hub)")
    s = by(sub.add_parser("status", help="move a lug through the flow"))
    s.add_argument("id")
    s.add_argument("status")
    s.add_argument("--reason", required=True)
    s.add_argument("--proof", help="closing an autopilot lug done: the token tools/verify.py printed on its pass")
    s.add_argument("--repo", help="B-292, closing done in a hub: the registered spoke whose repository holds the lug's work; the proof, landing and on-main checks run there")
    s.add_argument("--no-code", dest="no_code", help="closing done with no code commit: the reason (a state, config or decision change); without it done needs a commit naming the lug")
    s.add_argument("--built-in", dest="built_in", help="B-141, closing done: the commit that built the lug when its message names another id by mistake (it must be on the proven commit's history and change project files)")
    s.add_argument("--statement", help="closing done: the changelog line, one plain sentence of what is now true")
    s.add_argument("--no-feature", dest="no_feature", help="B-857, hub, moving to checking: why this lug ships nothing to review (else it needs a feature promise row)")
    s.add_argument("--branch", help="B-223: the wheel branch holding this lug's built work (required to go back to ready or start a build while one exists)")
    s.add_argument("--superseded", help="B-223: why the lug's unchecked built branches are no longer wanted (lets it go back to ready without them)")
    s = by(sub.add_parser("reopen", help="B-124: a done lug whose work is not on main goes back to ready"))
    s.add_argument("id")
    s.add_argument("--reason", required=True)
    s.add_argument("--branch", help="the wheel branch that still holds the lug's work, if any")
    s = by(sub.add_parser("statement", help="set a lug's changelog line (open or closed lug)"))
    s.add_argument("id")
    s.add_argument("text")
    s.add_argument("--reason")
    s = sub.add_parser("changelog", help="the changelog: .wheel/CHANGELOG.md text, or --json entries")
    s.add_argument("--json", action="store_true")
    s.add_argument("--since", help="YYYY-MM-DD: only entries from that day on")
    s = by(sub.add_parser("rank"))
    s.add_argument("id")
    s.add_argument("n", type=int)
    s.add_argument("--reason", required=True)
    s.add_argument("--pin", action="store_true")
    s.add_argument("--unpin", action="store_true")
    s = by(sub.add_parser("move"))
    s.add_argument("id")
    s.add_argument("--above")
    s.add_argument("--below")
    s.add_argument("--reason", required=True)
    s.add_argument("--pin", action="store_true")
    s = by(sub.add_parser("edit"))
    s.add_argument("id")
    for k in ("title", "goal", "check", "kind"):
        s.add_argument("--" + k)
    s.add_argument("--value", type=int)
    s.add_argument("--effort", type=int)
    s.add_argument("--urgency", help="next_session | whenever")
    s.add_argument("--class", dest="klass", help="build | maintain")
    s.add_argument("--tier", help="B-1368: haiku | sonnet, or none to clear it")
    s.add_argument("--gain", help="B-681: the product gain it predicts, PRODUCT: THE READING IT MOVES")
    s.add_argument("--reach", help="spokes | project: does the change reach every spoke (B-222: reorder lifts it)")
    s.add_argument("--loss", type=int, help="B-884: 1-5, what slips away while this waits (lifts its shared return 10%% a point)")
    s.add_argument("--after", help="B-132: lug ids this lug waits on, comma-separated (an empty value clears it); release-deps lifts the block")
    s.add_argument("--reason", required=True)
    s = by(sub.add_parser("link", help="put a lug in an initiative"))
    s.add_argument("id")
    s.add_argument("initiative")
    s.add_argument("--reason")
    s = by(sub.add_parser("claim", help="claim a lug for a worker, with a lease"), "the worker claiming it")
    s.add_argument("id")
    s.add_argument("--lease", type=float, required=True, help="minutes")
    s = by(sub.add_parser("release"), "the worker releasing it")
    s.add_argument("id")
    s.add_argument("--reason")
    ini = sub.add_parser("initiative", help="initiatives: add, edit, signoff, close, show")
    isub = ini.add_subparsers(dest="icmd", required=True)
    for name in ("add", "edit"):
        s = by(isub.add_parser(name))
        if name == "add":
            s.add_argument("title")
        else:
            s.add_argument("id")
            s.add_argument("--title")
        s.add_argument("--goal", required=name == "add")
        for f in ("outcome", "why-now", "scope-in", "scope-out", "done-when"):
            s.add_argument("--" + f, dest=f.replace("-", "_"), required=name == "add")
        s.add_argument("--reason", required=name == "edit")
        s.add_argument("--envelope", help="live projects: what may launch without another ask (tiers, kinds of change, limits)")
        s.add_argument("--preflight", help="live projects: the asks put to the owner once, before the work starts")
        s.add_argument("--keep-true", dest="keep_true", help="what must stay true once it is done")
        s.add_argument("--keep-check", dest="keep_check", help="read-only command that exits 0 while it stays true")
        s.add_argument("--keep-every", dest="keep_every", choices=KEEP_EVERY, help="how often to look")
        s.add_argument("--measure-question", dest="measure_question", help="what is measured after it ships, in a few words")
        s.add_argument("--measure-cmd", dest="measure_cmd", help="command that prints the number (its first reading is the baseline)")
        s.add_argument("--measure-target", dest="measure_target", help="the number that counts as better")
        s.add_argument("--measure-by", dest="measure_by", help="latest day to read it, YYYY-MM-DD")
        s.add_argument("--measure-uses-cmd", dest="measure_uses_cmd", help="optional: command that prints the running count of uses")
        s.add_argument("--measure-uses", dest="measure_uses", help="optional: read after this many more uses, or the date, whichever comes first")
        s.add_argument("--code", help="the area code its lugs show before their id, 2-5 capitals (e.g. MND); default the project's")
    s = by(isub.add_parser("signoff"))
    s.add_argument("id")
    s.add_argument("--who", required=True, help="the owner, and where they said yes")
    s.add_argument("--reason")
    s = by(isub.add_parser("close"))
    s.add_argument("id")
    s.add_argument("--reason", required=True)
    s.add_argument("--unmeasured", help="close an initiative that has no measure: why there is no meter")
    s = by(isub.add_parser("measure"))   # B-1149: the scheduled script, no model
    s = by(isub.add_parser("verdict"))
    s.add_argument("id")
    s.add_argument("verdict", choices=MEASURE_VERDICTS)
    s.add_argument("--reason", required=True)
    s.add_argument("--followup", help="tune: the one follow-up lug's title")
    s.add_argument("--followup-check", dest="followup_check", help="tune: backticked command that proves the follow-up")
    s.add_argument("--next-by", dest="next_by", help="tune: date of the next reading (default %d days)" % MEASURE_DAYS)
    s.add_argument("--who", help="the owner's yes, in his words (a retire stays an ask until it is given)")
    s = isub.add_parser("show")
    s.add_argument("id", nargs="?")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("show")
    s.add_argument("--all", action="store_true")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("top")
    s.add_argument("--kind", choices=KINDS)
    s.add_argument("--class", dest="klass", choices=CLASSES, help="only build or only maintain work")
    s.add_argument("--split", action="store_true", help="two parts: build work and maintain work, each in rank order")
    s.add_argument("--pickable", action="store_true", help="only ready autopilot lugs with budget (initiative signed off), no live claim and a backticked command in the check")
    s.add_argument("--needs-check", dest="needs_check", action="store_true", help="only the ready autopilot lugs that --pickable skips because their check holds no backticked command")
    s.add_argument("-n", type=int, default=3)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("reorder", help="order the backlog for return on effort (dry run unless --write)")
    s.add_argument("--write", action="store_true", help="apply the order as rank events")
    s.add_argument("--by", help="who is doing this (required with --write)")
    s.add_argument("--keep", type=int, default=KEEP_TOP, help="the promised top N stay in place (default %d)" % KEEP_TOP)
    s.add_argument("--priorities", help="the hub's plans/priorities.json (default: this project's, or $WHEEL_PRIORITIES)")
    s.add_argument("--project", help="this project's name in the priorities file (default: its folder name)")
    s.add_argument("-n", type=int, default=10)
    by(sub.add_parser("release-deps", help="blocked lugs whose --after lugs are all done go back to ready"))
    sub.add_parser("render")
    s = sub.add_parser("roadmap")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("tiers", help="B-1368: pass rate per model tier, from the wake cycle files")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("lint")
    s.add_argument("--json", action="store_true")
    s.add_argument("--new", action="store_true", help="B-1368: report only the errors not already present at --base (the lugs this branch adds or changes)")
    s.add_argument("--base", default=None, help="the git ref --new compares against (default: where this branch forked from main)")
    sub.add_parser("verify")
    s = sub.add_parser("unlanded", help="report done lugs whose proven commit is not on main after --days (B-227)")
    s.add_argument("--days", type=float, default=1)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("archive", help="move lugs closed over --days ago to .wheel/backlog-archive.jsonl (dry run unless --write)")
    s.add_argument("--days", type=float, default=14)
    s.add_argument("--write", action="store_true", help="move them")
    s.add_argument("--by", help="who is doing this (required with --write)")
    s = sub.add_parser("history")
    s.add_argument("id")
    sub.add_parser("test")
    return p


def main(argv=None, prog=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    i = 0
    while i < len(argv) and argv[i].startswith("--root"):
        i += 1 if "=" in argv[i] else 2
    if argv[i:i + 1] == ["lug"]:  # "backlog.py lug link ..." reads like "lug link ..."
        del argv[i]
    a = build_parser(prog or os.path.basename(sys.argv[0]) or "backlog.py").parse_args(argv)
    if a.cmd == "test":
        msg, code = do_test()
        if msg:
            print(msg)
        return code
    root = find_root(explicit=a.root)
    if not a.root:  # --root PATH is taken literally; otherwise a worktree reads and writes the live checkout's log
        root = live_root(root)
    code = 0
    try:
        need(not hub_write_elsewhere(root, getattr(a, "by", None)),
             "--by %r names the hub, and this is not the hub's store: the hub decides, the spoke applies. Send the "
             "project a message lug instead (msg.py send PROJECT --responsible with items), and its own session makes "
             "the change (B-428)" % getattr(a, "by", None))
        if a.cmd == "add":
            out = do_add(root, a)
        elif a.cmd == "statement":
            out = do_statement(root, a)
        elif a.cmd == "changelog":
            out = do_changelog(root, a)
        elif a.cmd == "status":
            out = do_status(root, a)
        elif a.cmd == "reopen":
            out = do_reopen(root, a)
        elif a.cmd == "rank":
            need(not (a.pin and a.unpin), "use --pin or --unpin, not both")
            out = do_rank(root, a, target=a.n)
        elif a.cmd == "move":
            need(bool(a.above) != bool(a.below), "give exactly one of --above or --below")
            out = do_rank(root, a)
        elif a.cmd == "edit":
            out = do_edit(root, a)
        elif a.cmd == "link":
            out = do_link(root, a)
        elif a.cmd == "reorder":
            need(not a.write or (a.by and a.by.strip()), "reorder --write needs --by")
            out = do_reorder(root, a)
        elif a.cmd == "archive":
            need(not a.write or (a.by and a.by.strip()), "archive --write needs --by")
            out = do_archive(root, a)
        elif a.cmd == "release-deps":
            out = do_release_deps(root, a)
        elif a.cmd == "claim":
            out = do_claim(root, a)
        elif a.cmd == "release":
            out = do_release(root, a)
        elif a.cmd == "initiative":
            out = {"add": do_init_add, "edit": do_init_edit, "signoff": do_init_signoff, "close": do_init_close, "show": do_init_show,
                   "measure": do_measure_run, "verdict": do_init_verdict}[a.icmd](root, a)
        elif a.cmd == "show":
            out = do_show(root, a)
        elif a.cmd == "top":
            out = do_top(root, a)
        elif a.cmd == "render":
            out = do_render(root)
        elif a.cmd == "roadmap":
            out = do_roadmap(root, a)
        elif a.cmd == "tiers":
            out = do_tiers(root, a)
        elif a.cmd == "lint":
            out, code = do_lint(root, a)
        elif a.cmd == "verify":
            out, code = do_verify(root)
        elif a.cmd == "unlanded":
            out = do_unlanded(root, a)
        else:
            out = do_history(root, a.id)
    except Refused as e:
        sys.stderr.write("lug: refused: %s\n" % e)
        return 1
    if (a.cmd in WRITES or (a.cmd in ("reorder", "archive") and a.write and os.path.isfile(log_path(root)))) and not (a.cmd == "initiative" and a.icmd == "show"):
        try:
            with Locked(root):
                write_views(root)
                why = None if a.root else commit_lug_rows(root, getattr(a, "commit_subject", None))
            if why:
                sys.stderr.write("lug: the rows are written but not committed on main (%s); the next lug write or the turn save carries them\n" % why)
        except OSError:
            pass
    print(out)
    return code


if __name__ == "__main__":
    sys.exit(main())
