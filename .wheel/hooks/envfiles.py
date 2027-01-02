#!/usr/bin/env python3
"""envfiles: a project's env files live in its main folder; a worktree only links to them (B-1145).

  envfiles.py sessionstart     hook (kit part P-024): repair this checkout, then say only what needs a person
  envfiles.py repair [PATH]    the same by hand

Why: a private copy in a worktree goes stale, and new keys written into it are gone when the worktree is removed.
Every session start, in a worktree, for each dev env file (DEV_NAMES, in the root and beside every package.json):
  missing or a dead link     linked to the main folder's file
  a copy with the same text  replaced by the link
  a copy that differs        left as it is and reported, by key name
Production files and plain .env are never linked (owner, r-003301); `basher secrets` reads and writes the main folder's.
Leftovers of older tools (VARIANT: .save, .migrated-*, .bak*, .tmp-secrets, .basher.json) move to the trash folder, never
deleted. A file git tracks is never touched. Values are never printed. Stdlib only; tools/hub_secrets.py and tools/wake.py
use this file too, so there is one implementation."""
import json, os, re, shutil, subprocess, sys, time

DEV_NAMES = (".env.test", ".env.test.local", ".env.local", ".env.dev", ".env.development", ".env.development.local")
VARIANT = re.compile(r"^\.env(?:\.[A-Za-z0-9_-]+)*(\.save|\.migrated-.*|\.bak([-.].*)?|\.tmp-secrets|\.basher\.json)$")
KEY = re.compile(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=[ \t]*(.*)", re.S)
SURE = re.compile(r"[A-Z][A-Z0-9_]*$")
TMP_AGE = 600   # a .tmp-secrets file younger than this may be a render at work


def git(cwd, *a):
    """git's output, or None when it failed."""
    try:
        r = subprocess.run(["git", "-C", cwd] + list(a), capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def places(path):
    """(this checkout's top folder, the main folder when it is a linked worktree else None); (None, None) outside git."""
    d = os.path.abspath(path if os.path.isdir(path) else os.path.dirname(os.path.abspath(path)))
    got = (git(d, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-dir", "--git-common-dir") or "").splitlines()
    if len(got) != 3:
        return None, None
    top, gd, cd = got
    return top, (os.path.dirname(cd) if gd != cd and os.path.basename(cd) == ".git" else None)


def tracked(path):
    return git(os.path.dirname(path) or ".", "ls-files", "--error-unmatch", "--", os.path.basename(path)) is not None


def folders(top):
    """The root and every folder with a package.json git knows."""
    got = git(top, "ls-files", "--", "package.json", "**/package.json") or ""
    return ["."] + sorted({os.path.dirname(f) for f in got.splitlines()} - {""})


def ignored(path):
    return git(os.path.dirname(path), "check-ignore", "-q", "--", os.path.basename(path)) is not None


def ignore(main, src, dst, say=None):
    """Keep the file and its link out of git without touching a tracked file. Both are asked: the branch may lack the
    ignore line main has, and a committed link would replace main's file on the merge. False when git would still see it. An exclude entry covers every folder and stays, so adding one is said."""
    name = os.path.basename(dst)
    if ignored(dst) and (ignored(src) or not os.path.isdir(os.path.dirname(src))):
        return True
    ex = os.path.join(main, ".git", "info", "exclude")
    os.makedirs(os.path.dirname(ex), exist_ok=True)
    prev = open(ex).read() if os.path.exists(ex) else ""
    if name not in prev.splitlines():
        with open(ex, "a") as f:
            f.write(("" if not prev or prev.endswith("\n") else "\n") + name + "\n")
        if say is not None:
            say.append("Env files: added %s to this repository's .git/info/exclude, so git never sees it in any folder. To commit a file of that "
                       "name, remove that line." % name)
    return ignored(dst)


def put_link(src, dst):
    tmp = "%s.link-%d" % (dst, os.getpid())
    os.symlink(src, tmp)
    os.replace(tmp, dst)


def keys(path):
    """{key: [values]}, or None when a line could be part of a value: then no name is safe to print. Quoted values may span lines."""
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    out, i = {}, 0
    while i < len(lines):
        line, i = lines[i], i + 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = KEY.fullmatch(line)
        if not m:
            return None
        name, v = m.group(1), m.group(2).strip()
        q = v[:1] if v[:1] in ('"', "'", "`") else ""
        if q:
            end = re.compile(r'"(?:[^"\\]|\\.)*"' if q == '"' else "%s[^%s]*%s" % (q, q, q), re.S)
            while not end.match(v):
                if i >= len(lines):
                    return None
                v, i = v + "\n" + lines[i], i + 1
        elif v in ("", "=") and not SURE.match(name):
            return None   # the last line of a base64 value looks like this
        out.setdefault(name, []).append(v)
    return out


def same(a, b):
    with open(a, "rb") as x, open(b, "rb") as y:
        return x.read() == y.read()


UNIGNORED = "Env files: git does not ignore %s on this branch, so a link to it could be committed over the main folder's file. Ignore it in .gitignore."


def link(main, wt):
    """Link the main folder's dev env files into the worktree. Returns (names linked, lines a person should read)."""
    done, say = [], []
    for rel in folders(wt):
        for n in DEV_NAMES:
            name = n if rel == "." else os.path.join(rel, n)
            src, dst = os.path.join(main, name), os.path.join(wt, name)
            here, there = os.path.lexists(dst), os.path.isfile(src)
            if not (here or there) or not os.path.isdir(os.path.dirname(dst)):
                continue
            try:
                if os.path.islink(dst):
                    if os.path.exists(dst):
                        if there and os.path.samefile(src, dst) and not tracked(dst) and not ignore(main, src, dst, say):
                            say.append(UNIGNORED % name)
                        continue
                    if not there:
                        say.append("Env files: %s links to a file that is gone and the main folder has none: run `basher secrets render`." % name)
                        continue
                elif here:
                    if tracked(dst):
                        continue
                    if not there:
                        say.append("Env files: %s exists only in this worktree and goes when it does. Move it to the main folder (%s)." % (name, main))
                        continue
                    if not same(src, dst):
                        a, b = keys(src), keys(dst)
                        diff = None if a is None or b is None else sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                        what = ("keys: " + ", ".join(diff) if diff else "comments or order only" if diff is not None else
                                "in values that span lines, so no key is named")
                        say.append("Env files: %s here is a private copy that differs from the main folder's (%s). Nothing was changed: settle which "
                                   "values are right in the main folder, then remove this copy." % (name, what))
                        continue
                elif tracked(src):
                    continue   # this branch simply does not have it
                if not ignore(main, src, dst, say):
                    say.append(UNIGNORED % name)
                    continue
                put_link(src, dst)
                done.append(name)
            except OSError as e:
                say.append("Env files: could not link %s (%s)." % (name, e.strerror or e))
    return done, say


def variants(folder):
    try:
        return sorted(f for f in os.listdir(folder) if VARIANT.match(f) and os.path.isfile(os.path.join(folder, f)))
    except OSError:
        return []


def clean(folder, tmp_age=TMP_AGE):
    """Move untracked leftovers to the trash folder; never rm. Returns the names moved."""
    folder = os.path.abspath(folder)
    trash = os.path.join(os.path.expanduser(os.environ.get("WHEEL_TRASH") or "~/trash_bin"), "env-backups", os.path.basename(folder))
    moved = []
    for f in variants(folder):
        p = os.path.join(folder, f)
        try:
            if tracked(p) or (f.endswith(".tmp-secrets") and time.time() - os.path.getmtime(p) < tmp_age):
                continue
            for d in (os.path.dirname(trash), trash):   # makedirs gives its mode to the last folder only, and neither may be open to others
                os.makedirs(d, mode=0o700, exist_ok=True)
                if os.stat(d).st_mode & 0o077:
                    os.chmod(d, 0o700)
            dst, n = os.path.join(trash, f), 1
            while os.path.exists(dst):
                dst, n = "%s-%d" % (os.path.join(trash, f), n), n + 1
            shutil.move(p, dst)
            moved.append(f)
        except OSError:
            continue   # another session took it first
    return moved


def repair(path):
    """Everything a start does for the checkout holding path. Returns the lines a person should read ([] when all is well)."""
    top, main = places(path)
    if not top:
        return []
    say = link(main, top)[1] if main else []
    for folder in [top] + ([main] if main else []):
        moved = clean(folder)
        if moved:
            say.append("Env files: moved old leftovers to the trash folder: %s." % ", ".join(moved))
    return say


def external(path):
    """B-1722: why repair must leave path alone, None when it may run. Only the hub has a registry reader (sync.py) beside
    this file; a spoke's copy has none."""
    reader = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sync.py")
    if not os.path.isfile(reader):
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("wheel_kit_sync_envfiles", reader)
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    return sync.external_why(os.path.dirname(os.path.dirname(os.path.dirname(reader))), path)


def main(argv):
    if argv[:1] == ["sessionstart"]:   # a start never fails on this
        try:
            hook = json.loads(sys.stdin.read() or "{}")
            lines = repair(os.environ.get("CLAUDE_PROJECT_DIR") or hook.get("cwd") or os.getcwd())
            if lines:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}))
        except Exception:  # noqa: BLE001
            pass
        return 0
    if argv[:1] == ["repair"]:
        path = argv[1] if len(argv) > 1 else os.getcwd()
        why = external(path)
        if why:
            print("Env files: not repaired: %s" % why, file=sys.stderr)
            return 2
        print("\n".join(repair(path)) or "Env files: all in the main folder.")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
