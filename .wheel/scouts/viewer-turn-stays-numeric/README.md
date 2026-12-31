# Scout: viewer-turn-stays-numeric

Written by the security advisor on 2026-12-31. The timeline writes point.turn into HTML without escaping, which is safe only while non-numeric turns are filtered out

Re-run it with no model: `python3 .wheel/hooks/scouts.py run viewer-turn-stays-numeric --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `viewer/app.js`, light): records are still filtered to numeric turns. Expects {"contains": "typeof record.turn === \"number\"", "exists": true}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
