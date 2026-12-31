# Scout: mcp-file-reads-guarded

Written by the security advisor on 2026-12-31. Keeps the MCP server from opening arbitrary or oversized files

Re-run it with no model: `python3 .wheel/hooks/scouts.py run mcp-file-reads-guarded --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (file `tools/mcp_server.py`, light): file tools still run the refuse check before opening a path. Expects {"contains": "bad = refuse(path)", "exists": true}.
- **c2** (file `tools/mcp_server.py`, light): only .jsonl files are accepted. Expects {"contains": "path.lower().endswith(\".jsonl\")"}.
- **c3** (file `tools/mcp_server.py`, light): the size cap is still applied. Expects {"contains": "os.path.getsize(path) > MAX_BYTES"}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
