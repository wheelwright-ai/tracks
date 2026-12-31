# Scout: dev-server-stays-local

Written by the security advisor on 2026-12-31. Keeps the viewer dev server bound to this machine only

Re-run it with no model: `python3 .wheel/hooks/scouts.py run dev-server-stays-local --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `serve.py`, light): serve.py still binds to the loopback address. Expects {"contains": "TCPServer((\"127.0.0.1\", port)", "exists": true}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
