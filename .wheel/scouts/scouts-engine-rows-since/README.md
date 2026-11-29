# Scout: scouts-engine-rows-since

Written by the historian advisor on 2026-11-29. Keeps the scout engine's rows_since check kind, which the historian relies on to watch new JSONL rows without a model

Re-run it with no model: `python3 .wheel/hooks/scouts.py run scouts-engine-rows-since --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `.wheel/hooks/scouts.py`, light): the scout engine still defines the rows_since check kind. Expects {"contains": "rows_since", "exists": true}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
