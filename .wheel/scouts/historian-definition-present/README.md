# Scout: historian-definition-present

Written by the historian advisor on 2026-11-29. Keeps the historian advisor's definition in the repo with its budget rule, so the weekly advisor run has its brief

Re-run it with no model: `python3 .wheel/hooks/scouts.py run historian-definition-present --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `.wheel/advisors/historian.md`, light): the historian definition still states its budget range. Expects {"contains": "Budget range", "exists": true}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
