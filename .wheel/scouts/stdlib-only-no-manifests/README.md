# Scout: stdlib-only-no-manifests

Written by the health advisor on 2026-11-29. Catches a dependency manifest appearing at the repo root, which would mean a third-party dependency that the health advisor's dependency check (audit, outdated) would then need to cover

Re-run it with no model: `python3 .wheel/hooks/scouts.py run stdlib-only-no-manifests --record`. When the wake re-runs it, a break sends one notice to the project's inbox (a blocker opens a maintenance lug in the keep-healthy initiative), and a cleared message follows when it passes again.

## Checks and the outcome each expects

- **c1** (`ls -A`, light): the repo root has no package.json. Expects {"exit": 0, "stdout_not_contains": "package.json"}.
- **c2** (`ls -A`, light): the repo root has no pyproject.toml. Expects {"exit": 0, "stdout_not_contains": "pyproject.toml"}.
- **c3** (`ls -A`, light): the repo root has no requirements file. Expects {"exit": 0, "stdout_not_contains": "requirements"}.

Severity: normal. If a check breaks, read its line above, confirm it by hand, then fix the project or (if the expectation is out of date) have an advisor update this scout.
