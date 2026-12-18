#!/usr/bin/env python3
"""Commit-time gate (W-160): refuse the mistakes that keep recurring, at the moment they are made.

  precommit.py [--hub]           run as a git pre-commit hook on the staged files (exit 1 = commit refused)
  precommit.py selftest          prove the gate in a scratch repository (the kit canary runs this)
  precommit.py install [--hub] [ROOT]   put the hooks in ROOT's git hooks (chains to any existing pre-commit/pre-push hook)
  precommit.py [--hub] prepush REMOTE URL   run as a git pre-push hook (W-177; refs on stdin, exit 1 = push refused)

What the pre-push gate refuses (W-177): a force push (the remote's commit is not in what is pushed), deleting a
remote branch, secret-shaped text anywhere in the pushed commits (their added lines, not the working tree), and in a
live project (.wheel/config.json publishes_live) a push to main or master unless the owner set WHEEL_OWNER_PUSH=1.

What it checks, on the staged files only (added lines, so it stays fast):
  F-004  secret-shaped text, with the reviewed allowlist (hub: audits/secrets-allowlist.json, project:
         .wheel/secrets-allowlist.json; entries are path + type + sha256 of the line text, same as the hub's push gate)
  F-002  residue: __pycache__, .pytest_cache, bytecode and other cache folders
  F-009  folders or files whose name is a command-line flag (a tool treated --help as a folder name)
  F-016  a commit in a linked worktree (a session's branch) that changes the work-item log or its rendered views
         (.wheel/backlog.jsonl, BACKLOG.md, ROADMAP.md): a session writes lugs into the live checkout (lug.py does this on
         its own), where the turn save commits them, so shipping the branch never collides with the log (B-078)
  F-003  (--hub only) personal detail (identity term, email, absolute home path) in staged files under seed/ or tools/kit/
  F-018  (a wheel, not the hub) an absolute home path in a row added to ledger.jsonl: WORK.md says no row holds one, and
         a committed row can never be edited, so the row is fixed in place before it is committed (stranger trial 8)
The refusal names the file, the failure kind and the fix. It never prints a matched value. Stdlib only; no hub path is
needed in a project (the hub's fuller scanner is used when WHEEL_HUB or ~/.config/wheel/hub-path points at one).
A bug in the gate itself fails open (prints a warning, lets the commit through) so it can never lock a project."""
import hashlib, importlib.util, json, os, re, subprocess, sys, tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

RESIDUE_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".hypothesis", ".ipynb_checkpoints"}
RESIDUE_EXT = (".pyc", ".pyo")

# Written with character classes so this file does not match its own scan.
BUILTIN = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("anthropic-key", re.compile(r"sk[-]ant[-]")),
    ("openai-style-key", re.compile(r"sk[-][A-Za-z0-9]{20,}")),
    ("github-token", re.compile(r"\b(gh[pous]_[A-Za-z0-9]{20,}|github[_]pat[_])")),
    ("slack-token", re.compile(r"xox[bpas][-]")),
    ("aws-key-id", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}")),
    ("stripe-key", re.compile(r"\b[sr]k_(live|test)_[0-9A-Za-z]{20,}")),
]
ASSIGN = re.compile(r"""(password|passwd|secret|api_key|apikey|token)\s*[:=]\s*(['"])([^\s'"]{8,})\2""", re.I)
PLACEHOLDER = re.compile(r"(^test[-_]|[-_]test$|your|example|placeholder|changeme|invalid|fake|mock|xxxx|dummy|sample|todo|redacted|<|\$\{|\{\{)", re.I)
SKIP_SCAN = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Cargo.lock", "uv.lock", "go.sum", "bun.lock"}
EMPTY_SHA = hashlib.sha256(b"").hexdigest()


def run(args, cwd=None, inp=None):
    r = subprocess.run(args, cwd=cwd, input=inp, capture_output=True, text=True, errors="replace")
    return r.returncode, r.stdout, r.stderr


def toplevel(cwd=None):
    rc, out, _ = run(["git", "rev-parse", "--show-toplevel"], cwd)
    return out.strip() if rc == 0 else None


# ---------------------------------------------------------------- staged content

def staged_paths(cwd):
    rc, out, _ = run(["git", "-c", "core.quotepath=off", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"], cwd)
    return [p for p in out.split("\0") if p] if rc == 0 else []


def added_lines(cwd, rng=None):
    """{path: [(new line number, text)]} for the lines the commit adds (rng: [base, head] for a pushed range instead)."""
    rc, out, _ = run(["git", "-c", "core.quotepath=off", "diff"] + (rng or ["--cached"]) +
                     ["-U0", "--no-color", "--no-ext-diff", "--diff-filter=ACMR"], cwd)
    res, path, header, n = {}, None, False, 0
    if rc != 0:
        return res
    for l in out.split("\n"):
        if l.startswith("diff --git "):
            header, path = True, None
        elif header and l.startswith("+++ "):
            p = l[4:].rstrip("\t")
            path = p[2:] if p.startswith("b/") else None
        elif l.startswith("@@"):
            header = False
            m = re.match(r"@@ -\S+ \+(\d+)", l)
            n = int(m.group(1)) if m else 0
        elif not header and path and l.startswith("+"):
            res.setdefault(path, []).append((n, l[1:]))
            n += 1
    return res


# ---------------------------------------------------------------- the checks

def residue(paths):
    out = []
    for p in paths:
        parts = p.split("/")
        if set(parts[:-1]) & RESIDUE_DIRS or parts[-1] in RESIDUE_DIRS or p.endswith(RESIDUE_EXT):
            out.append((p, 0, "F-002", "cache residue (%s)" % next((x for x in parts if x in RESIDUE_DIRS), "bytecode"),
                        "unstage it (git rm --cached -r PATH), delete it, and run with PYTHONDONTWRITEBYTECODE=1 or python3 -B; add it to .gitignore"))
        elif any(x.startswith("-") for x in parts):
            out.append((p, 0, "F-009", "a name that is a command-line flag",
                        "a tool took a flag as a folder name: delete it (git rm --cached -r PATH), and check a tool prints usage before you run it with a flag"))
    return out


_SCANNERS = {}
_WARNED = set()


def warn_once(key, text):
    """One stderr line per process: the gate goes on, but the weaker check is never silent (B-179)."""
    if key not in _WARNED:
        _WARNED.add(key)
        sys.stderr.write("wheel gate warning: %s\n" % text)


def load_scanner(top, hub):
    if (top, hub) in _SCANNERS:
        return _SCANNERS[(top, hub)]
    cands = [os.path.join(top, "tools", "secrets_scan.py")] if hub else []
    h = os.environ.get("WHEEL_HUB")
    if not h and not hub:
        try:
            h = open(os.path.expanduser("~/.config/wheel/hub-path")).read().strip()
        except OSError:
            h = ""
    if h:
        cands.append(os.path.join(h, "tools", "secrets_scan.py"))
    mod, why = None, ""
    for p in cands:
        if not os.path.isfile(p):
            why = why or "%s is missing" % p
            continue
        try:
            spec = importlib.util.spec_from_file_location("wheel_precommit_scan", p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            if hasattr(m, "scan_text") and hasattr(m, "name_flags"):
                mod = m
                break
            why = "%s has no scan_text/name_flags" % p
        except Exception as e:  # noqa: BLE001
            why = "%s failed to load (%s)" % (p, type(e).__name__)
    if mod is None:
        warn_once("scanner", "the hub's secrets scanner could not load (%s); using the weaker built-in patterns. Set "
                  "WHEEL_HUB or ~/.config/wheel/hub-path to the hub checkout" % (why or "no hub path is set"))
    _SCANNERS[(top, hub)] = mod
    return mod


def builtin_scan(text):
    found = set()
    for n, line in enumerate(text.splitlines(), 1):
        line = line[:5000]
        hit = False
        for typ, rx in BUILTIN:
            if rx.search(line):
                found.add((n, typ))
                hit = True
        if not hit:
            for m in ASSIGN.finditer(line):
                if not PLACEHOLDER.search(m.group(3)):
                    found.add((n, "assigned-secret"))
                    break
    return sorted(found)


def builtin_name_flag(path):
    b = os.path.basename(path).lower()
    if b in (".env.example", ".env.template", ".env.sample") or ".template" in b:
        return None
    if b == ".env" or b.startswith(".env."):
        return "env-file"
    if b.endswith((".pem", ".key")) or b.startswith("id_rsa"):
        return "key-file"
    return None


def read_allow(path):
    try:
        return {(e["path"], e["type"], e["line_sha256"]) for e in json.load(open(path))["entries"]}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def secrets(top, paths, lines, hub, allow_path):
    mod = load_scanner(top, hub)
    allow = read_allow(allow_path)
    out = []
    for p in paths:
        if os.path.basename(p) in SKIP_SCAN or "node_modules/" in "/" + p:
            continue
        nf = mod.name_flags(p) if mod else builtin_name_flag(p)
        if nf and (p, nf, EMPTY_SHA) not in allow:
            out.append((p, 0, "F-004", "a file name that looks like a secret (%s)" % nf,
                        "do not commit it; keep it outside the repository or in .gitignore"))
        got = lines.get(p) or []
        if not got:
            continue
        text = "\n".join(t for _, t in got)
        if mod:
            session = hasattr(mod, "is_session_name") and mod.is_session_name(p)
            hits = mod.scan_text(text, bool(session))
        else:
            hits = builtin_scan(text)
        for idx, typ in hits:
            line_text = got[idx - 1][1] if 0 < idx <= len(got) else ""
            sha = hashlib.sha256(line_text.encode()).hexdigest()
            if (p, typ, sha) in allow:
                continue
            ln = got[idx - 1][0] if 0 < idx <= len(got) else 0
            out.append((p, ln, "F-004", "secret-shaped text (%s)" % typ,
                        "remove it; build test values at runtime (prefix + repeated filler) and never quote a real prefix. If it is a reviewed mention, "
                        "add {path, type: %s, line_sha256: %s, reason} to %s" % (typ, sha, os.path.relpath(allow_path, top))))
    return out


def identity_terms(top):
    """Names and hostname from .local/identity.json of the main checkout (a worktree has no .local of its own)."""
    rc, common, _ = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], top)
    roots = [top] + ([os.path.dirname(common.strip())] if rc == 0 and common.strip() else [])
    for r in roots:
        try:
            idn = json.load(open(os.path.join(r, ".local", "identity.json")))
            return [t for t in list(idn.get("names", [])) + [idn.get("hostname", "")] if t]
        except (OSError, ValueError, AttributeError):
            continue
    return []


def personal(top, paths, lines):
    shared = [p for p in paths if p.startswith(("seed/", "tools/kit/"))]
    if not shared:
        return []
    sys.path.insert(0, os.path.join(top, "tools"))
    try:
        import wheel  # the hub's own definition of personal detail
    except Exception as e:  # noqa: BLE001
        warn_once("wheel", "tools/wheel.py could not load (%s): the personal-detail check is off for this commit" % type(e).__name__)
        return []
    finally:
        sys.path.pop(0)
    terms = identity_terms(top)
    if not terms:
        warn_once("identity", ".local/identity.json is missing or empty: shared files are not checked for names or the "
                  "hostname (emails and home paths still are)")
    out = []
    for p in shared:
        for ln, t in lines.get(p) or []:
            kinds = []
            if any(re.search(r"\b%s\b" % re.escape(x), t, re.I) for x in terms):
                kinds.append("identity term")
            if wheel.ABS_RE.search(t):
                kinds.append("absolute path")
            if wheel.EMAIL_RE.search(t):
                kinds.append("email")
            for k in kinds:
                out.append((p, ln, "F-003", "personal detail in a shared file (%s)" % k,
                            "shared files (seed/, tools/kit/) hold no name, email, hostname or home path: use a non-email test identity, a relative path, or build it at runtime"))
    return out


LEDGER_ABS_RE = re.compile(r"(?<![\w.~])/(?:home|Users|users|mnt)/\w|(?<![A-Za-z])[A-Za-z]:\\\\|(?<![A-Za-z])[A-Za-z]:\\(?![nrt\"])")


def ledger_paths(paths, lines):
    """F-018: rows added to a wheel's ledger.jsonl that hold an absolute home path (never prints the path)."""
    if "ledger.jsonl" not in paths:
        return []
    return [("ledger.jsonl", ln, "F-018", "a new ledger row holds an absolute path",
             "rows name files by relative path (WORK.md); this row is not committed yet, so correct it in place, then commit")
            for ln, t in lines.get("ledger.jsonl") or [] if LEDGER_ABS_RE.search(t)]


LUG_LOG_FILES = (".wheel/backlog.jsonl", ".wheel/BACKLOG.md", ".wheel/ROADMAP.md", ".wheel/backlog-archive.jsonl")


def in_linked_worktree(top):
    """True when top is a linked worktree (its .git is a file), not the project's main checkout."""
    return os.path.isfile(os.path.join(top, ".git"))


def merging(top):
    """True while a merge is being committed (git's MERGE_HEAD exists for this worktree)."""
    r = subprocess.run(["git", "-C", top, "rev-parse", "--git-path", "MERGE_HEAD"], capture_output=True, text=True)
    path = r.stdout.strip()
    return r.returncode == 0 and bool(path) and os.path.exists(path if os.path.isabs(path) else os.path.join(top, path))


def lug_log(top, paths):
    """B-078: staged changes to the work-item log or its views in a linked worktree (a session's branch). A merge
    commit is not a session's edit: it carries both parents' logs (main brought into a branch to resolve a conflict,
    or the tidy merging a branch into main), so it passes (B-167; it blocked every conflict fix)."""
    if not in_linked_worktree(top) or merging(top):
        return []
    return [(p, 0, "F-016", "the work-item log changed on a session branch",
             "a branch carries no .wheel/ log diff: lug.py writes into the live checkout by itself from a worktree "
             "(or pass --root <live checkout>); unstage this file with: git restore --staged --worktree -- " + p)
            for p in paths if p in LUG_LOG_FILES]


def check(cwd=None, hub=False):
    top = toplevel(cwd)
    if not top:
        return []
    paths = staged_paths(top)
    if not paths:
        return []
    lines = added_lines(top)
    allow_path = os.path.join(top, "audits", "secrets-allowlist.json") if hub else os.path.join(top, ".wheel", "secrets-allowlist.json")
    probs = residue(paths)
    probs += lug_log(top, paths)
    probs += secrets(top, paths, lines, hub, allow_path)
    if hub:
        probs += personal(top, paths, lines)
    else:
        probs += ledger_paths(paths, lines)
    return probs


def report(probs):
    n = len(probs)
    msg = ["pre-commit refused: %d problem%s (nothing was committed)" % (n, "" if n == 1 else "s")]
    for p, ln, fid, what, fix in probs[:20]:
        msg.append("  %s%s [%s] %s" % (p, ":%d" % ln if ln else "", fid, what))
        msg.append("    fix: " + fix)
    if n > 20:
        msg.append("  ... and %d more" % (n - 20))
    return "\n".join(msg)


# ---------------------------------------------------------------- the pre-push gate (W-177)

ZERO = "0" * 40
PUSH_SCAN_CAP = 20000   # commits scanned in one push; more is refused with how to proceed, never skipped
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def prepush(top, hub, ref_lines, env=None):
    """Problems with a push: ref_lines are git's pre-push stdin lines '<local ref> <local sha> <remote ref> <remote sha>'."""
    env = os.environ if env is None else env
    probs = []
    live = False
    try:
        live = bool(json.load(open(os.path.join(top, ".wheel", "config.json"))).get("publishes_live"))
    except (OSError, ValueError, AttributeError):
        pass
    allow_path = os.path.join(top, "audits", "secrets-allowlist.json") if hub else os.path.join(top, ".wheel", "secrets-allowlist.json")
    for line in ref_lines:
        parts = line.split()
        if len(parts) != 4:
            continue
        lref, lsha, rref, rsha = parts
        branch = rref.rsplit("/", 1)[-1] if rref.startswith("refs/heads/") else rref
        if lsha.strip("0") == "":
            probs.append((rref, 0, "push", "deletes the remote branch %s" % branch, "never delete remote branches from a session; ask the owner"))
            continue
        if rsha.strip("0") != "":
            known = run(["git", "cat-file", "-e", rsha + "^{commit}"], top)[0] == 0
            if not known or run(["git", "merge-base", "--is-ancestor", rsha, lsha], top)[0] != 0:
                probs.append((rref, 0, "push", "is a force push: %s on the remote is not in what is pushed" % branch,
                              "never force-push; fetch and merge (or rebase on a private branch) and push again"))
                continue
            rc, out, _ = run(["git", "rev-list", "%s..%s" % (rsha, lsha)], top)
        else:
            rc, out, _ = run(["git", "rev-list", lsha, "--not", "--remotes"], top)
        try:
            cap = int(env.get("WHEEL_PUSH_SCAN_CAP") or PUSH_SCAN_CAP)
        except ValueError:
            cap = PUSH_SCAN_CAP
        if len(out.split()) > cap:   # every pushed commit is scanned; past the cap the push stops, it never skips (B-179)
            probs.append((rref, 0, "push", "pushes %d new commits to %s, more than the %d the gate scans in one push"
                          % (len(out.split()), branch, cap),
                          "push in steps (git push REMOTE <older commit>:refs/heads/%s, then the rest), or raise the cap "
                          "for this push: WHEEL_PUSH_SCAN_CAP=%d git push ..." % (branch, len(out.split()))))
            continue
        if live and branch in ("main", "master") and env.get("WHEEL_OWNER_PUSH") != "1":
            probs.append((rref, 0, "push", "pushes %s of a live project (it may publish)" % branch,
                          "push a branch instead and let the owner merge; the owner can set WHEEL_OWNER_PUSH=1"))
        seen = set()
        for c in out.split():   # every pushed commit: a secret added and removed again is still in the history
            parent = run(["git", "rev-parse", "-q", "--verify", c + "^"], top)[1].strip() or EMPTY_TREE
            lines = added_lines(top, [parent, c])
            for pr in secrets(top, sorted(lines), lines, hub, allow_path):
                key = (pr[0], pr[3])
                if key not in seen:
                    seen.add(key)
                    probs.append((pr[0], pr[1], pr[2], pr[3] + " in commit %s" % c[:10], pr[4]))
    return probs


# ---------------------------------------------------------------- installing the hooks

BEGIN = "# >>> wheel pre-commit (managed block) >>>"
END = "# <<< wheel pre-commit <<<"
CHAIN = "pre-commit.wheel-chain"
MARKS = {"pre-commit": (BEGIN, END, CHAIN),
         "pre-push": ("# >>> wheel pre-push (managed block) >>>", "# <<< wheel pre-push <<<", "pre-push.wheel-chain")}


def block(script_rel, args="", name="pre-commit"):
    begin, end, _ = MARKS[name]
    if name == "pre-push":
        args = args + ' prepush "$@"'
    if name == "pre-push":
        # git hands the pushed refs on stdin once: keep them in a temp file, give them to the gate, then hand the same
        # refs to whatever runs after this block (a chained hook such as git-lfs), so nothing downstream reads nothing
        return "\n".join([
            begin,
            '_wheel_top="$(git rev-parse --show-toplevel 2>/dev/null)"',
            '_wheel_in="$(mktemp 2>/dev/null || echo /tmp/wheel-prepush-$$)"; cat > "$_wheel_in"',
            'if [ -n "$_wheel_top" ] && [ -f "$_wheel_top/%s" ] && command -v python3 >/dev/null 2>&1; then' % script_rel,
            '  python3 -B "$_wheel_top/%s"%s < "$_wheel_in" || { rm -f "$_wheel_in"; exit 1; }' % (script_rel, args),
            "fi",
            'exec < "$_wheel_in"; rm -f "$_wheel_in"',
            end]) + "\n"
    return "\n".join([
        begin,
        '_wheel_top="$(git rev-parse --show-toplevel 2>/dev/null)"',
        'if [ -n "$_wheel_top" ] && [ -f "$_wheel_top/%s" ] && command -v python3 >/dev/null 2>&1; then' % script_rel,
        '  python3 -B "$_wheel_top/%s"%s || exit 1' % (script_rel, args),
        "fi",
        end]) + "\n"


def hook_dir(root):
    top = toplevel(root) or root
    rc, hp, _ = run(["git", "config", "--get", "core.hooksPath"], top)
    hp = hp.strip()
    if rc == 0 and hp:
        p = os.path.normpath(os.path.join(top, os.path.expanduser(hp)))
        if os.path.basename(p) == "_" and os.path.basename(os.path.dirname(p)) == ".husky":
            return os.path.dirname(p)  # husky 9: the generated stubs in .husky/_ run .husky/<hook>
        return p
    rc, out, _ = run(["git", "rev-parse", "--path-format=absolute", "--git-path", "hooks"], top)
    return out.strip() if rc == 0 and out.strip() else os.path.join(top, ".git", "hooks")


def hook_paths(root):
    """[pre-commit, its chained copy]: relative to the work tree when they are tracked-file locations, else absolute."""
    top = os.path.realpath(toplevel(root) or root)
    d = hook_dir(root)
    out = []
    for name in ("pre-commit", CHAIN, "pre-push", MARKS["pre-push"][2]):
        p = os.path.join(d, name)
        rel = os.path.relpath(os.path.realpath(d), top)
        inside = not rel.startswith("..") and not rel.split(os.sep)[0] == ".git"
        out.append(os.path.join(rel, name) if inside else p)
    return out


def _is_shell(text):
    if not text.startswith("#!"):
        return True  # git runs a hook without a shebang through sh
    first = text.split("\n", 1)[0]
    return bool(re.search(r"(^|[ /])(ba|da|z|k)?sh(\s|$)", first))


def install_hook(root, script_rel, args="", name="pre-commit"):
    """Add the gate to root's pre-commit (or pre-push) hook. Never overwrites: an existing hook keeps running (the block
    goes first in a shell hook; any other kind of hook is renamed beside it and run by a small wrapper). Idempotent."""
    BEGIN, END, CHAIN = MARKS[name]
    d = hook_dir(root)
    os.makedirs(d, exist_ok=True)
    target, chain = os.path.join(d, name), os.path.join(d, CHAIN)
    blk = block(script_rel, args, name)
    if not os.path.exists(target):
        text = "#!/bin/sh\n" + blk
        note = "created"
    else:
        old = open(target, errors="replace").read()
        if BEGIN in old and END in old:
            a, b = old.index(BEGIN), old.index(END) + len(END)
            text = old[:a] + blk.rstrip("\n") + old[b:]
            note = "updated"
        elif _is_shell(old):
            if old.startswith("#!"):
                first, _, rest = old.partition("\n")
                text = first + "\n" + blk + rest
            else:
                text = blk + old
            note = "chained (shell hook kept)"
        else:
            if not os.path.exists(chain):
                os.rename(target, chain)
            text = "#!/bin/sh\n" + blk + 'exec "$(dirname "$0")/%s" "$@"\n' % CHAIN
            note = "chained (existing hook kept as %s)" % CHAIN
    if not os.path.exists(target) or open(target, errors="replace").read() != text:
        with open(target, "w") as f:
            f.write(text)
    if not os.access(target, os.X_OK):
        os.chmod(target, os.stat(target).st_mode | 0o111)
    return note


# ---------------------------------------------------------------- selftest

def selftest():
    """Returns a list of failure strings; empty = the gate works here."""
    fails = []
    me = os.path.abspath(__file__)
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t",
                   PYTHONDONTWRITEBYTECODE="1")

        def g(*a):
            return subprocess.run(["git"] + list(a), cwd=d, capture_output=True, text=True, env=env)
        g("init", "-q")
        os.makedirs(os.path.join(d, "x", "__pycache__"))
        with open(os.path.join(d, "x", "__pycache__", "a.pyc"), "w") as f:
            f.write("z")
        with open(os.path.join(d, "ok.txt"), "w") as f:
            f.write("fine\n")
        g("add", "ok.txt")
        if subprocess.run([sys.executable, me], cwd=d, capture_output=True, text=True, env=env).returncode != 0:
            fails.append("a clean commit was refused")
        g("add", "-f", "x/__pycache__/a.pyc")
        r = subprocess.run([sys.executable, me], cwd=d, capture_output=True, text=True, env=env)
        if r.returncode != 1 or "F-002" not in r.stderr:
            fails.append("a staged __pycache__ was not refused")
    return fails


def main(argv):
    hub = "--hub" in argv
    args = [a for a in argv if not a.startswith("--")]
    if args[:1] == ["selftest"]:
        fails = selftest()
        for f in fails:
            print("precommit selftest: " + f)
        return 1 if fails else 0
    if args[:1] == ["install"]:
        root = os.path.abspath(args[1]) if len(args) > 1 else os.getcwd()
        rel = "tools/kit/precommit.py" if hub else ".wheel/hooks/precommit.py"
        print("pre-commit hook %s in %s" % (install_hook(root, rel, " --hub" if hub else ""), hook_dir(root)))
        print("pre-push hook %s in %s" % (install_hook(root, rel, " --hub" if hub else "", "pre-push"), hook_dir(root)))
        return 0
    if args[:1] == ["prepush"]:
        top = toplevel(None)
        try:
            probs = prepush(top, hub, sys.stdin.read().splitlines()) if top else []
        except Exception as e:  # noqa: BLE001  (a bug in the gate must never lock a project)
            print("pre-push gate skipped, it failed itself: %s: %s" % (type(e).__name__, str(e)[:120]), file=sys.stderr)
            return 0
        if probs:
            print(report(probs).replace("pre-commit refused", "pre-push refused").replace("nothing was committed", "nothing was pushed"),
                  file=sys.stderr)
            return 1
        return 0
    if args:
        print("usage: precommit.py [--hub] | selftest | install [--hub] [ROOT] | prepush REMOTE URL", file=sys.stderr)
        return 2
    try:
        probs = check(None, hub)
    except Exception as e:  # noqa: BLE001  (the gate must never lock a project)
        print("pre-commit gate skipped, it failed itself: %s: %s" % (type(e).__name__, str(e)[:120]), file=sys.stderr)
        return 0
    if probs:
        print(report(probs), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
