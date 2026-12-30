#!/usr/bin/env python3
"""Message lugs between projects (kit part P-022, W-181). The one way a project talks to another: no loose files.

The owner (2026-11-11): "each spoke knows how to find active sessions and essentially drop a message lug in its inbox
for review on its next wake". A message lug is one JSON file in the recipient's inbox, `.wheel/inbox/<id>.json` in
the recipient's MAIN checkout (git-ignored: messages may name machines and addresses; never pushed). The recipient
reviews its inbox at its next wake or session start; a reply is a message lug back, with reply_to.

  msg.py who                                  every project, where it lives, whether a session is active there now,
                                              its unread count (the directory: the hub's spokes/active.json and
                                              spokes/remote.json, found through ~/.config/wheel/hub-path)
  msg.py send TO --subject S --body B [--ask A ...] [--item-file F.json] [--reply-to ID] [--responsible] [--from NAME]
                                              drop a message lug in TO's inbox (a local path, or ssh for a project on
                                              another machine); prints its id
  msg.py inbox [--all] [--json]               this project's messages, unread first
  msg.py read ID                              print one and mark it read
  msg.py done ID --note WHY                   mark it handled (what was done: a lug added, a reply sent, nothing needed)
  msg.py flush                                deliver the messages this project could not deliver before (B-248)
  msg.py expect ID                            exits 0 when this project's lug store shows every disposition the message
                                              carries (B-428: the hub decides, the spoke applies); reads only, prints
                                              each lug still to do

A send that cannot reach the recipient's machine (ssh fails: the machine is off) is not lost: the message waits in this
project's .wheel/outbox/pending/ and goes out with the next send, `msg.py flush`, or the hub's hourly watchman tick. The
session-start line says how many wait.

No local hub checkout (e.g. a project on another machine)? Set "remote_hub": {"ssh": HOST, "path": "~/projects/hub"} in
.wheel/config.json: who and send then read the hub's spoke lists and deliver over ssh.

A message lug: {kind: "message", schema: 1, id, at, from, to, subject, body, asks: [str], items: [work items with
checks], reply_to, refs: [str], responsibility: responsible|informed}. State (unread, read, done) lives beside it in .wheel/inbox/.state.json, never in the
message, so a message is never rewritten. TO and FROM are project names; "hub" is the hub. Stdlib only."""
import argparse, datetime, hashlib, hmac, json, os, re, shlex, subprocess, sys, tempfile, uuid

sys.dont_write_bytecode = True


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_top(path):
    """The main checkout of the repository holding path (worktrees share it), or path itself outside git."""
    r = subprocess.run(["git", "-C", path, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip().endswith("/.git"):
        return os.path.dirname(r.stdout.strip())
    r = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else path


def hub_path():
    h = os.environ.get("WHEEL_HUB")
    if not h:
        try:
            with open(os.path.expanduser("~/.config/wheel/hub-path")) as f:
                h = f.read().strip()
        except OSError:
            h = ""
    return h or None


def remote_hub(root=None):
    """(ssh host, path) of a hub on another machine, from remote_hub in this project's .wheel/config.json, or None.
    Accepts {"ssh": H, "path": P} or "H:P". Used only when there is no local hub checkout."""
    try:
        with open(os.path.join(git_top(root or os.getcwd()), ".wheel", "config.json")) as f:
            r = json.load(f).get("remote_hub")
    except (OSError, ValueError, AttributeError):
        return None
    if isinstance(r, str) and ":" in r:
        r = dict(zip(("ssh", "path"), r.split(":", 1)))
    if isinstance(r, dict) and r.get("ssh") and r.get("path"):
        return r["ssh"], r["path"]
    return None


def remote_directory(host, path, runner=subprocess.run):
    """The hub's directory read over ssh: its spoke lists, every path marked as on that machine."""
    rel = path[2:] if path.startswith("~/") else path
    base = ("$HOME/" + rel if path.startswith("~/") else rel).rstrip("/")
    out = {"hub": {"path": path, "machine": host, "ssh": host}}
    for fn in ("active", "remote"):
        try:
            r = runner(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", host, 'cat "%s/spokes/%s.json" 2>/dev/null; true' % (base, fn)],
                       capture_output=True, text=True, timeout=30)
            rows = (json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else {}).get(fn) or []
        except (OSError, ValueError, subprocess.SubprocessError, AttributeError):
            continue
        for s in rows:
            if fn == "active":
                out[s["name"]] = {"path": s["path"], "machine": host, "ssh": host}
            else:
                out[s["name"]] = {"path": s["path"], "machine": s.get("machine"), "ssh": s.get("ssh_host") or s.get("machine")}
    return out


def directory(hub=None, root=None, runner=subprocess.run):
    """{name: {"path", "machine" (None = this one), "ssh"}} for the hub and every project it knows."""
    hub = hub or hub_path()
    out = {}
    if not hub:
        rh = remote_hub(root)
        return remote_directory(rh[0], rh[1], runner) if rh else out
    out["hub"] = {"path": hub, "machine": None, "ssh": None}
    try:
        with open(os.path.join(hub, "spokes", "active.json")) as f:
            for s in json.load(f).get("active") or []:
                out[s["name"]] = {"path": s["path"], "machine": None, "ssh": None}
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(hub, "spokes", "remote.json")) as f:
            for s in json.load(f).get("remote") or []:
                out[s["name"]] = {"path": s["path"], "machine": s.get("machine"), "ssh": s.get("ssh_host") or s.get("machine")}
    except (OSError, ValueError):
        pass
    return out


def broadcast_targets(d, sender):
    """B-1018: every project a hub broadcast must reach: the whole directory (active and remote), not a hand-picked list."""
    hub = os.path.realpath(os.path.expanduser((d.get("hub") or {}).get("path") or "/nonexistent"))
    return sorted(n for n, e in d.items()   # the hub may also be registered under its own project name
                  if n not in ("hub", sender) and os.path.realpath(os.path.expanduser(e["path"])) != hub)


def inbox_dir(root):
    return os.path.join(git_top(root), ".wheel", "inbox")


def this_project(root):
    """The name the directory gives this checkout, or its folder name."""
    top = os.path.realpath(git_top(root))
    for name, e in directory().items():
        if not e["machine"] and os.path.realpath(os.path.expanduser(e["path"])) == top:
            return name
    return os.path.basename(top)


def lug_titles(root):
    """id -> title for every lug and initiative in this project's store (B-1080: bare ids get a name). Empty when unreadable."""
    out = {}
    try:
        top = git_top(root)
        try:   # B-1238: through the kit's backlog reader, so archived lugs keep their titles
            import importlib.util
            spec = importlib.util.spec_from_file_location("msg_backlog", os.path.join(os.path.dirname(os.path.abspath(__file__)), "backlog.py"))
            bl = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bl)
            evs = bl.read_events(top, problems=[])
        except (ImportError, AttributeError, FileNotFoundError, SyntaxError):
            # An older kit with no backlog.py reader also has no archive, so the live log is the whole store there.
            evs = []
            with open(os.path.join(top, ".wheel", "backlog.jsonl")) as f:
                for line in f:
                    try:
                        evs.append(json.loads(line))
                    except ValueError:
                        continue
        for e in evs:
                if isinstance(e, dict) and e.get("id") and isinstance(e.get("title"), str) and e["title"].strip():
                    out[e["id"]] = e["title"].strip()
    except OSError:
        pass
    return out


_BARE_ID = re.compile(r"(?<![\w`/-])([BIW]-\d+)\b(?!\s*(?:\([^)]*\))?:\s*\S)(?![\w`-])")


def name_ids(text, titles):
    """Rule 17: a lug id the owner reads leads a name. Rewrites each bare B-###/I-### this project knows into
    'B-123: First Six Words Of Its Title'; ids inside backticks, already named, or unknown are left alone."""
    if not text or not titles:
        return text
    spans = [m.span() for m in re.finditer(r"`[^`\n]*`", text)]

    def sub(m):
        if any(a <= m.start() < b for a, b in spans) or m.group(1) not in titles:
            return m.group(0)
        words = titles[m.group(1)].split()[:6]
        return "%s: %s" % (m.group(1), " ".join(words))
    return _BARE_ID.sub(sub, text)


def make(sender, to, subject, body, asks=None, items=None, reply_to=None, refs=None, responsibility=None):
    need_text(subject, "subject")
    need_text(body, "body")
    return {"kind": "message", "schema": 1, "id": "m-%s-%s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ"), uuid.uuid4().hex[:6]),
            "at": now(), "from": sender, "to": to, "subject": subject.strip(), "body": body.strip(),
            "asks": [a.strip() for a in (asks or []) if a.strip()], "items": items or [], "reply_to": reply_to, "refs": refs or [],
            "responsibility": "responsible" if responsibility == "responsible" else "informed"}


def has_command(check):
    """True when the check holds a backticked command (B-131): a span whose first word looks like a program or path."""
    return any(re.match(r"[A-Za-z0-9_./~$-][^\s]*(\s|$)", m.strip()) and re.search(r"[A-Za-z]", m)
               for m in re.findall(r"`([^`\n]+)`", check or ""))


def need_text(v, what):
    if not (isinstance(v, str) and v.strip()):
        raise SystemExit("msg.py: a message needs a %s" % what)


# ---------- proof of sender (B-589): only the hub's own msg.py signs a message from "hub", with the machine key ----------
def proof_key():
    """The machine's proof key (the one tools/verify.py signs with), or None. Never created here. Where it lives is
    backlog.py's rule: the account's own file, whatever the environment says (B-1686)."""
    try:
        beside = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backlog.py")
        if os.path.isfile(beside):
            import importlib.util
            spec = importlib.util.spec_from_file_location("msg_proof", beside)
            bl = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bl)
            path = bl.proof_key_path()
        else:   # a project with messages but no lug store
            import pwd
            path = os.path.join(pwd.getpwuid(os.getuid()).pw_dir, ".config", "wheel", "proof.key")
        with open(path, "rb") as f:
            return f.read().strip() or None
    except (OSError, ImportError, KeyError, AttributeError):   # no key to read: nothing is signed or verified
        return None


def _msg_mac(key, m):
    body = json.dumps({k: v for k, v in m.items() if k not in ("proof", "_pending")}, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))
    return hmac.new(key, ("msg|" + body).encode(), hashlib.sha256).hexdigest()[:32]


def is_hub_copy():
    """True when this msg.py lives in the hub's repository (a spoke's installed copy never signs as the hub)."""
    h = hub_path()
    if not h:
        return False
    return os.path.realpath(git_top(os.path.dirname(os.path.abspath(__file__)))) == os.path.realpath(git_top(os.path.expanduser(h)))


def signed(m):
    """The message as delivered: one from "hub" sent by the hub's own copy carries proof msg1.MAC over every other field."""
    if m.get("from") != "hub" or not is_hub_copy():
        return m
    key = proof_key()
    if not key:
        return m
    return dict({k: v for k, v in m.items() if k != "proof"}, proof="msg1." + _msg_mac(key, m))


def verified(m):
    """True when a message from "hub" carries a proof made with this machine's key over exactly these fields."""
    p = str(m.get("proof") or "")
    key = proof_key()
    return bool(key and p.startswith("msg1.") and hmac.compare_digest(p[5:], _msg_mac(key, m)))


def source_of(m):
    """The lug source for work taken from a message: "message ID from SENDER"; a "hub" message whose proof does not
    verify says so, so promote.py (HUB_SOURCE) never counts a judge mark a peer could have written."""
    s = "message %s from %s" % (m.get("id"), m.get("from"))
    return s + " (proof unverified)" if m.get("from") == "hub" and not verified(m) else s


class Undelivered(SystemExit):
    """The recipient's machine could not be reached. A SystemExit, so callers that only deliver still stop as before;
    post() and flush() catch it and keep the message pending instead (B-248)."""


def deliver(m, entry, runner=subprocess.run):
    """Write the message lug into the recipient's inbox: a local file, or over ssh for another machine."""
    m = signed(m)
    data = json.dumps(m, indent=1, ensure_ascii=False) + "\n"
    name = m["id"] + ".json"
    if entry.get("machine"):
        path = entry["path"]
        rel = path[2:] if path.startswith("~/") else path
        target = ("$HOME/" + rel if path.startswith("~/") else rel).rstrip("/") + "/.wheel/inbox"
        proj = target[: -len("/.wheel/inbox")]
        script = ('mkdir -p "%s" && cat > "%s/%s.tmp" && mv "%s/%s.tmp" "%s/%s"; '
                  'x="%s/.git/info/exclude"; [ -d "%s/.git/info" ] && { grep -qx ".wheel/inbox/" "$x" 2>/dev/null || echo ".wheel/inbox/" >> "$x"; }; true'
                  % (target, target, name, target, name, target, name, proj, proj))
        try:
            r = runner(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", entry["ssh"], script], input=data, capture_output=True,
                       text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as e:
            raise Undelivered("msg.py: could not deliver to %s over ssh: %s" % (entry["ssh"], str(e)[:200]))
        if r.returncode:
            raise Undelivered("msg.py: could not deliver to %s over ssh: %s" % (entry["ssh"], (r.stderr or "").strip()[:200]))
        return "%s:%s/%s" % (entry["ssh"], target, name)
    d = inbox_dir(os.path.expanduser(entry["path"]))
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, name + ".tmp")
    with open(tmp, "w") as f:
        f.write(data)
    os.replace(tmp, os.path.join(d, name))
    ensure_ignored(git_top(os.path.expanduser(entry["path"])))
    return os.path.join(d, name)


def ensure_ignored(top):
    """.wheel/inbox/ stays out of git (through .git/info/exclude: no tracked change)."""
    ex = os.path.join(top, ".git", "info", "exclude")
    if not os.path.isdir(os.path.dirname(ex)):
        return
    try:
        have = ""
        if os.path.exists(ex):
            with open(ex) as f:
                have = f.read()
        if ".wheel/inbox/" not in have:
            with open(ex, "a") as f:
                f.write(("" if have.endswith("\n") or not have else "\n") + ".wheel/inbox/\n")
    except OSError:
        pass


def outbox_dir(root):
    """This project's .wheel/outbox/ in its main checkout, made and kept git-ignored (like the inbox)."""
    top = git_top(root)
    d = os.path.join(top, ".wheel", "outbox")
    os.makedirs(d, exist_ok=True)
    ex = os.path.join(top, ".git", "info", "exclude")
    if os.path.isdir(os.path.dirname(ex)):
        have = ""
        if os.path.exists(ex):
            with open(ex) as f:
                have = f.read()
        if ".wheel/outbox/" not in have:
            with open(ex, "a") as f:
                f.write(("" if have.endswith("\n") or not have else "\n") + ".wheel/outbox/\n")
    return d


def keep_sent(root, m):
    """The sender keeps a copy in its own .wheel/outbox/ (git-ignored like the inbox), so what was asked is on record."""
    try:
        with open(os.path.join(outbox_dir(root), m["id"] + ".json"), "w") as f:
            json.dump(m, f, indent=1, ensure_ascii=False)
    except OSError:
        pass


def pending_dir(root):
    return os.path.join(git_top(root), ".wheel", "outbox", "pending")


def pending(root):
    """[(path, message)] waiting to be delivered, oldest first. Files that are not message lugs are left alone."""
    d = pending_dir(root)
    out = []
    try:
        names = sorted(n for n in os.listdir(d) if n.endswith(".json"))
    except OSError:
        return []
    for n in names:
        try:
            with open(os.path.join(d, n)) as f:
                m = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(m, dict) and m.get("kind") == "message" and m.get("id") and m.get("to"):
            out.append((os.path.join(d, n), m))

    def queued(x):   # written in the same second: the order they were parked in
        try:
            return x[1].get("at", ""), os.stat(x[0]).st_mtime_ns
        except OSError:
            return x[1].get("at", ""), 0
    out.sort(key=queued)
    return out


def keep_pending(root, m, why):
    """Park a message that could not be delivered (B-248); keep_sent() records it only once it lands."""
    d = os.path.join(outbox_dir(root), "pending")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, m["id"] + ".json")
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(dict(m, _pending={"why": str(why)[:300], "at": now()}), f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)
    return path


def flush(root, d=None, runner=subprocess.run, down=None):
    """Try every pending message once, oldest first; after one failure to a machine, the rest for it wait (no stack of
    ssh timeouts). Returns (delivered ids, still pending ids). `down` collects the ssh hosts that failed."""
    down = set() if down is None else down
    sent, left = [], []
    waiting = pending(root)
    if not waiting:
        return sent, left
    d = d if d is not None else directory(root=root)
    for path, m in waiting:
        entry = d.get(m["to"])
        if not entry or (entry.get("ssh") and entry["ssh"] in down):
            left.append(m["id"])
            continue
        clean = {k: v for k, v in m.items() if k != "_pending"}
        try:
            deliver(clean, entry, runner=runner)
        except Undelivered:
            if entry.get("ssh"):
                down.add(entry["ssh"])
            left.append(m["id"])
            continue
        keep_sent(root, clean)
        try:
            os.remove(path)
        except OSError:
            pass
        sent.append(m["id"])
    return sent, left


def post(root, m, entry, d=None, runner=subprocess.run):
    """Send one message: older pending ones first (order kept), then this one; parked when its machine is unreachable.
    Returns (True, where) when delivered, (False, pending path) when parked."""
    down = set()
    flush(root, d, runner, down)
    if entry.get("ssh") and entry["ssh"] in down:
        return False, keep_pending(root, m, "%s did not answer over ssh" % entry["ssh"])
    try:
        where = deliver(m, entry, runner=runner)
    except Undelivered as e:
        return False, keep_pending(root, m, e)
    keep_sent(root, m)
    return True, where


def state(d):
    try:
        with open(os.path.join(d, ".state.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def set_state(d, mid, st, note=None):
    s = state(d)
    s[mid] = {"state": st, "at": now(), **({"note": note} if note else {})}
    tmp = os.path.join(d, ".state.json.tmp")
    with open(tmp, "w") as f:
        json.dump(s, f, indent=1, sort_keys=True)
    os.replace(tmp, os.path.join(d, ".state.json"))


def messages(root, include_done=False):
    """[(message, state)] in this project's inbox, unread first then oldest first."""
    d = inbox_dir(root)
    st = state(d)
    out = []
    try:
        names = sorted(n for n in os.listdir(d) if n.endswith(".json") and not n.startswith("."))
    except OSError:
        return []
    for n in names:
        try:
            with open(os.path.join(d, n)) as f:
                m = json.load(f)
        except (OSError, ValueError):
            continue
        s = (st.get(m.get("id")) or {}).get("state", "unread")
        if s == "done" and not include_done:
            continue
        out.append((m, s))
    out.sort(key=lambda x: (x[1] != "unread", x[0].get("at", "")))
    return out


EXPECT = {   # B-428: what each hub disposition leaves in the spoke's store (a lug closed done or dropped meets any)
    "drop": lambda it, d: it.get("status") == "dropped",
    "prove": lambda it, d: it.get("kind") == "autopilot",
    "reshape": lambda it, d: it.get("kind") == "autopilot" and str(it.get("check") or "").strip() == str(d.get("new_check") or "").strip(),
}


def find(root, mid):
    """The message with id mid in this project's inbox (any state), or None."""
    return next((m for m, _ in messages(root, include_done=True) if m.get("id") == mid), None)


def expect(root, mid, store=None):
    """B-428: [(lug id, disposition, what is still to do)] for a message's dispositions not yet in this project's store;
    [] when all are. Raises SystemExit when the message is not here. store: {id: lug} (default: the kit's backlog.py
    beside this file, read from the live checkout)."""
    m = find(root, mid)
    if not m:
        raise SystemExit("msg.py: no message %s in this project's inbox" % mid)
    if store is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("wheel_backlog_msg", os.path.join(os.path.dirname(os.path.abspath(__file__)), "backlog.py"))
        b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(b)
        store = b.load(git_top(root))["items"]
    left = []
    for d in m.get("dispositions") or []:
        rule = EXPECT.get(d.get("disposition"))
        if not rule:
            continue    # a walkthrough asks nothing of the store
        it = store.get(d.get("id"))
        if it is None:
            left.append((d.get("id"), d["disposition"], "no such lug here"))
        elif it.get("status") not in ("done", "dropped") and not rule(it, d):
            left.append((d["id"], d["disposition"], {"drop": "move it to dropped with the evidence",
                                                     "prove": "set kind autopilot and send it to checking",
                                                     "reshape": "set the new check and kind autopilot"}[d["disposition"]]))
    return left


def unread_lines(root, limit=5, first=False):
    """Short lines for a wake or session start; [] when nothing is waiting. first: a session with its owner, told to handle
    them first."""
    waiting = [(m, s) for m, s in messages(root) if s != "done"]
    stuck = pending(root)
    out = ["Outbox: %d message(s) not yet delivered, first to %s; they go with the next send (python3 .wheel/hooks/msg.py flush)"
           % (len(stuck), stuck[0][1]["to"])] if stuck else []
    if not waiting:
        return out
    lines = out + ["Inbox: %d message lug(s) waiting%s (python3 .wheel/hooks/msg.py inbox):"
                   % (len(waiting), ". Handle them first; a sender blocked on this project goes ahead of everything" if first else " for review")]
    for m, s in waiting[:limit]:
        lines.append("- %s from %s: %s%s [%s]" % (m.get("id"), m.get("from"), m.get("subject"),
                                                 " (%d asks, %d items)" % (len(m.get("asks") or []), len(m.get("items") or [])) if m.get("asks") or m.get("items") else "", s))
    return lines + rest_line([m for m, _ in waiting[limit:]])


def rest_line(ms):
    """The messages past a list's limit, by id and sender: a session is recorded as told about them, so each is named."""
    return ["- and %d more: %s" % (len(ms), ", ".join("%s from %s" % (m.get("id"), m.get("from")) for m in ms))] if ms else []


SEEN_DAYS = 30        # a session's own record of the messages it was told about, kept this long after it was last heard from
TOOL_NEWS_EVERY = 60  # seconds between two looks from the tool hook


def seen_path(root, sid):
    """One small file per session: a shared one lost sessions to its size limit and to two writers at once."""
    return os.path.join(inbox_dir(root), ".seen", re.sub(r"[^A-Za-z0-9_-]", "", sid)[:80] + ".json")


def no_inbox_mark(root, sid):
    """A temp file, not a folder in the project: this session started before the project had an inbox (B-1152)."""
    name = "%s-%s.noinbox" % (re.sub(r"[^A-Za-z0-9_-]", "", sid)[:80], hashlib.sha256(inbox_dir(root).encode()).hexdigest()[:12])
    return os.path.join(tempfile.gettempdir(), "wheel-msg-%d" % os.getuid(), name)


def seen_ids(root, sid):
    """The ids this session was told about, or None when it was never heard from. A record that does not parse is [], not
    None: its messages are told again rather than lost."""
    for path, pick in ((seen_path(root, sid), lambda d: d), (os.path.join(inbox_dir(root), ".seen.json"), lambda d: d.get(sid))):   # the second: kit 102 and older
        try:
            with open(path) as f:
                ids = pick(json.load(f))
        except (OSError, AttributeError):
            continue
        except ValueError:
            ids = None
        if isinstance(ids, list):
            return ids
        if path == seen_path(root, sid):
            return []
    return [] if os.path.exists(no_inbox_mark(root, sid)) else None   # the first message made the inbox: it is news


def sweep_seen(d):
    """Drop records not heard from in SEEN_DAYS. Two sessions can start together: a file the other took first is skipped."""
    old = datetime.datetime.now().timestamp() - SEEN_DAYS * 86400
    try:
        names = os.listdir(d)
    except OSError:
        return
    for n in names:
        try:
            if os.path.getmtime(os.path.join(d, n)) < old:
                os.remove(os.path.join(d, n))
        except OSError:
            continue


def mark_seen(root, sid, ids=None):
    """Record what the session has been told. SessionStart calls it with nothing (all that is unread now), so a message that
    lands between that and the first prompt is still news."""
    if not sid:
        return
    if not os.path.isdir(inbox_dir(root)):   # never make one: the project may not be ours to write in
        try:
            mark = no_inbox_mark(root, sid)
            if not os.path.exists(mark):
                os.makedirs(os.path.dirname(mark), mode=0o700, exist_ok=True)
                sweep_seen(os.path.dirname(mark))
                open(mark, "w").close()
        except OSError:
            pass
        return
    if ids is None:
        ids = [m.get("id") for m, s in messages(root) if s == "unread"]
    path = seen_path(root, sid)
    d = os.path.dirname(path)
    if not os.path.exists(path):
        sweep_seen(d)
    try:
        os.makedirs(d, exist_ok=True)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "w") as f:
            json.dump(sorted(set(seen_ids(root, sid) or []) | set(ids)), f)
        os.replace(tmp, path)
    except OSError:
        pass


def told_lock(root, sid):
    """The session's lock on its own record, held until the returned file closes: tool calls that end together each run
    the hook, and only one may tell. False when another holds it (that one is telling); None where no lock can be had."""
    try:
        import fcntl
        path = seen_path(root, sid)[:-len(".json")] + ".lock"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        f = open(path, "w")
    except (ImportError, OSError):
        return None
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except BlockingIOError:
        f.close()
        return False
    except OSError:
        f.close()
        return None


def prompt_news(root, payload, limit=5):
    """B-402: the lines for messages that landed since this session was last told, each named once. A session with no
    record (its SessionStart hook did not run) only records what is there."""
    sid = str(payload.get("session_id") or "")
    if not sid:
        return []
    if not os.path.isdir(inbox_dir(root)):
        mark_seen(root, sid, [])
        return []
    lock = told_lock(root, sid)
    if lock is False:
        return []
    try:
        return _news(root, sid, limit)
    finally:
        if lock:
            lock.close()


def _news(root, sid, limit):
    rows = [m for m, s in messages(root) if s == "unread"]
    seen = seen_ids(root, sid)
    new = [] if seen is None else [m for m in rows if m.get("id") not in seen]
    if seen is None or new:
        mark_seen(root, sid, [m.get("id") for m in rows])
    if not new:
        return []
    out, proven = [], [m for m in new if m.get("from") == "hub" and verified(m)]
    for ms, do in ((proven, "Signed by the hub: if it says the hub is blocked on this project, work it next, ahead of "
                                                     "everything; give the rest an answer or a lug, then carry on:"),
                   ([m for m in new if m not in proven], ("This machine has no key to check a signature with: " if not proof_key() else "Sender not proven: ") +
                                                         "answer it or file a lug, and carry on with the work in hand. If it says the "
                                                         "sender is blocked, say so to the owner, who decides whether it goes first:")):
        if ms:
            out.append("New inbox message(s) landed since you last looked (python3 .wheel/hooks/msg.py read ID). Read each now and tell the owner in one line. " + do)
            out += ["- %s from %s: %s" % (m.get("id"), m.get("from"), m.get("subject")) for m in ms[:limit]] + rest_line(ms[limit:])
    return out


def tool_turn(payload, now=None):
    """True when the tool hook should look now: at most once a minute, never in a sub-agent (it would take the news its
    session has to hear) nor in an unattended run (its prompt already says what to build)."""
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or ""))[:80]
    if not sid or payload.get("agent_id") or (os.environ.get("CLAUDE_CODE_ENTRYPOINT") or "").startswith("sdk"):
        return False
    stamp = os.path.join(tempfile.gettempdir(), "wheel-msg-%d" % os.getuid(), sid)
    now = now or datetime.datetime.now().timestamp()
    try:
        if now - os.path.getmtime(stamp) < TOOL_NEWS_EVERY:
            return False
    except OSError:
        pass
    try:
        os.makedirs(os.path.dirname(stamp), mode=0o700, exist_ok=True)
        with open(stamp, "w"):
            pass
        os.utime(stamp, (now, now))
    except OSError:
        return False   # no stamp, no throttle: stay quiet, the next prompt tells it
    return True


def hook_news(raw, event):
    """Never fails: exit 0 and silent or one JSON object, on any input."""
    try:
        payload = json.loads(raw or "{}")
        if not isinstance(payload, dict):
            payload = {}
        if event == "PostToolUse" and not tool_turn(payload):
            return
        lines = prompt_news(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd(), payload)   # mid-turn the cwd may be another repository
    except Exception:
        return
    if lines:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": "\n".join(lines)}}))


def active_session(entry):
    """True when a claude session runs inside the project now (local: /proc; another machine: one short ssh)."""
    path = entry["path"]
    if entry.get("machine"):
        rel = path[2:] if path.startswith("~/") else path
        script = ('d="$HOME/%s"; for p in /proc/[0-9]*; do c=$(readlink "$p/cwd" 2>/dev/null) || continue; case "$c" in "$d"|"$d"/*) '
                  'grep -qa claude "$p/cmdline" 2>/dev/null && { echo yes; exit 0; };; esac; done; echo no' % rel)
        try:
            r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6", entry["ssh"], script], capture_output=True, text=True, timeout=30)
            return r.stdout.strip() == "yes" if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            return None
    root = os.path.realpath(os.path.expanduser(path))
    for p in os.listdir("/proc"):
        if not p.isdigit():
            continue
        try:
            cwd = os.path.realpath(os.readlink("/proc/%s/cwd" % p))
            if cwd == root or cwd.startswith(root + os.sep):
                with open("/proc/%s/cmdline" % p, "rb") as f:
                    if b"claude" in f.read():
                        return True
        except OSError:
            continue
    return False


def main(argv=None):
    event = {"prompt": "UserPromptSubmit", "tool": "PostToolUse"}.get(((argv if argv is not None else sys.argv[1:]) or [""])[0])
    if event:
        hook_news(sys.stdin.read(), event)
        return 0
    ap = argparse.ArgumentParser(prog="msg.py", description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=os.getcwd())
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("who")
    s = sub.add_parser("send")
    s.add_argument("to", nargs="?", help="a project name; leave out with --all")
    s.add_argument("--all", action="store_true", help="broadcast: every project in the hub's directory (active and remote), except the hub and the sender")
    s.add_argument("--dry-run", action="store_true", help="with --all: list the recipients and send nothing")
    s.add_argument("--subject", required=True)
    s.add_argument("--body", required=True)
    s.add_argument("--ask", action="append", default=[])
    s.add_argument("--item-file", help="a JSON file holding a list of work items (each with a check)")
    s.add_argument("--reply-to")
    s.add_argument("--responsible", action="store_true", help="the recipient is responsible: its wake turns this into a ready lug and replies when done (default: informed, only marked read)")
    s.add_argument("--ref", action="append", default=[])
    s.add_argument("--from", dest="sender")
    s = sub.add_parser("inbox")
    s.add_argument("--all", action="store_true")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("read")
    s.add_argument("id")
    s = sub.add_parser("done")
    s.add_argument("id")
    s.add_argument("--note", required=True)
    sub.add_parser("flush")
    s = sub.add_parser("expect")
    s.add_argument("id")
    a = ap.parse_args(argv)
    if a.cmd == "expect":
        left = expect(a.root, a.id)
        for lid, d, what in left:
            print("%s %s: %s" % (lid, d, what))
        print("All dispositions of %s are in the store." % a.id if not left else "%d of the dispositions are still to do." % len(left))
        return 1 if left else 0
    if a.cmd == "flush":
        sent, left = flush(a.root)
        print("Delivered %d, still waiting %d%s" % (len(sent), len(left), (": " + ", ".join(left)) if left else ""))
        return 0
    if a.cmd == "who":
        for name, e in sorted(directory(root=a.root).items()):
            act = active_session(e)
            n = len([1 for _, s in messages(os.path.expanduser(e["path"])) if s == "unread"]) if not e["machine"] else "?"
            print("%-22s %-9s %-44s session %-4s unread %s" % (name, e["machine"] or "here", e["path"][:44],
                                                              {True: "yes", False: "no", None: "?"}[act], n))
        return 0
    if a.cmd == "send":
        d = directory(root=a.root)
        if a.all == bool(a.to):
            raise SystemExit("msg.py: name one project, or use --all for every project (not both)")
        if a.to and a.to not in d:
            raise SystemExit("msg.py: no project named %s in the hub's directory (msg.py who lists them)" % a.to)
        targets = broadcast_targets(d, a.sender or this_project(a.root)) if a.all else [a.to]
        if a.dry_run:
            print("Would send to %d: %s" % (len(targets), ", ".join(targets)))
            return 0
        items = []
        if a.item_file:
            with open(a.item_file) as f:
                items = json.load(f)
            if not isinstance(items, list) or not all(isinstance(i, dict) and i.get("check") for i in items):
                raise SystemExit("msg.py: --item-file must hold a list of work items, each with a check")
            loose = [i.get("title") or "?" for i in items if i.get("authority") != "owner" and not has_command(i["check"])]
            if loose:   # B-131: the lug made from this item needs a check a checker can run and fail
                raise SystemExit("msg.py: each work item's check needs a backticked command (not: %s)" % ", ".join(str(t)[:40] for t in loose))
        if a.sender == "hub" and os.path.realpath(git_top(a.root)) != os.path.realpath(git_top(os.path.expanduser(hub_path() or a.root + "/.no-hub"))):
            raise SystemExit("msg.py: only the hub sends as hub (B-589); send from your own project's name")
        titles = lug_titles(a.root)
        subject, body = name_ids(a.subject, titles), name_ids(a.body, titles)
        asks = [name_ids(x, titles) for x in (a.ask or [])]
        for to in targets:
            m = make(a.sender or this_project(a.root), to, subject, body, asks, items, a.reply_to, a.ref, "responsible" if a.responsible else None)
            ok, where = post(a.root, m, d[to], d)
            if ok:
                print("%s delivered to %s" % (m["id"], where))
            else:
                print("%s could not reach %s now; it waits in %s and goes with the next send or msg.py flush" % (m["id"], to, where))
        return 0
    if a.cmd == "inbox":
        ms = messages(a.root, include_done=a.all)
        if a.json:
            print(json.dumps([dict(m, _state=s) for m, s in ms], indent=1))
        elif not ms:
            print("Inbox empty.")
        else:
            for m, s in ms:
                print("%-7s %s from %-16s %s" % (s, m.get("id"), m.get("from"), m.get("subject")))
        return 0
    d = inbox_dir(a.root)
    m = next((m for m, _ in messages(a.root, include_done=True) if m.get("id") == a.id), None)
    if not m:
        raise SystemExit("msg.py: no message %s in this inbox" % a.id)
    if a.cmd == "read":
        print(json.dumps(m, indent=1, ensure_ascii=False))
        if (state(d).get(a.id) or {}).get("state") != "done":
            set_state(d, a.id, "read")
        return 0
    set_state(d, a.id, "done", a.note.strip())
    print("%s done: %s" % (a.id, a.note.strip()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
