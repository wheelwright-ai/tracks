# Scout: no-secret-shapes-in-tree

Written by the security advisor on 2026-11-29. Catches key-shaped strings or private key blocks in project files; prints file names only

Re-run it with no model: `python3 .wheel/hooks/scouts.py run no-secret-shapes-in-tree --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (`grep -rIlE (^|[^A-Za-z0-9_-])[s]k-[A-Za-z0-9_-]{20,}|[g]hp_[A-Za-z0-9]{30,}|[g]ithub_pat_[A-Za-z0-9_]{20,}|[A]KIA[0-9A-Z]{16}|[A]Iza[0-9A-Za-z_-]{30,}|[x]ox[baprs]-[0-9A-Za-z-]{10,}|[e]yJ[A-Za-z0-9_-]{20,}\.[e]yJ|[B]EGIN [A-Z ]*PRIVATE KEY|[s]b_secret_[A-Za-z0-9_]{10,} --exclude-dir=.git --exclude-dir=.worktrees --exclude-dir=.local --exclude-dir=node_modules --exclude=.* .`, light): no file outside dotfiles and local folders holds a known secret shape. Expects {"exit": 1}.

Severity: blocker. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
