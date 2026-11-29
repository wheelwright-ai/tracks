# Scout: viewer-escapes-track-content

Written by the security advisor on 2026-11-29. Protects the viewer against script injection from a loaded Track file

Re-run it with no model: `python3 .wheel/hooks/scouts.py run viewer-escapes-track-content --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `viewer/app.js`, light): the HTML escape helper is still defined. Expects {"contains": "function escapeHtml(", "exists": true}.
- **c2** (file `viewer/app.js`, light): the escape helper still replaces the less-than sign. Expects {"contains": ".replaceAll(\"<\", \"&lt;\")"}.
- **c3** (`grep -rnE eval\(|document\.write|insertAdjacentHTML|new Function viewer`, light): the viewer uses no eval, document.write, insertAdjacentHTML or new Function. Expects {"exit": 1}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
