# Scout: ci-workflow-holds-no-secrets

Written by the security advisor on 2026-12-31. Keeps CI from exposing repository secrets to pull request code

Re-run it with no model: `python3 .wheel/hooks/scouts.py run ci-workflow-holds-no-secrets --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (`grep -rnE pull_request_target|secrets\. \.github/workflows`, light): no workflow uses pull_request_target or reads repository secrets. Expects {"exit": 2}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
