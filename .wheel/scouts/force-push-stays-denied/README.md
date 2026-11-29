# Scout: force-push-stays-denied

Written by the security advisor on 2026-11-29. Keeps the force-push deny rules in the shared Claude settings

Re-run it with no model: `python3 .wheel/hooks/scouts.py run force-push-stays-denied --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `.claude/settings.json`, light): long-form force push is denied. Expects {"contains": "Bash(git push --force:*)", "exists": true}.
- **c2** (file `.claude/settings.json`, light): short-form force push is denied. Expects {"contains": "Bash(git push -f:*)"}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
