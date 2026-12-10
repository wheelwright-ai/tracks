#!/usr/bin/env python3
"""PreToolUse guard. Reads the hook JSON on stdin. For Bash commands it denies these kinds:
  1. discarding uncommitted work (git checkout -- / ., git restore without --staged, git clean -f),
  2. DROP DATABASE / DROP TABLE anywhere in the command (a quoted mention is blocked too, on purpose),
  3. plain rm of anything under the projects folder (WHEEL_GUARD_ROOT, default ~/projects); move it to the
     trash folder (WHEEL_TRASH, default ~/trash_bin) instead. Paths under /tmp are fine, and so is a path that
     matches a glob in the project's own .wheel/config.json "scratch" list (project-relative; never .git or .wheel).
  4. switching branches (git checkout <branch>, git switch) in a project's main checkout.
  5. second spellings of the same losses (W-177): git reset --hard, checkout -f, switch --discard-changes, stash
     drop/clear, branch -D (allowed when nothing is lost, B-392: an archive/<name> tag holds the tip, or main already
     has every commit's patch), find -delete / -exec rm, and history rewrites on the remote: push --force/-f/
     --force-with-lease/+refspec/--mirror/--delete; and --no-verify on commit or push (never skip hooks).
  6. writes to the guard's own files (W-177): .wheel/hooks/, .claude/settings*.json, .wheel/config.json and the secrets
     allowlists, by Edit/Write or by a shell write (cp, mv, tee, sed -i, redirect ...). The kit installs them; the
     owner can set WHEEL_KIT_OK=1 to lift this.
  7. a hand merge of a wheel branch (git merge wheel/...) in a project's main checkout (B-406): it would skip the merge
     train (batched tests, the red-main ratchet); the refusal names `tools/lander.py land BRANCH`. The owner lifts it
     with WHEEL_HAND_MERGE=1 (WHEEL_MAIN_OK does not lift it).
Wrappers are unwrapped before the rules run (W-177): bash/sh -c STRING, eval, env, timeout, nice, nohup, time, sudo,
command, exec, xargs, subshells ( ) and $( ) or backticks; before, only the first word of a segment was looked at.
For Edit/Write/MultiEdit/NotebookEdit it denies any file inside a project's main checkout outside .wheel/: the main
checkout stays on main, and sessions work in their own worktree (start one with wcl). A linked worktree is allowed.
The owner can set WHEEL_MAIN_OK=1 to lift rules 4 and the edit rule. A project that cannot have worktrees (its state
lives in the checkout) sets "works_in_main": true in its .wheel/config.json: the same rules are lifted for that project.
Everything else, and any malformed input, is allowed silently (exit 0, no output).
  guard.py test      run the fixtures (fixtures/guard_cases.jsonl and the main-checkout cases)"""
import json, os, re, shlex, subprocess, sys

sys.dont_write_bytecode = True
SPLIT = re.compile(r"&&|\|\||;|\||\n")
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
MAIN_REASON = ("this is the main checkout, which stays on main: start a session with wcl to get a worktree "
               "(or the owner sets WHEEL_MAIN_OK=1)")
PROTECTED = re.compile(r"(^|/)(\.wheel/hooks/|\.claude/settings(\.local)?\.json$|\.wheel/config\.json$|"
                       r"\.wheel/secrets-allowlist\.json$|audits/secrets-allowlist\.json$)")
PROTECTED_ANY = re.compile(r"\.wheel/hooks/|\.claude/settings(\.local)?\.json|\.wheel/config\.json|secrets-allowlist\.json")
PROTECT_REASON = ("this is one of the guard's own files (kit hooks, Claude settings, the project config or the secrets "
                  "allowlist): the kit installs them from the hub (tools/kit/sync.py); the owner can set WHEEL_KIT_OK=1")
WRITERS = {"cp", "mv", "tee", "truncate", "dd", "install", "ln", "chmod", "chown", "rm", "touch", "rsync", "patch"}
WRAP_SIMPLE = {"sudo", "command", "exec", "nohup", "time", "builtin", "unbuffer", "stdbuf"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
WHEEL_REF = re.compile(r"^(refs/heads/|refs/remotes/origin/|remotes/origin/|origin/)?(wheel/.+)$")
HAND_MERGE_REASON = ("a hand merge of %s in the main checkout skips the merge train's tests: run `python3 %s land %s "
                     "--path %s` instead (it waits for the project lock and lands the branch with what it depends on); "
                     "the owner lifts this with WHEEL_HAND_MERGE=1")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def force_delete(args):
    """True when git branch ARGS force-deletes: -D (alone or bundled, -vD), or a delete (-d/--delete) with -f/--force."""
    short = [a[1:] for a in args if re.match(r"-[A-Za-z]+$", a)]
    if any("D" in a for a in short):
        return True
    deleting = "--delete" in args or any("d" in a for a in short)
    return deleting and ("--force" in args or any("f" in a for a in short))


BRANCH_REASON = ("git branch -D would lose commits of %s that are not on %s. Keep them first: "
                 "`git tag archive/NAME NAME` holds the tip, then -D is allowed (or ask the owner).")


def branch_delete_check(args, cwd):
    """B-392: a force-delete is allowed when nothing can be lost: for every named branch, an archive/<name> tag holds
    its tip, or every commit on it already has an equal patch on main (git cherry shows no +), or merging it into main
    would change nothing. Otherwise the reason, naming the branches at risk."""
    if cwd is None:
        return BRANCH_REASON % ("the branch", "main")
    names = [a for a in args if not a.startswith("-")]
    base = next((b for b in ("main", "master") if _git(cwd, "rev-parse", "--verify", "-q", "refs/heads/" + b)), "")
    risky = [n for n in names if not branch_safe(cwd, n, base)] if names else ["the branch"]
    if not risky:
        return None
    return BRANCH_REASON % (", ".join(risky), base or "main")


def branch_safe(cwd, name, base):
    tip = _git(cwd, "rev-parse", "--verify", "-q", "refs/heads/%s^{commit}" % name)
    if not tip:
        return False
    if _git(cwd, "rev-parse", "--verify", "-q", "refs/tags/archive/%s^{commit}" % name) == tip:
        return True
    if not base or name == base:
        return False
    # 1. git cherry shows no +: every commit's patch is on main (also when it landed under another hash). It skips
    #    merge commits, so a branch with merges of its own goes to test 2, which judges them by their result.
    merges = _git(cwd, "rev-list", "--merges", "-n", "1", "%s..%s" % (base, name))
    try:
        r = subprocess.run(["git", "-C", cwd, "cherry", base, name], capture_output=True, text=True, timeout=10,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0"))
        if not merges and r.returncode == 0 and not any(l.startswith("+") for l in r.stdout.splitlines()):
            return True
    except Exception:
        pass
    # 2. merging the branch into main would leave main's tree as it is: its net content is already there (a squash
    #    landing, or a branch that merged main in after its work was cherry-picked; git cherry only compares commits
    #    after the merge base, so it marks those +). A merge commit carrying a change of its own fails this.
    tree = _git(cwd, "rev-parse", base + "^{tree}")
    return bool(tree) and _git(cwd, "merge-tree", "--write-tree", base, name) == tree


def git_check(tok, cwd=None):
    """tok: tokens starting at 'git'. Return a reason or None. cwd is where the command runs (git -C moves it)."""
    i, n = 1, len(tok)
    while i < n and tok[i].startswith("-"):  # git -C dir / -c k=v / --no-pager
        if tok[i] == "-C" and i + 1 < n and cwd is not None:
            d = os.path.expanduser(tok[i + 1])
            cwd = d if os.path.isabs(d) else os.path.join(cwd, d)
        i += 2 if tok[i] in ("-C", "-c") else 1
    if i >= n:
        return None
    sub, args = tok[i], tok[i + 1:]
    if sub == "checkout" and ("--" in args or "." in args):
        return "git checkout -- / . would discard uncommitted changes in the working tree. Run `git stash` first (it keeps them recoverable)."
    if sub == "restore":
        if "--staged" in args and "--worktree" not in args:
            return None
        return "git restore would discard uncommitted changes in the working tree. Run `git stash` first (it keeps them recoverable)."
    if sub == "clean":
        if any(a == "--force" or (re.match(r"-[A-Za-z]+$", a) and "f" in a) for a in args):
            return "git clean -f would delete untracked files for good. Run `git stash -u` first, or preview with `git clean -n`."
    if sub == "reset" and "--hard" in args:
        return "git reset --hard discards uncommitted changes. Commit or `git stash` first; to move a branch, ask the owner."
    if sub == "checkout" and ("-f" in args or "--force" in args):
        return "git checkout -f discards uncommitted changes. Run `git stash` first."
    if sub == "switch" and any(a in ("-f", "--force", "--discard-changes") for a in args):
        return "git switch --discard-changes / -f discards uncommitted changes. Run `git stash` first."
    if sub == "stash" and args[:1] and args[0] in ("drop", "clear"):
        return "git stash %s deletes stashed work. Ask the owner first." % args[0]
    if sub == "branch" and force_delete(args):
        return branch_delete_check(args, cwd)
    if sub in ("commit", "push", "merge", "rebase", "am", "cherry-pick") and "--no-verify" in args:
        return "--no-verify skips the project's hooks (the secret and trap checks). Never skip hooks: fix what they report."
    if sub == "commit" and "-n" in args:
        return "git commit -n skips the project's hooks (the secret and trap checks). Never skip hooks."
    if sub == "push":
        if any(a in ("-f", "--force", "--mirror", "--delete", "-d", "--prune") or a.startswith("--force-with-lease")
               or a.startswith("--force-if-includes") or (re.match(r"-[A-Za-z]+$", a) and "f" in a) for a in args):
            return "git push --force / --mirror / --delete rewrites or deletes history on the remote. Never force-push; ask the owner."
        if any(a.startswith("+") or (a.startswith(":") and len(a) > 1) for a in args):
            return "a +refspec forces the push and a :refspec deletes a remote branch. Never force-push; ask the owner."
    return None


def scratch_globs(path):
    """(project root, globs) from the nearest .wheel/config.json above path: its "scratch" list, project-relative globs
    of throwaway files the project allows removing (* stays in one folder, ** crosses folders). ("", []) if none."""
    d = path if os.path.isdir(path) else os.path.dirname(path)
    while d and d != os.path.dirname(d):
        cfg = os.path.join(d, ".wheel", "config.json")
        if os.path.isfile(cfg):
            try:
                g = json.load(open(cfg)).get("scratch")
            except Exception:
                return d, []
            return d, [x for x in g if isinstance(x, str)] if isinstance(g, list) else []
        d = os.path.dirname(d)
    return "", []


def glob_re(g):
    out, i = "", 0
    while i < len(g):
        if g.startswith("**", i):
            out, i = out + ".*", i + 2
        elif g[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif g[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(g[i]), i + 1
    return re.compile(out + r"\Z")


def is_scratch(p):
    """True when the resolved path p matches a scratch glob of its project. Never .git or .wheel, never a glob that
    is absolute or climbs out with .."""
    root, globs = scratch_globs(p)
    if not root:
        return False
    rel = os.path.relpath(p, os.path.realpath(root))
    if rel.startswith("..") or rel.split(os.sep)[0] in (".git", ".wheel"):
        return False
    return any(not g.startswith("/") and ".." not in g.split("/") and glob_re(g).match(rel) for g in globs)


def rm_check(tok, cwd):
    """tok: tokens starting at 'rm'. Return a reason or None."""
    root = os.path.realpath(os.path.expanduser(os.environ.get("WHEEL_GUARD_ROOT") or "~/projects"))
    trash = os.path.expanduser(os.environ.get("WHEEL_TRASH") or "~/trash_bin")
    moves, end_opts = [], False
    for a in tok[1:]:
        if not end_opts and a == "--":
            end_opts = True
            continue
        if not end_opts and a.startswith("-"):
            continue
        p = os.path.expandvars(os.path.expanduser(a))
        p = os.path.realpath(p if os.path.isabs(p) else os.path.join(cwd, p))
        if p == "/tmp" or p.startswith("/tmp/") or is_scratch(p):
            continue
        if p == root or p.startswith(root + os.sep):
            dest = os.path.join(trash, os.path.relpath(p, root))
            moves.append('mkdir -p "%s" && mv "%s" "%s"' % (os.path.dirname(dest), p, dest))
    if moves:
        return "rm inside the projects folder deletes for good. Move it to the trash folder instead:\n" + "\n".join(moves)
    return None


def find_check(tok, cwd):
    """find ... -delete or -exec rm under the projects folder deletes for good, like rm."""
    if "-delete" not in tok and not any(t in ("-exec", "-execdir", "-ok", "-okdir") and i + 1 < len(tok) and
                                         os.path.basename(tok[i + 1]) in ("rm", "shred", "unlink")
                                         for i, t in enumerate(tok)):
        return None
    starts = []
    for a in tok[1:]:
        if a.startswith("-") or a in ("(", "!", ")"):
            break
        starts.append(a)
    return rm_check(["rm"] + (starts or ["."]), cwd) and "find -delete / -exec rm inside the projects folder deletes for good. Move files to the trash folder instead."


def protected_write(seg, tok):
    """A shell write to one of the guard's own files (a redirect into one, or a writing command naming one)."""
    if os.environ.get("WHEEL_KIT_OK") == "1" or not PROTECTED_ANY.search(seg):
        return None
    if re.search(r">>?\s*['\"]?[^\s'\"]*(\.wheel/hooks/|\.claude/settings|\.wheel/config\.json|secrets-allowlist)", seg):
        return PROTECT_REASON
    name = os.path.basename(tok[0]) if tok else ""
    if name in WRITERS or (name in ("sed", "perl") and any(t == "-i" or t.startswith("-i") or t == "--in-place" for t in tok[1:])):
        targets = [t for t in tok[1:] if not t.startswith("-")]
        if any(PROTECTED_ANY.search(t) for t in (targets[-1:] if name in ("cp", "mv", "install", "ln", "rsync") else targets)):
            return PROTECT_REASON
    return None


def unwrap(tok):
    """Strip wrappers from a command's tokens. Returns (tokens, nested command strings to check as well)."""
    nested = []
    for _ in range(12):
        while tok and (re.match(r"^\w+=", tok[0]) or tok[0] in WRAP_SIMPLE):
            tok = tok[1:]
        if not tok:
            break
        name = os.path.basename(tok[0])
        if name == "\\rm" or tok[0] == "\\rm":
            tok = ["rm"] + tok[1:]
            break
        if name == "env":
            i = 1
            while i < len(tok) and (tok[i].startswith("-") or re.match(r"^\w+=", tok[i])):
                i += 2 if tok[i] in ("-u", "-C", "-S", "--unset", "--chdir") else 1
            tok = tok[i:]
        elif name in ("timeout", "nice", "ionice", "chrt", "taskset"):
            i = 1
            while i < len(tok) and tok[i].startswith("-"):
                i += 2 if tok[i] in ("-n", "-s", "-k", "--signal", "--kill-after", "-c", "-p") else 1
            if name in ("timeout", "chrt", "taskset") and i < len(tok):
                i += 1   # the duration, priority or mask
            tok = tok[i:]
        elif name == "xargs":
            i = 1
            while i < len(tok) and tok[i].startswith("-"):
                i += 2 if tok[i] in ("-I", "-n", "-P", "-d", "-L", "-s", "-E", "-a") else 1
            tok = tok[i:]
        elif name in SHELLS and "-c" in tok[1:]:
            j = tok.index("-c")
            if j + 1 < len(tok):
                nested.append(tok[j + 1])
            return [], nested
        elif name == "eval":
            nested.append(" ".join(tok[1:]))
            return [], nested
        else:
            break
    return tok, nested


def split_unquoted(cmd):
    """Split on ; && || | and newlines outside quotes (cut 65 review: a commit message holding a separator and a
    destructive phrase was read as a second command). A # that starts a word begins a comment to the end of the line,
    so a quote inside a comment opens nothing; and when a quote never closes, the line is split again ignoring quotes,
    so an unbalanced quote can never hide a later command (cut 66 review: "# don't worry" then git reset --hard). That second
    pass ignores quotes and treats no # as a comment at all, since a dropped tail can hide a command."""
    parts, unclosed = _split(cmd, honour_quotes=True)
    if unclosed or "<<" in cmd:   # a heredoc body is not shell quoting: its apostrophes can pair up and hide a command
        parts = parts + _split(cmd, honour_quotes=False)[0]
    return parts


def _split(cmd, honour_quotes=True):
    out, cur, q, i, esc_end = [], [], None, 0, -1
    while i < len(cmd):
        ch = cmd[i]
        if honour_quotes and not q and ch == "#" and (not cur or (cur[-1] in " \t" and esc_end != i - 1)):
            j = cmd.find("\n", i)
            i = len(cmd) if j < 0 else j
            continue
        if not honour_quotes and ch in ("'", '"'):
            cur.append(ch)
        elif q:
            cur.append(ch)
            if ch == "\\" and q == '"' and i + 1 < len(cmd):
                cur.append(cmd[i + 1])
                i += 1
            elif ch == q:
                q = None
        elif ch in ("'", '"'):
            q = ch
            cur.append(ch)
        elif ch == "\\" and i + 1 < len(cmd):
            cur += [ch, cmd[i + 1]]
            i += 1
            esc_end = i
        elif cmd.startswith(("&&", "||"), i):
            out.append("".join(cur))
            cur = []
            i += 1
        elif ch in ";|\n":
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    out.append("".join(cur))
    return out, bool(q)


def segments(cmd):
    """The simple commands in a command line, including those inside $( ), backticks and ( ) subshells."""
    inner = re.findall(r"\$\(([^()]*)\)", cmd) + re.findall(r"`([^`]*)`", cmd)
    out = []
    for seg in split_unquoted(cmd) + [x for i in inner for x in split_unquoted(i)]:
        seg = seg.strip().lstrip("({").rstrip(")}").strip()
        if seg:
            out.append(seg)
    return out


def _git(cwd, *args):
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=10,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0"))
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def works_in_main(top):
    """True when the project's .wheel/config.json says "works_in_main": true (a project with no worktrees)."""
    try:
        with open(os.path.join(top, ".wheel", "config.json")) as f:
            return json.load(f).get("works_in_main") is True
    except Exception:
        return False


def main_checkout(cwd, escape="WHEEL_MAIN_OK"):
    """The toplevel of cwd's repo when cwd is in a project's main checkout (git-dir equals git-common-dir), else None.
    A linked worktree, a non-repo and any git trouble give None, and so does the owner's escape variable set to 1."""
    if os.environ.get(escape) == "1" or not os.path.isdir(cwd):
        return None
    top, gd, cd = _git(cwd, "rev-parse", "--show-toplevel"), _git(cwd, "rev-parse", "--git-dir"), _git(cwd, "rev-parse", "--git-common-dir")
    if not (top and gd and cd):
        return None
    if works_in_main(top):
        return None
    gd = os.path.realpath(gd if os.path.isabs(gd) else os.path.join(cwd, gd))
    cd = os.path.realpath(cd if os.path.isabs(cd) else os.path.join(cwd, cd))
    return os.path.realpath(top) if gd == cd else None


ENV_REASON = ("Blocked by the wheel guard: env files live in the main folder only. A private copy in a worktree goes stale and is lost with the "
              "worktree. Run `basher secrets render` here (it writes the main folder's file and links the dev ones), or edit the file in the main folder.")
ENV_UNLINKED = ("Blocked by the wheel guard: %s is never linked into a worktree (plain .env and production files stay in the main folder only), and a "
                "private copy here goes stale and is lost with the worktree. Edit %s instead; a tool here that needs it can be pointed at that path.")
ENV_LINKED = re.compile(r"\.env\.(test|local|dev|development|test\.local|development\.local)")   # envfiles.DEV_NAMES; envfiles_test holds them equal


def private_env(full):
    """B-1145: the refusal for a git-ignored env file that would be a real file inside a linked worktree (a link resolves to
    the main folder), else None. A name that is never linked gets the main folder's path to edit (B-1152)."""
    name, d = os.path.basename(full), os.path.dirname(full)
    if not re.match(r"^\.env(\.|$)", name) or re.search(r"template|example|sample", name) or not os.path.isdir(d):
        return None
    gd, cd = _git(d, "rev-parse", "--path-format=absolute", "--git-dir"), _git(d, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not (gd and cd and gd != cd and _git(d, "check-ignore", "--", name)):
        return None
    if ENV_LINKED.fullmatch(name):
        return ENV_REASON
    top = _git(d, "rev-parse", "--path-format=absolute", "--show-toplevel")
    rel = os.path.relpath(full, os.path.realpath(top)) if top else name
    return ENV_UNLINKED % (rel, os.path.join(os.path.dirname(cd), rel) if os.path.basename(cd) == ".git" else "the main folder's " + rel)


def edit_check(ti, cwd):
    p = ti.get("file_path") or ti.get("notebook_path")
    if not isinstance(p, str) or not p:
        return None
    full0 = os.path.realpath(p if os.path.isabs(p) else os.path.join(cwd, p))
    if os.environ.get("WHEEL_KIT_OK") != "1" and PROTECTED.search(full0.replace(os.sep, "/")):
        return PROTECT_REASON
    env = private_env(full0)
    if env:
        return env
    top = main_checkout(cwd)
    if not top:
        return None
    full = os.path.realpath(p if os.path.isabs(p) else os.path.join(cwd, p))
    if full != top and full.startswith(top + os.sep):
        rel = os.path.relpath(full, top).replace(os.sep, "/")
        if not rel.startswith(".wheel/"):
            return MAIN_REASON
    return None


def git_sub(tok, cwd):
    """(index of the git subcommand in tok, the directory git runs in after any -C)."""
    i, n = 1, len(tok)
    while i < n and tok[i].startswith("-"):
        if tok[i] == "-C" and i + 1 < n:
            d = os.path.expanduser(tok[i + 1])
            cwd = d if os.path.isabs(d) else os.path.join(cwd, d)
        i += 2 if tok[i] in ("-C", "-c") else 1
    return i, cwd


def hub_lander():
    """The lander's path for the refusal line: WHEEL_HUB or ~/.config/wheel/hub-path, else the hub's relative path."""
    h = os.environ.get("WHEEL_HUB")
    if not h:
        try:
            with open(os.path.expanduser("~/.config/wheel/hub-path")) as f:
                h = f.read().strip()
        except OSError:
            h = ""
    return os.path.join(h, "tools", "lander.py") if h else "<the hub>/tools/lander.py"


def hand_merge_check(tok, cwd):
    """tok: tokens starting at 'git'. A `git merge` of a wheel branch in a main checkout (B-406), or None."""
    i, cwd = git_sub(tok, cwd)
    if i >= len(tok) or tok[i] != "merge":
        return None
    args, wheel = tok[i + 1:], None
    for k, a in enumerate(args):
        m = WHEEL_REF.match(a)
        if m and not (k and args[k - 1] in ("-m", "--message", "-F", "--file", "-s", "--strategy", "-X")):
            wheel = m.group(2)
            break
    if not wheel:
        return None
    top = main_checkout(cwd, "WHEEL_HAND_MERGE")
    if not top:
        return None
    return HAND_MERGE_REASON % (wheel, hub_lander(), wheel, top)


def switch_check(tok, cwd):
    """tok: tokens starting at 'git'. A branch switch in a main checkout, or None."""
    i, cwd = git_sub(tok, cwd)
    n = len(tok)
    if i >= n or tok[i] not in ("checkout", "switch"):
        return None
    args = tok[i + 1:]
    if tok[i] == "checkout" and ("--" in args or "." in args):
        return None  # handled (denied) by the discard rule
    top = main_checkout(cwd)
    if not top:
        return None
    target = [a for a in args if not a.startswith("-")]
    making = any(a in ("-b", "-B", "-c", "-C", "--orphan", "--create", "--force-create", "--detach", "-d") for a in args)
    if tok[i] == "checkout" and not making:
        # a plain checkout of NAME is a branch switch only when NAME is a branch; otherwise it restores a path
        if not target or not any(_git(cwd, "rev-parse", "--verify", "-q", r + target[0]) for r in ("refs/heads/", "refs/remotes/origin/")):
            return None
    if target and target[0] == _git(cwd, "symbolic-ref", "--short", "-q", "HEAD"):
        return None  # already on it
    return MAIN_REASON


def main():
    try:
        data = json.loads(sys.stdin.read())
        tool = data.get("tool_name")
        ti = data.get("tool_input") or {}
        cwd = ti.get("cwd") or data.get("cwd") or os.getcwd()
        if tool in EDIT_TOOLS:
            reason = edit_check(ti, cwd)
            if reason:
                deny(reason)
            return
        if tool != "Bash":
            return
        cmd = ti.get("command")
        if not isinstance(cmd, str):
            return
    except Exception:
        return
    if re.search(r"drop\s+(database|table)\b", cmd, re.I):
        deny("DROP DATABASE / DROP TABLE is destructive. Ask the owner before running it.")
    reason = check_command(cmd, cwd)
    if reason:
        deny(reason)


def check_command(cmd, cwd, depth=0):
    """The first rule a command line breaks, or None. Nested shell strings (bash -c, eval) are checked too."""
    if depth > 4:
        return None
    for seg in segments(cmd):
        try:
            tok = shlex.split(seg)
        except ValueError:
            tok = seg.split()
        tok, nested = unwrap(tok)
        for n in nested:
            r = check_command(n, cwd, depth + 1)
            if r:
                return r
        if tok and tok[0] == "\\rm":
            tok[0] = "rm"
        if not tok:
            continue
        name = os.path.basename(tok[0])
        if name in ("cd", "pushd") and len(tok) > 1:   # later segments run there
            d = os.path.expanduser(tok[1])
            cwd = d if os.path.isabs(d) else os.path.join(cwd, d)
            continue
        reason = protected_write(seg, tok)
        if not reason:
            reason = git_check(tok, cwd) if name == "git" else rm_check(tok, cwd) if name == "rm" else \
                find_check(tok, cwd) if name == "find" else None
        if not reason and name == "git":
            reason = switch_check(tok, cwd) or hand_merge_check(tok, cwd)
        if reason:
            return reason
    return None


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures"))
        import guard_cases
        sys.exit(guard_cases.run_all(os.path.abspath(__file__)))
    main()
