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
PROTECTED = re.compile(r"(^|/)(wheel-approvals(/|$)|\.wheel/hooks/|\.claude/settings(\.local)?\.json$|\.wheel/config\.json$|"
                       r"\.wheel/secrets-allowlist\.json$|audits/secrets-allowlist\.json$|hooks/reference-transaction[^/]*$)")
PROTECTED_ANY = re.compile(r"wheel-approvals|\.wheel/hooks/|\.claude/settings(\.local)?\.json|\.wheel/config\.json|secrets-allowlist\.json|reference-transaction")
PROTECT_REASON = ("this is one of the guard's own files (kit hooks, Claude settings, the project config or the secrets "
                  "allowlist): the kit installs them from the hub (tools/kit/sync.py); the owner can set WHEEL_KIT_OK=1")
GUARD_STATE = re.compile(r"reference-transaction|wheel-approvals")
WRITERS = {"cp", "mv", "tee", "truncate", "dd", "install", "ln", "chmod", "chown", "rm", "touch", "rsync", "patch"}
GIT_VALUE_OPTS = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env")   # global options taking a word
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


HOOKS_PATH = re.compile(r"core\.hookspath\b", re.I)
HOOKS_PATH_REASON = ("setting core.hooksPath makes git skip the hooks in place, the hub's landing guard (B-1529) among them. "
                     "Ask the owner to do it in a normal terminal.")


def sets_hooks_path(args):
    """True when `git config ARGS` writes core.hooksPath; reading or unsetting it is fine."""
    reads = ("--get", "--get-all", "--get-regexp", "--unset", "--unset-all", "--list", "-l", "get", "unset", "list")
    return any(a.lower() == "core.hookspath" and k + 1 < len(args) and not any(b in reads for b in args[:k])
               for k, a in enumerate(args))


def git_sub_index(tok):
    """Where the subcommand sits in `git [global options] SUB ...` (gate.py uses it too)."""
    i = 1
    while i < len(tok) and tok[i].startswith("-"):
        i += 2 if tok[i] in GIT_VALUE_OPTS else 1
    return i


# B-1704: every way a shell line skips or takes away a project's own hooks
HOOKED_SUBS = ("commit", "push", "merge", "pull", "rebase", "am", "cherry-pick")
COMMIT_VALUE_SHORT = "mCcFtU"   # the rest of the bundle, or the next word, is this flag's value
COMMIT_ATTACHED_SHORT = "Su"    # an optional value, only ever attached
COMMIT_VALUE_LONG = ("--message", "--file", "--reuse-message", "--reedit-message", "--template", "--author", "--date",
                     "--trailer", "--fixup", "--squash", "--cleanup", "--pathspec-from-file", "--unified",
                     "--inter-hunk-context")
NO_VERIFY_REASON = "--no-verify skips the project's hooks (the secret and trap checks). Never skip hooks: fix what they report."
HUSKY_REASON = "HUSKY=0 skips the project's hooks (the secret and trap checks). Never skip hooks: fix what they report."
HOOK_FILE_REASON = ("this removes, moves, overwrites or switches off a git hook, so the project's checks (secrets and traps among "
                    "them) stop running. Never skip hooks: fix what they report, or ask the owner, "
                    "whose way to allow it is WHEEL_KIT_OK=1.")
HOOK_FILE = re.compile(r"(^|/)(\.git|\.husky)$|(^|/)(\.git/hooks|\.husky)(/((pre-commit|pre-push|commit-msg|prepare-commit-msg|"
                       r"pre-merge-commit|pre-rebase|pre-applypatch|applypatch-msg|reference-transaction)(\.chained)?|"
                       r"_(/.*)?|[^/]*[*?\[][^/]*))?$")


def no_verify(arg):
    """--no-verify or a shortening git still reads as it (--no-veri, --no-verif; --no-ver is ambiguous to git)."""
    return len(arg) >= len("--no-veri") and "--no-verify".startswith(arg)


def commit_skips_hooks(args):
    """True when `git commit ARGS` carries -n (alone or bundled) or --no-verify; a flag's value is never read as one."""
    i = 0
    while i < len(args):
        a, i = args[i], i + 1
        if a == "--":
            break
        if a.startswith("--"):
            if no_verify(a):
                return True
            if len(a) > 3 and any(o.startswith(a) for o in COMMIT_VALUE_LONG):
                i += 1
        elif a.startswith("-"):
            for k, ch in enumerate(a[1:], 1):
                if not ch.isalpha() or ch in COMMIT_ATTACHED_SHORT:
                    break
                if ch == "n":
                    return True
                if ch in COMMIT_VALUE_SHORT:
                    i += k == len(a) - 1
                    break
    return False


def is_hook_target(path):
    """True when path names a git hook file that a write would replace; the hook folders themselves do not count."""
    p = os.path.normpath(path).replace(os.sep, "/")
    return bool(HOOK_FILE.search(p)) and os.path.basename(p) not in (".git", ".husky") and not p.endswith(".git/hooks")


def redirect_targets(seg):
    """The words a segment redirects its output into (> >> >| &> 2>), read outside quotes."""
    out, q, i, n = [], None, 0, len(seg)
    while i < n:
        ch = seg[i]
        if ch == "\\" and q != "'":
            i += 2
            continue
        if q:
            q = None if ch == q else q
        elif ch in "'\"":
            q = ch
        elif ch == ">":
            i += 1
            while i < n and seg[i] in ">| \t":
                i += 1
            word = re.match(r"(?:'[^']*'|\"[^\"]*\"|\\.|[^\s'\";&|<>()])*", seg[i:]).group(0)
            out.append(re.sub(r"['\"\\]", "", word))
            i += len(word)
            continue
        i += 1
    return [w for w in out if w]


def without_redirects(words):
    """A command's words with its redirections, and the files they name, taken out."""
    out, skip = [], False
    for w in words:
        m = re.match(r"\d*(<<?<?|>>?\|?|&>>?)", w)
        if skip or m:
            skip = bool(m) and not skip and m.end() == len(w)
            continue
        out.append(w)
    return out


def braces(words):
    """Words with one {a,b} group written out, as the shell would pass them."""
    out = []
    for w in words:
        m = re.match(r"(.*?)\{([^{}]*,[^{}]*)\}(.*)$", w)
        out += [m.group(1) + alt + m.group(3) for alt in m.group(2).split(",")] if m else [w]
    return out


def takes_exec_away(mode):
    """True when `chmod MODE` leaves the owner unable to run the file."""
    if re.fullmatch(r"[0-7]{1,4}", mode):
        return not int(mode, 8) & 0o100
    clauses = [re.fullmatch(r"([ugoa]*)([-+=])([rwxXst]*)", c) for c in mode.split(",")]
    return all(clauses) and any((not m[1] or "u" in m[1] or "a" in m[1]) and
                                (m[2] == "-" and "x" in m[3] or m[2] == "=" and "x" not in m[3].lower()) for m in clauses)


def hook_file_check(seg, tok, cwd):
    """A shell command that deletes, moves, empties, overwrites or un-executes a git hook (or the folder holding
    them), or None. Common forms only: a path held in a variable, an alias, find or another language gets round it."""
    if os.environ.get("WHEEL_KIT_OK") == "1":
        return None

    def full(word):
        return os.path.normpath(os.path.join(cwd or ".", os.path.expanduser(word))).replace(os.sep, "/")

    def hook(word):
        path = full(word)
        if path.startswith("/tmp/") and not path.startswith(os.path.normpath(cwd or ".") + "/"):
            return False   # taking a throwaway clone elsewhere in /tmp apart switches off no hook of this project
        return bool(HOOK_FILE.search(path))

    if any(is_hook_target(full(w)) for w in redirect_targets(seg)):
        return HOOK_FILE_REASON
    if not tok:
        return None
    name, args = os.path.basename(tok[0]), tok[1:]
    words = braces([a for a in args if not a.startswith("-")])
    hit = False
    if name in ("rm", "unlink", "shred", "truncate", "rmdir"):
        # .git on its own is left to the rm rules: removing a whole clone is not a hook skip
        hit = any(hook(w) and os.path.basename(w.rstrip("/")) != ".git" for w in words)
    elif name == "mv":
        into = any(a in ("-t", "--target-directory") or a.startswith("--target-directory=") for a in args)
        moved = without_redirects(words)
        hit = any(hook(w) for w in (moved if into else moved[:-1]))
    elif name == "chmod":
        modes = [a for a in args if takes_exec_away(a)]
        hit = bool(modes) and any(hook(w) for w in words if w not in modes)
    plain = without_redirects(words)
    if name == "tee":
        hit = any(is_hook_target(full(w)) for w in plain)
    elif name == "dd":
        hit = any(a.startswith("of=") and is_hook_target(full(a[3:])) for a in args)
    elif name == "sed" and any(a == "--in-place" or a.startswith(("--in-place=", "-i")) for a in args):
        hit = any(is_hook_target(full(w)) for w in plain)
    if name in ("cp", "ln", "mv", "install", "rsync") and len(plain) > 1:   # the destination is overwritten
        hit = hit or is_hook_target(full(plain[-1]))
    return HOOK_FILE_REASON if hit else None


def git_check(tok, cwd=None, line=None, chdirs=()):
    """tok: tokens starting at 'git'. Return a reason or None. cwd is where the command runs (git -C moves it);
    line is new_line()'s record and chdirs any env -C in front, both used to resolve where a config write lands."""
    start, dirs, other_target = cwd, list(chdirs), False
    for d in chdirs:
        if cwd is not None:
            cwd = os.path.join(cwd, os.path.expanduser(d))
    i, n = 1, len(tok)
    while i < n and tok[i].startswith("-"):  # git -C dir / -c k=v / --no-pager
        if tok[i] == "-C" and i + 1 < n:
            dirs.append(tok[i + 1])
            if cwd is not None:
                cwd = os.path.join(cwd, os.path.expanduser(tok[i + 1]))
        elif not (tok[i] in ("-c", "--no-pager", "-P", "--config-env") or tok[i].startswith("--config-env=")):
            other_target = True   # --git-dir, --work-tree or anything else that may move the target
        i += 2 if tok[i] in GIT_VALUE_OPTS else 1
    if (line or {}).get("one_shot") or \
            any(HOOKS_PATH.match(tok[k + 1]) for k in range(1, min(i, n - 1)) if tok[k] in ("-c", "--config-env")) or \
            any(t.lower().startswith("--config-env=core.hookspath=") for t in tok[1:i]):
        return HOOKS_PATH_REASON
    if i >= n:
        return None
    sub, args = tok[i], tok[i + 1:]
    if sub == "config" and sets_hooks_path(args):
        reason = hooks_set_check(args, dirs, start, other_target, line)
        if reason:
            return reason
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
    if sub in HOOKED_SUBS and (line or {}).get("husky_off"):
        return HUSKY_REASON
    if sub == "commit" and commit_skips_hooks(args):
        return "git commit -n / --no-verify skips the project's hooks (the secret and trap checks). Never skip hooks."
    if sub != "commit" and sub in HOOKED_SUBS and any(no_verify(a) for a in args):
        return NO_VERIFY_REASON
    if sub == "am" and any(re.fullmatch(r"-[3A-Za-z]*n[3A-Za-z]*", a) for a in args):   # am's -n is --no-verify
        return NO_VERIFY_REASON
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
    if re.search(r">>?\s*['\"]?[^\s'\"]*(wheel-approvals|\.wheel/hooks/|\.claude/settings|\.wheel/config\.json|secrets-allowlist|reference-transaction)", seg):
        return PROTECT_REASON
    name = os.path.basename(tok[0]) if tok else ""
    if name in WRITERS or (name in ("sed", "perl") and any(t == "-i" or t.startswith("-i") or t == "--in-place" for t in tok[1:])):
        targets = [t for t in tok[1:] if not t.startswith("-")]
        if any(PROTECTED_ANY.search(t) for t in (targets[-1:] if name in ("cp", "mv", "install", "ln", "rsync") else targets)):
            return PROTECT_REASON
        if name == "mv" and any(GUARD_STATE.search(t) for t in targets):   # moving the hook or the approvals away (B-1529)
            return PROTECT_REASON
    return None


def shell_command(args):
    """The command string a shell is given with -c, alone or in a cluster (-lc, -euo pipefail -c), or None."""
    has_c, i = False, 0
    while i < len(args):
        a = args[i]
        if a == "--":
            i += 1
            break
        if a in ("--rcfile", "--init-file"):
            i += 2
        elif a.startswith("--"):
            i += 1
        elif len(a) > 1 and a[0] in "-+":
            has_c = has_c or (a[0] == "-" and "c" in a)
            i += 1 + sum(ch in "oO" for ch in a[1:])   # -o NAME / -O NAME take the next word
        else:
            break
    return args[i] if has_c and i < len(args) else None


SHELL_WORDS = ("then", "do", "else", "elif", "if", "while", "until", "!", "{")   # the command follows them


def unwrap(tok, line=None, chdirs=None):
    """Strip wrappers from a command's tokens. Returns (tokens, nested command strings to check as well). Git selector
    assignments stripped on the way are noted on line, and env -C directories are added to chdirs."""
    nested = []
    if line is not None and tok and tok[0] in ("export", "declare", "typeset"):
        for word in tok[1:]:
            note_assignment(line, word)
    for _ in range(12):
        while tok and (re.match(r"^\w+=", tok[0]) or tok[0] in WRAP_SIMPLE or tok[0] in SHELL_WORDS):
            if line is not None:
                note_assignment(line, tok[0])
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
                if line is not None and not tok[i].startswith("-"):
                    note_assignment(line, tok[i])
                if chdirs is not None:
                    if tok[i] in ("-C", "--chdir") and i + 1 < len(tok):
                        chdirs.append(tok[i + 1])
                    elif tok[i].startswith("--chdir="):
                        chdirs.append(tok[i][len("--chdir="):])
                    elif tok[i].startswith("-C") and len(tok[i]) > 2:
                        chdirs.append(tok[i][2:])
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
        elif name in SHELLS and shell_command(tok[1:]) is not None:
            nested.append(shell_command(tok[1:]))
            return [], nested
        elif name == "eval":
            nested.append(" ".join(tok[1:]))
            return [], nested
        else:
            break
    return tok, nested


# B-1585: a persistent hooks-path setting is allowed only in a repo that is provably unguarded. Everything that cannot
# be resolved is refused. This stops accidents only: include.path, edits to .git/config and scripts still get round it.
HOOKS_VALUE_REASON = ("this value would stop the kit's commit and push checks from running here. Ask the owner to set it "
                      "in a normal terminal, then re-run the kit install so the checks move with it.")
SELECTORS = re.compile(r"^GIT_(DIR|WORK_TREE|COMMON_DIR|CONFIG|CONFIG_GLOBAL|CONFIG_SYSTEM|CONFIG_PARAMETERS|"
                       r"CONFIG_COUNT|CONFIG_KEY_\d+|CONFIG_VALUE_\d+)$")
SET_FLAGS = {"--local", "--worktree", "--add", "--replace-all", "--path", "--type=path"}   # any other option refuses
KIT_MARKS = {"pre-commit": "# >>> wheel pre-commit (managed block) >>>",   # precommit.MARKS
             "pre-push": "# >>> wheel pre-push (managed block) >>>"}


def new_line(cmd, cwd):
    """What one command line says, gathered as it is checked: where it started, where it moved, which git selectors."""
    return {"start": cwd, "moved": False, "lost": False, "visited": [], "selectors": set(), "one_shot": False,
            "husky_off": False}


HUSKY_OFF = ("HUSKY=0", "HUSKY_SKIP_HOOKS=1")   # husky 5 and later; husky 4


def note_assignment(line, word):
    name, eq, value = word.partition("=")
    if SELECTORS.match(name):
        line["selectors"].add(name)
        if eq and name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_PARAMETERS")) and HOOKS_PATH.search(value):
            line["one_shot"] = True


def note_moves(line, cmd, cwd):
    """Every directory any cd or pushd on the line names, and every git selector it assigns or exports, wherever it sits
    in its segment (if cd x; then export GIT_DIR=y; ...)."""
    for seg in segments(cmd):
        try:
            tok = shlex.split(seg)
        except ValueError:
            tok = seg.split()
        while tok and tok[0] in SHELL_WORDS:
            tok = tok[1:]
        exporting = False
        # exported, or assigned on its own: it reaches every later command (a prefix reaches only its own)
        if tok and (tok[0] in ("export", "declare", "typeset", "readonly") or all(re.match(r"^\w+=", t) for t in tok)):
            line["husky_off"] = line["husky_off"] or any(t in HUSKY_OFF for t in tok)
        for i, t in enumerate(tok):
            if "=" in t or exporting:
                note_assignment(line, t)
            exporting = exporting or t in ("export", "declare", "typeset", "readonly")
            if t not in ("cd", "pushd", "popd"):
                continue
            line["moved"] = True
            if t == "popd":
                continue
            arg = tok[i + 1] if i + 1 < len(tok) else "~"
            d = os.path.join(cwd, os.path.expanduser(arg))
            if arg.startswith("-") or "$" in arg or "`" in arg or not os.path.isdir(d):
                line["lost"] = True
            else:
                line["visited"].append(d)
                cwd = d


def hub_dir():
    h = os.environ.get("WHEEL_HUB")
    if not h:
        try:
            with open(os.path.expanduser("~/.config/wheel/hub-path")) as f:
                h = f.read().strip()
        except OSError:
            h = ""
    return h


def common_dir(d):
    out = _git(d, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return os.path.realpath(out) if out else ""


def guarded(d):
    """True when d is in a repo holding the landing guard, or in the hub or one of its worktrees."""
    common = common_dir(d)
    if not common:
        return False
    hub = hub_dir()
    if hub and os.path.isdir(hub) and common_dir(hub) == common:
        return True
    hook = os.path.join(common, "hooks", "reference-transaction")
    return any(os.path.lexists(hook + s) for s in ("", ".off", ".chained"))


def has_kit_hook(d, name, runnable=False):
    """The kit's block is in d/name; runnable also asks that git can execute the file."""
    path = os.path.join(d, name)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            marked = KIT_MARKS[name] in f.read()
    except OSError:
        return False
    return marked and (not runnable or os.access(path, os.X_OK))


def husky_dir(d):
    """husky 9 points git at .husky/_, whose stubs run the hooks in .husky."""
    d = os.path.normpath(d)
    return os.path.dirname(d) if os.path.basename(d) == "_" and os.path.basename(os.path.dirname(d)) == ".husky" else d


def keeps_kit_checks(target, value):
    """True when setting the hooks path to value in target leaves the kit's commit and push checks running. The setting
    is shared by every worktree of the repo, so the answer has to hold in each of them."""
    out = _git(target, "worktree", "list", "--porcelain") or ""
    listed = [os.path.realpath(x[len("worktree "):]) for x in out.splitlines() if x.startswith("worktree ")]
    tops = [t for t in listed if os.path.isdir(t)]
    if not tops:
        return False
    value = os.path.expanduser(value)
    if os.path.isabs(value) and any((os.path.realpath(value) + os.sep).startswith(t + os.sep) for t in listed[1:]):
        return False   # one worktree's folder would serve them all, and goes when it does

    def kept(top):
        raw = os.path.normpath(os.path.join(top, value))
        hooks = os.path.realpath(husky_dir(raw))
        inside = tops[0] if os.path.isabs(value) else top
        if not hooks.startswith(inside + os.sep) or not all(has_kit_hook(hooks, n, True) for n in KIT_MARKS):
            return False
        return husky_dir(raw) == raw or all(   # husky 9: git runs the stubs in _, not the files beside it
            os.path.isfile(os.path.join(raw, n)) and os.access(os.path.join(raw, n), os.X_OK) for n in KIT_MARKS)

    if all(kept(t) for t in tops):
        return True
    for top in tops:   # nothing to lose when no worktree runs the kit's hooks now
        now = _git(top, "rev-parse", "--path-format=absolute", "--git-path", "hooks")
        if not now or any(has_kit_hook(husky_dir(now), n) for n in KIT_MARKS):
            return False
    return True


def hooks_set_check(args, dirs, cwd, other_target, line):
    """A `git config` that writes the hooks path: a reason, or None. dirs are env -C and git -C, in order."""
    if line is None or cwd is None or other_target or line["selectors"] or \
            any(SELECTORS.match(k) for k in os.environ):
        return HOOKS_PATH_REASON
    words, skip = [], False
    for a in args:   # drop redirections
        if skip:
            skip = False
        elif re.match(r"^\d*[<>]", a):
            skip = bool(re.match(r"^\d*(<|>>?)$", a))
        else:
            words.append(a)
    if words[:1] == ["set"]:
        words = words[1:]
    pos = [a for a in words if not a.startswith("-")]
    if any(a.startswith("-") and a not in SET_FLAGS for a in words) or len(pos) != 2 or pos[0].lower() != "core.hookspath":
        return HOOKS_PATH_REASON
    value, target, absolute = pos[1], cwd, False
    for d in dirs:
        d = os.path.expanduser(d)
        absolute = absolute or os.path.isabs(d)
        target = os.path.join(target, d)
        if "$" in d or "`" in d or not os.path.isdir(target):
            return HOOKS_PATH_REASON
    if not common_dir(target) or guarded(target):
        return HOOKS_PATH_REASON
    if not absolute and line["moved"] and (line["lost"] or any(guarded(d) for d in [line["start"]] + line["visited"])):
        return HOOKS_PATH_REASON
    if not value.strip() or "$" in value or "`" in value or \
            os.path.realpath(os.path.expanduser(value)).startswith("/dev/"):
        return HOOKS_PATH_REASON
    if os.environ.get("WHEEL_KIT_OK") != "1" and not keeps_kit_checks(target, value):
        return HOOKS_VALUE_REASON
    return None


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
        elif ch == "|" and cur and cur[-1] == ">":   # >| is one redirect, not a pipe
            cur.append(ch)
        elif ch in ";|\n":
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    out.append("".join(cur))
    return out, bool(q)


HEREDOC_RE = re.compile(r"(?<!<)<<(?!<)(-?)[ \t]*(['\"\\]?)([A-Za-z_]\w*)['\"]?")


def quote_state(text):
    """The quote (' or "), or # for a comment, that the end of a shell text sits in; None when it is plain shell."""
    q, i, prev = None, 0, " "
    while i < len(text):
        ch = text[i]
        if ch == "\\" and q != "'":
            i, prev = i + 2, "x"
            continue
        if q == "#":
            q = None if ch == "\n" else q
        elif q:
            q = None if ch == q else q
        elif ch in "'\"" or (ch == "#" and prev in " \t\n;&|("):
            q = ch
        i, prev = i + 1, ch
    return q


def feeds_commit(shell, before, after):
    """True when a heredoc opened between before and after is only the message text of a git commit. shell is the
    command text ahead of its line, earlier bodies left out."""
    if re.search(r"\bgit\b[^;&|\n]*\bcommit\b[^;&|\n]*\$\([ \t]*cat[ \t]*$", before):   # -m "$(cat <<'EOF'"
        return not after.strip() and quote_state(shell + before) in (None, '"')
    if quote_state(shell + before) is not None:
        return False
    words = (_split(before)[0][-1] + " " + _split(after)[0][0]).replace("{", " ").split()
    while words and (words[0] in SHELL_WORDS or re.match(r"^\w+=", words[0])):
        words = words[1:]
    return words[:1] == ["git"] and "commit" in words and \
        any(w in ("-F-", "--file=-") or (w in ("-F", "--file") and words[k + 1:k + 2] == ["-"])
            for k, w in enumerate(words))


def drop_commit_heredocs(cmd):
    """The command line without the heredoc bodies that are only a commit message, so their text is not read as
    commands. An unquoted delimiter still runs $( ) and backticks in the body, so those are kept."""
    if "<<" not in cmd:
        return cmd
    lines, out, shell, i = cmd.split("\n"), [], "", 0
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        i += 1
        for m in list(HEREDOC_RE.finditer(ln)):
            if quote_state(shell + ln[:m.start()]) == "#":
                continue
            end = next((j for j in range(i, len(lines))
                        if (lines[j].lstrip("\t") if m.group(1) else lines[j]) == m.group(3)), None)
            if end is None:
                break
            body = lines[i:end]
            if not feeds_commit(shell, ln[:m.start()], ln[m.end():]):
                out += body
            elif not m.group(2):
                out += re.findall(r"\$\([^()]*\)|`[^`]*`", "\n".join(body))
            out.append(lines[end])
            i = end + 1
        shell += ln + "\n"
    return "\n".join(out)


def segments(cmd):
    """The simple commands in a command line, including those inside $( ), backticks and ( ) subshells."""
    inner = re.findall(r"\$\(([^()]*)\)", cmd) + re.findall(r"`([^`]*)`", cmd)
    out = []
    for seg in split_unquoted(cmd) + [x for i in inner for x in split_unquoted(i)]:
        seg = seg.strip().lstrip("({").strip()
        while seg.endswith((")", "}")) and not re.search(r"\{[^\s{}]*\}$", seg):   # a closing group, not {a,b}
            seg = seg[:-1].rstrip()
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
    if os.environ.get("WHEEL_KIT_OK") != "1" and any(is_hook_target(x) for x in (full0, os.path.join(cwd or ".", p))):
        return HOOK_FILE_REASON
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
    h = hub_dir()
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


APPROVE_REASON = ("lander.py approve records the owner's own yes to a harness change (B-1529), so a session never runs it. "
                  "Show the owner the branch and what it changes; they run it themselves in a normal terminal: "
                  "python3 %s approve BRANCH --words \"their yes\"")


PRINTERS = {"echo", "printf", "grep", "rg", "git", "cat"}   # they name the command without running it


# the two commands only the owner runs (B-1529), as they read inside one quoted string
OWNER_ONLY = re.compile(r"""(?:(lander)(?:\.py)?['"]?[\s,]+['"]?approve|(landing_guard)(?:\.py)?['"]?[\s,]+['"]?remove)\b""")
REMOVE_REASON = ("landing_guard.py remove takes the hub's landing guard out (B-1529), so a session never runs it. "
                 "The owner runs it themselves in a normal terminal.")
CARRIED_WRITE = re.compile(r"""\b(?:write\w*|rm|mv|cp|chmod|move|copy\w*|truncate|tee|ln|unlink|remove|rename|replace)\b|>|['"][wa]b?\+?['"]""")
HOOKS_PATH_FLAG = re.compile(r"(?:-c\s+|--config-env=)core\.hookspath=", re.I)
CARRIERS = {"script", "expect", "su", "runuser", "ssh", "watch", "parallel", "tmux", "screen", "flock"}   # run a string


def owner_only(which):
    return APPROVE_REASON % hub_lander() if which == "lander" else REMOVE_REASON


INTERPRETERS = ("python", "node", "perl", "ruby")


ELSEWHERE = ("ssh", "su", "runuser", "tmux", "screen")   # what they carry does not run in the tracked directory


def quoted_command(tok, cwd=None, line=None):
    """An owner-only command held whole in one token that something will run (script -c, expect -c, python -c), or None."""
    carried = False
    cwd = cwd or os.getcwd()
    for i, t in enumerate(tok):
        if HOOKS_PATH.search(t) and any(os.path.basename(x) in ELSEWHERE for x in tok[:i]):
            there = new_line(t, cwd) if line is None else dict(line)
            there["selectors"] = there["selectors"] | {"elsewhere"}   # any setting it carries is refused
            reason = check_command(t[len("--command="):] if t.startswith("--command=") else t, cwd, line=there)
            if reason:
                return reason
        if carried or t.startswith("--command="):
            m = OWNER_ONLY.search(t)
            if m:
                return owner_only(m.group(1) or m.group(2))
            if HOOKS_PATH_FLAG.search(t):
                return HOOKS_PATH_REASON
            if GUARD_STATE.search(t) and CARRIED_WRITE.search(t):
                return PROTECT_REASON
            if HOOKS_PATH.search(t) and any(os.path.basename(x).startswith(INTERPRETERS) for x in tok[:i]):
                hub = hub_dir()   # opaque code: what it will do cannot be read
                seen = [cwd] + ([line["start"]] + line["visited"] if line else [])
                if (line or {}).get("lost") or any(guarded(d) for d in seen if d) or (hub and (hub in t or os.path.realpath(hub) in t)):
                    return HOOKS_PATH_REASON
            if GUARD_STATE.search(t) or HOOKS_PATH.search(t):   # read it as the command it will run
                reason = check_command(t[len("--command="):] if t.startswith("--command=") else t, cwd, line=line)
                if reason:
                    return reason
        carried = carried or os.path.basename(t) in CARRIERS or t == "--command" or bool(re.match(r"-[A-Za-z]*c$", t))
    return None


def approve_check(tok, cwd=None, line=None):
    """A session recording the owner's approval or removing the landing guard (B-1529), or None. Matched on
    "lander.py approve" (or -m tools.lander approve) wherever it sits, so no runner in front (uv run ...) hides it."""
    if os.environ.get("WHEEL_APPROVE") == "1" or os.path.basename(tok[0]) in PRINTERS:
        return None
    for i, t in enumerate(tok[:-1]):
        name = os.path.basename(t)
        module = i and tok[i - 1] == "-m"
        if (name == "lander.py" or (module and t in ("lander", "tools.lander"))) and tok[i + 1] == "approve":
            return owner_only("lander")
        if (name == "landing_guard.py" or (module and t.endswith("landing_guard"))) and tok[i + 1] == "remove":
            return owner_only("landing_guard")
        # a shell behind a runner (uv run bash -c '...') holds the command in one token
        script = shell_command(tok[i + 1:]) if name in SHELLS else None
        if script is not None:
            for part in split_unquoted(script):
                try:
                    inner = shlex.split(part)
                except ValueError:
                    inner = part.split()
                reason = approve_check(inner, cwd, line) if inner else None
                if reason:
                    return reason
    return quoted_command(tok, cwd, line)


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


def check_command(cmd, cwd, depth=0, line=None):
    """The first rule a command line breaks, or None. Nested shell strings (bash -c, eval) are checked too."""
    if depth > 4:
        return None
    line = new_line(cmd, cwd) if line is None else line
    cmd = drop_commit_heredocs(cmd)
    note_moves(line, cmd, cwd)
    for seg in segments(cmd):
        try:
            tok = shlex.split(seg)
        except ValueError:
            tok = seg.split()
        chdirs, whole = [], tok
        tok, nested = unwrap(tok, line, chdirs)
        prefix = whole[:len(whole) - len(tok)] if not nested else whole[:-1]
        here = dict(line, husky_off=True) if any(t in HUSKY_OFF for t in prefix) else line
        run = cwd   # where env -C sends this segment
        for d in chdirs:
            run = os.path.join(run, os.path.expanduser(d))
            line["moved"] = True
            if "$" in d or "`" in d or not os.path.isdir(run):
                line["lost"] = True
            else:
                line["visited"].append(run)
        for n in nested:
            r = check_command(n, run, depth + 1, here)
            if r:
                return r
        if tok and tok[0] == "\\rm":
            tok[0] = "rm"
        if not tok:
            reason = hook_file_check(seg, tok, run)   # a bare redirect, or one after a wrapped shell
            if reason:
                return reason
            continue
        name = os.path.basename(tok[0])
        if name in ("cd", "pushd") and len(tok) > 1:   # later segments run there
            d = os.path.expanduser(tok[1])
            cwd = d if os.path.isabs(d) else os.path.join(cwd, d)
            continue
        reason = protected_write(seg, tok) or hook_file_check(seg, tok, run if chdirs else cwd)
        if not reason:
            reason = git_check(tok, cwd, here, chdirs) if name == "git" else rm_check(tok, cwd) if name == "rm" else \
                find_check(tok, cwd) if name == "find" else None
        if not reason and name == "git":
            reason = switch_check(tok, cwd) or hand_merge_check(tok, cwd)
        if not reason:
            reason = approve_check(tok, run, line)
        if reason:
            return reason
    return None


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures"))
        import guard_cases
        sys.exit(guard_cases.run_all(os.path.abspath(__file__)))
    main()
