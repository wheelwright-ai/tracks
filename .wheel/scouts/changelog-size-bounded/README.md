# Scout: changelog-size-bounded

Written by the surveyor advisor on 2026-11-29. Catches runaway growth of the generated docs/CHANGELOG.md (1,345,380 bytes now)

Re-run it with no model: `python3 .wheel/hooks/scouts.py run changelog-size-bounded --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `docs/CHANGELOG.md`, light): docs/CHANGELOG.md exists and stays under 2,000,000 bytes. Expects {"exists": true, "max_bytes": 2000000, "min_bytes": 1000000}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
