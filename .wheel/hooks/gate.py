#!/usr/bin/env python3
"""gate: deny rules and a Stop hook that runs the fast tests, watching first (B-1464). Kit part P-030.

  gate.py pretool   PreToolUse. observe mode: logs the calls the deny rules would block. enforce: denies them.
  gate.py stop      Stop. Runs the project's fast test command.

The project declares, in .wheel/config.json:
  "gate": {"mode": "observe" | "enforce",            anything but "enforce" is observe
           "fast_test": "cmd",                       or a list of checks:
           "checks": [{"command": "cmd", "cloud_only": true}],   cloud-only checks are skipped
           "acceptance_tests": ["tests/acceptance"], paths the session may not edit
           "timeout_seconds": 540}

observe: nothing is blocked; what would have been is appended to .wheel/gate-observe.log in the main checkout.
The same log also says why a tree was not hashed (not_hashed, either mode) and when the Stop hook gave up (gave_up, enforce).
enforce: the pretool hook denies pushes, merges and acceptance-test edits itself, so a mode change protects at
once; install.py and sync.py also write the deny rules into .claude/settings.json, and take out the ones they added
(recorded in .wheel/kit.json) when the mode goes back to observe or the gate block is removed. A failing test makes the Stop hook exit 2 with the failure on stderr, at most 3 times in a row; then it reports and
lets the session stop. The tests are skipped while no tracked or untracked (unignored) file has changed since they
last passed. A shell write to an acceptance test (sed -i, a redirect) is not caught. A fault inside the gate itself
never blocks. Stdlib only."""
import datetime, hashlib, json, os, re, shlex, signal, stat, subprocess, sys, tempfile, time

sys.dont_write_bytecode = True
MAX_RETRIES = 3
FINGERPRINT_SECONDS = 5                      # past either limit the tree is not hashed and the tests run
FINGERPRINT_BYTES = 256 * 1024 * 1024
BASE_DENY = ["Bash(git push*)", "Bash(gh pr merge*)"]
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
LOG = os.path.join(".wheel", "gate-observe.log")
STATE = os.path.join(".wheel", "gate-state.json")
STAMP = os.path.join(".wheel", "kit.json")   # holds "added_deny", the rollback record; sync.py commits it
PASSED = "_passed"                            # state key: fingerprint of the tree the tests last passed on
KEYWORDS = ("then", "do", "else", "elif", "if", "while", "until", "!")


def _read_json(path):
    try:
        with open(path) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def config(root):
    g = _read_json(os.path.join(root, ".wheel", "config.json")).get("gate")
    return g if isinstance(g, dict) else {}


def enforcing(cfg):
    return cfg.get("mode") == "enforce"


def acceptance_paths(cfg):
    paths = cfg.get("acceptance_tests")
    out = []
    for p in paths if isinstance(paths, list) else []:
        if isinstance(p, str):
            p = re.sub(r"^(\./|/)+", "", p.strip()).rstrip("/")
            if p and ".." not in p.split("/"):
                out.append(p)
    return out


def deny_rules(root, cfg):
    rules = list(BASE_DENY)
    for p in acceptance_paths(cfg):
        rules.append("Edit(/%s)" % (p + "/**" if os.path.isdir(os.path.join(root, p)) else p))
    return rules


def recorded(root):
    """The deny rules the gate added to this project's settings, so only those are ever removed."""
    added = _read_json(os.path.join(root, STAMP)).get("added_deny")
    return [r for r in added if isinstance(r, str)] if isinstance(added, list) else []


def plan(root, settings):
    """(deny rules now, deny rules wanted, recorded, record wanted), or None when nothing can safely be said: the
    config file does not parse, or permissions.deny is not in the shape Claude Code reads."""
    cp = os.path.join(root, ".wheel", "config.json")
    if os.path.exists(cp):
        try:
            with open(cp) as f:
                json.load(f)
        except (OSError, ValueError):
            return None
    perms = settings.get("permissions") or {}
    if not isinstance(perms, dict) or not isinstance(perms.get("deny") or [], list):
        return None
    deny = list(perms.get("deny") or [])
    cfg, added = config(root), recorded(root)
    want = deny_rules(root, cfg) if enforcing(cfg) else []
    new = [r for r in deny if r not in added or r in want]
    mine = [r for r in added if r in want and r in new]
    for rule in want:
        if rule not in new:   # a rule the owner already had is never recorded as ours
            new.append(rule)
            mine.append(rule)
    return deny, new, added, mine


def apply_deny(root, settings):
    """Called by install.py and sync.py. enforce puts the deny rules into `settings`; observe or no gate block takes
    out exactly the ones added before."""
    p = plan(root, settings)
    if p is None:
        return
    deny, new, added, mine = p
    if new != deny:
        perms = dict(settings.get("permissions") or {})
        if new:
            perms["deny"] = new
        else:
            perms.pop("deny", None)
        if perms:
            settings["permissions"] = perms
        else:
            settings.pop("permissions", None)
    if mine != added:
        path = os.path.join(root, STAMP)
        stamp = _read_json(path)
        if mine:
            stamp["added_deny"] = mine
        else:
            stamp.pop("added_deny", None)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(stamp, f, indent=1)
            f.write("\n")


def stale(root):
    """True when the project's deny rules no longer match its gate mode. Reads only."""
    stamp = _read_json(os.path.join(root, STAMP))
    parts = stamp.get("parts")
    if not (isinstance(parts, dict) and "P-030" in parts) and not recorded(root):
        return False
    try:
        with open(os.path.join(root, ".claude", "settings.json")) as f:
            settings = json.load(f)
    except (OSError, ValueError):
        return False   # a settings file that cannot be read is left alone
    p = plan(root, settings) if isinstance(settings, dict) else None
    return bool(p) and (p[0] != p[1] or p[2] != p[3])


def main_root(root):
    """The main checkout, so a removed worktree does not take the observe log with it."""
    try:
        r = subprocess.run(["git", "-C", root, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return root
    d = os.path.dirname(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else ""
    return d if d and os.path.isdir(os.path.join(d, ".wheel")) else root


def redact(text):
    """Credentials in URLs (scheme://user:token@host, user:pass@host) never reach the log."""
    text = re.sub(r"(://)[^/\s'\"]*@", r"\1***@", str(text))
    return re.sub(r"(?<![\w/*])[\w.%+-]+:[^\s/@'\"]+@(?=[\w-]+\.[\w.-]+)", "***@", text)


def log(root, **entry):
    entry = {k: redact(v) if isinstance(v, str) else v for k, v in entry.items()}
    if "what" in entry:
        entry["what"] = entry["what"][:200]
    if "tail" in entry:
        entry["tail"] = entry["tail"][-500:]
    path = os.path.join(main_root(root), LOG)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    entry = dict({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "checkout": root}, **entry)
    with open(path, "a") as f:
        f.write(json.dumps(entry) + "\n")


def _guard():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import guard
    return guard


def commands(cmd, guard, depth=0):
    """The token lists of every simple command in a command line, read with guard.py's parser: wrappers
    (VAR=1, timeout, sudo, env ...) stripped, bash -c and eval strings followed."""
    if depth > 4:
        return
    for seg in guard.segments(cmd):
        try:
            tok = shlex.split(seg)
        except ValueError:
            tok = seg.split()
        while tok and tok[0] in KEYWORDS:
            tok = tok[1:]
        for _ in range(4):
            if tok and os.path.basename(tok[0]) == "sudo":   # guard strips "sudo", not sudo's own options
                i = 1
                while i < len(tok) and tok[i].startswith("-"):
                    i += 2 if tok[i] in ("-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "--user", "--group") else 1
                tok = tok[i:]
            tok, nested = guard.unwrap(tok)
            for n in nested:
                yield from commands(n, guard, depth + 1)
            if not tok or os.path.basename(tok[0]) != "sudo":
                break
        if tok:
            yield tok


def would_deny(root, cfg, tool, tool_input):
    """The deny rule this call falls under, or None."""
    if tool == "Bash":
        guard = _guard()
        for tok in commands(str(tool_input.get("command") or ""), guard):
            name = os.path.basename(tok[0])
            if name == "git" and tok[guard.git_sub_index(tok):][:1] == ["push"]:
                return "Bash(git push*)"
            if name == "gh":
                words, i = [], 1
                while i < len(tok) and len(words) < 2:
                    if tok[i] in ("-R", "--repo"):
                        i += 2
                        continue
                    if not tok[i].startswith("-"):
                        words.append(tok[i])
                    i += 1
                if words == ["pr", "merge"]:
                    return "Bash(gh pr merge*)"
    elif tool in EDIT_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path")
        if path:
            rel = os.path.relpath(os.path.join(root, str(path)), root).replace(os.sep, "/")
            for p in acceptance_paths(cfg):
                if rel == p or rel.startswith(p + "/"):
                    return "Edit(/%s)" % p
    return None


def pretool(root, data):
    cfg = config(root)
    if not cfg:
        return 0
    tool_input = data.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    rule = would_deny(root, cfg, data.get("tool_name"), tool_input)
    if not rule:
        return 0
    if enforcing(cfg):   # deny here, so a mode change protects before anything rewrites settings.json
        _guard().deny("gate (enforce): %s is blocked in this project; the owner does it, or sets gate.mode to observe" % rule)
    what = tool_input.get("command") or tool_input.get("file_path") or tool_input.get("notebook_path")
    log(root, would_block="tool", rule=rule, what=str(what))
    return 0


def checks(cfg):
    """The commands to run here: cloud-only ones are left out."""
    listed = cfg.get("checks")
    if not isinstance(listed, list):
        listed = [{"command": cfg.get("fast_test")}]
    return [c["command"] for c in listed if isinstance(c, dict) and c.get("command") and not c.get("cloud_only")]


def _kill_group(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (OSError, AttributeError):
        p.kill()


def run_check(root, command, timeout):
    """(exit code, tail of the output). The command runs in its own process group, which never outlives this call:
    not on a timeout, not when the gate itself is told to stop, not with a child left in the background."""
    with tempfile.TemporaryFile() as out:
        p = subprocess.Popen(command, shell=isinstance(command, str), cwd=root, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True)
        late = False
        try:
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            late = True
        finally:
            _kill_group(p)
            p.wait()
        out.seek(max(out.seek(0, os.SEEK_END) - 12000, 0))
        tail = out.read().decode("utf-8", "replace")[-3000:]
    return (124, tail + "\ntimed out after %s seconds" % int(timeout)) if late else (p.returncode, tail)


def fingerprint(root, commands_, why=None):
    """A hash of the test commands and the content of every tracked or unignored file; None when it cannot be told
    (then the tests run), also when hashing passes FINGERPRINT_SECONDS or FINGERPRINT_BYTES. Only those two limits put a reason in the list `why`."""
    def over(reason):
        if why is not None:
            why.append(reason)

    slow = "time limit of %s seconds" % FINGERPRINT_SECONDS
    deadline, size = time.monotonic() + FINGERPRINT_SECONDS, 0
    try:
        r = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, timeout=FINGERPRINT_SECONDS)
        if r.returncode:
            return None
        h = hashlib.sha256(json.dumps(commands_).encode())
        own = {LOG.replace(os.sep, "/").encode(), STATE.replace(os.sep, "/").encode()}
        for name in sorted(set(r.stdout.split(b"\0")) - own - {b""}):
            if time.monotonic() > deadline:
                return over(slow)
            path = os.path.join(os.fsencode(root), name)
            h.update(name + b"\0")
            try:
                st = os.lstat(path)
            except FileNotFoundError:
                h.update(b"gone\0")
                continue
            if stat.S_ISLNK(st.st_mode):
                h.update(os.readlink(path))
            elif stat.S_ISREG(st.st_mode):
                h.update(str(st.st_mode).encode())
                size += st.st_size
                if size > FINGERPRINT_BYTES:
                    return over("size cap of %d bytes" % FINGERPRINT_BYTES)
                one = hashlib.sha256()
                with open(path, "rb") as f:
                    for chunk in iter(lambda: f.read(1024 * 1024), b""):
                        if time.monotonic() > deadline:
                            return over(slow)
                        one.update(chunk)
                h.update(one.digest())
            else:   # a submodule or nested repository: its content is not seen from here
                return None
            h.update(b"\0")
        return h.hexdigest()
    except subprocess.TimeoutExpired:
        return over(slow)
    except (OSError, subprocess.SubprocessError):
        return None


def stop(root, data):
    cfg = config(root)
    commands_ = checks(cfg)
    if not commands_:
        return 0
    started = time.monotonic()
    try:
        budget = min(float(cfg.get("timeout_seconds") or 540), 540.0)   # under the harness's 600 s hook limit
    except (TypeError, ValueError):
        budget = 540.0
    failure = None
    sid = str(data.get("session_id") or "unknown")
    sp = os.path.join(root, STATE)
    state = _read_json(sp)
    why = []
    seen = fingerprint(root, commands_, why)
    if why:
        try:
            log(root, not_hashed=why[0])
        except Exception:
            pass   # a log that cannot be written never stops the tests
    budget = max(1.0, min(budget, 540.0 - (time.monotonic() - started)))   # hashing time comes out of the tests' share
    if seen and state.get(PASSED) == seen:
        if state.pop(sid, None) is not None:
            with open(sp, "w") as f:
                json.dump(state, f)
        return 0
    for c in commands_:
        rc, out = run_check(root, c, budget / len(commands_))
        if rc:
            failure = (c if isinstance(c, str) else " ".join(c), rc, out)
            break
    tries = state.get(sid, 0) if data.get("stop_hook_active") else 0

    def save(n, passed=None):
        if state.get(sid, 0) == n and (passed is None or state.get(PASSED) == passed):
            return
        if passed:
            state[PASSED] = passed
        if n:
            state[sid] = n
        else:
            state.pop(sid, None)
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        with open(sp, "w") as f:
            json.dump(state, f)

    if failure is None:
        save(0, passed=seen)
        return 0
    command, rc, out = failure
    said = "%s failed (exit %s)" % (command, rc)
    if not enforcing(cfg):
        log(root, would_block="stop", command=command, exit=rc, tail=out)
        return 0
    if tries < MAX_RETRIES:
        save(tries + 1)
        sys.stderr.write("Fast tests fail, so the work is not finished (retry %d of %d). %s\n%s\n" % (tries + 1, MAX_RETRIES, said, out))
        return 2
    log(root, gave_up="stop", command=command, exit=rc, tail=out)
    print(json.dumps({"systemMessage": "Fast tests still fail after %d retries, stopping anyway: %s" % (MAX_RETRIES, said)}))
    return 0


def _stopped(signum, frame):
    sys.exit(1)   # unwinds run_check, which kills the test's process group


def main(argv):
    for name in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), _stopped)
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or not data:
            return 0
        root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
        if argv[1:2] == ["pretool"]:
            return pretool(root, data)
        if argv[1:2] == ["stop"]:
            return stop(root, data)
    except Exception as e:
        sys.stderr.write("gate: %s\n" % str(e)[:200])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
