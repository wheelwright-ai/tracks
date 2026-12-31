# Scout: cycles-dir-bounded

Written by the surveyor advisor on 2026-12-31. Catches unbounded growth of the wheel cycle records (the 'log that never stops growing' indicator); now 468K over 52 files

Re-run it with no model: `python3 .wheel/hooks/scouts.py run cycles-dir-bounded --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (`du -sk .wheel/cycles`, light): the cycles folder stays under 2 MB. Expects {"number": {"max": 2048, "regex": "^(\\d+)"}}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
