# Scout: backlog-file-bounded

Written by the surveyor advisor on 2026-12-31. Catches the backlog store growing past its current size without notice (now 382,791 bytes)

Re-run it with no model: `python3 .wheel/hooks/scouts.py run backlog-file-bounded --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `.wheel/backlog.jsonl`, light): the backlog store is present and under 1 MB. Expects {"exists": true, "max_bytes": 1000000}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
