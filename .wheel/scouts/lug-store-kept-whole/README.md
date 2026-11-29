# Scout: lug-store-kept-whole

Written by the historian advisor on 2026-11-29. Protects the lug event log the historian reads for patterns; a truncated or overwritten backlog.jsonl would hide the history this advisor depends on

Re-run it with no model: `python3 .wheel/hooks/scouts.py run lug-store-kept-whole --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `.wheel/backlog.jsonl`, light): the lug store still holds its status event rows. Expects {"contains": "\"event\": \"status\"", "exists": true, "min_bytes": 1000}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
