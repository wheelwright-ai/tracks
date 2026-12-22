# Lugs

Force-ranked, one unique rank per open lug. Generated from .wheel/backlog.jsonl by backlog.py render; do not edit by hand. The roadmap (goal, initiative, lugs, history) is in .wheel/ROADMAP.md.

| rank | id | area | title | kind | status | value/effort | initiative |
|---:|---|---|---|---|---|---|---|
| 1 | B-089 | TRAX | Remove stale and push pre-approvals from .claude/settings.json allow list | autopilot | checking | 2/1 | I-004 |
| 2 | B-015 | TRAX | Tracks MCP server (stdio, Python stdlib only) with a validate_track tool | autopilot | proposed | 5/3 | - |
| 3 | B-082 | TRAX | README Start here names the latest prompt: link prompts/v4.0.0.md (latest, provisional), the variants table and the v4 sample | autopilot | ready | 4/1 | I-001 |
| 4 | B-135 | TRAX | Run-all test passes with cache folders already in the tree (tests/no_litter.sh) | autopilot | checking | 3/1 | I-004 |
| 5 | B-118 | TRAX | Make the baseline promise kit pass again | owner | blocked | 3/2 | I-001 |
| 6 | B-124 | TRAX | Red check scout:worktree-no-uncommitted: failed: c1: 1 line(s), more than 0 | autopilot | proposed | 3/2 | - |
| 7 | B-110 | TRAX | Commit the no-secret-shapes-in-tree scout with its regex rewritten in character classes so the F-004 pre-commit gate accepts it without an allowlist entry, plus a test that it still catches every key | autopilot | ready | 4/2 | I-004 |
| 8 | B-130 | TRAX | Weekly release ask names only what needs the owner | autopilot | proposed | 3/2 | - |
| 9 | B-131 | TRAX | Reply style with fixed labels and length limits | autopilot | proposed | 3/2 | - |
| 10 | B-132 | TRAX | Roll out kit 104 gradually, first to one project | autopilot | proposed | 3/2 | - |
| 11 | B-133 | TRAX | Shorter landing tests, full run once a day | autopilot | proposed | 3/2 | - |
| 12 | B-134 | TRAX | Clear time savings get built, not put to the owner | autopilot | proposed | 3/2 | - |
| 13 | B-030 | TRAX | Close I-002 The format holds: spec, validator and viewer agree: every lug is done, so its done-when may be met | autopilot | proposed | 2/1 | I-002 |
| 14 | B-031 | TRAX | Close I-003 The wheel's own sessions pick up from their last track: every lug is done, so its done-when may be met | autopilot | proposed | 2/1 | I-003 |
| 15 | B-092 | TRAX | Unstick I-001 Start here: the current prompt, a sample track and a way to check your own: no lug has moved in 5 days | autopilot | proposed | 3/1 | I-001 |
| 16 | B-032 | TRAX | Refill I-001 Start here: the current prompt, a sample track and a way to check your own: signed off with no ready lug, the planner writes the next lugs | autopilot | proposed | 2/1 | I-001 |
| 17 | B-101 | TRAX | Add a favicon to your web pages (kit rule 15) | autopilot | proposed | 3/2 | I-001 |
| 18 | B-108 | TRAX | Drop the junk 'Add a scout for:' lugs | autopilot | proposed | 3/2 | I-001 |
| 19 | B-025 | TRAX | Validator --json output: one machine-readable result per problem with rule id, line and message | autopilot | proposed | 3/1 | - |
| 20 | B-016 | TRAX | MCP server serves the format itself: get_spec, get_prompt and track_open_items tools | autopilot | proposed | 4/2 | - |
| 21 | B-027 | TRAX | README: replace 'Coming Soon — MCP Integration' with real setup steps that a test follows | autopilot | proposed | 4/2 | - |
| 22 | B-091 | TRAX | Check 1 lug stuck in checking: B-089 | autopilot | proposed | 3/1 | I-004 |
| 23 | B-117 | TRAX | Unstick I-004 Keep tracks healthy and current: no lug has moved in 5 days | autopilot | proposed | 3/1 | I-004 |
| 24 | B-026 | TRAX | MCP save_track tool: a model hands over points and gets back a validated, correctly named Track file | autopilot | proposed | 5/3 | - |
| 25 | B-033 | TRAX | Refill I-004 Keep tracks healthy and current: signed off with no ready lug, the planner writes the next lugs | autopilot | proposed | 2/1 | I-004 |
| 26 | B-034 | TRAX | Add a keep section to I-001 Start here: the current prompt, a sample track and a way to check your own: what must stay true, how it is checked, how often | owner | proposed | 3/1 | I-001 |
| 27 | B-018 | TRAX | Owner decision: the shape of the claude.ai connector (hosted remote MCP or local only), and whether the keepalive and db-schema leftovers stay | owner | proposed | 4/1 | - |
| 28 | B-035 | TRAX | Add a keep section to I-004 Keep tracks healthy and current: what must stay true, how it is checked, how often | owner | proposed | 3/1 | I-004 |
| 29 | B-094 | TRAX | Make the baseline promise main pass again | owner | blocked | 3/2 | I-001 |
| 30 | B-111 | TRAX | Make the baseline promise kit pass again | owner | blocked | 3/2 | I-001 |
| 31 | B-113 | TRAX | Make the baseline promise kit pass again | owner | blocked | 3/2 | I-001 |
| 32 | B-114 | TRAX | Make the baseline promise kit_files pass again | owner | blocked | 3/2 | I-001 |
| 33 | B-098 | TRAX | Land the untracked no-secret-shapes-in-tree scout so the main checkout is clean and the secret scan actually runs | owner | blocked | 4/1 | I-004 |
| 34 | B-009 | TRAX | Triage the uncommitted file in the main checkout that has been open since 2026-11-11 | owner | blocked | 3/1 | I-004 |
| 35 | B-020 | TRAX | Scout worktree-no-uncommitted broke: git status shows no changed or untracked files | owner | blocked | 3/2 | I-004 |

## Recently done

- TRAX B-115 Env Template Says Where Keys Live (2026-12-11)
- TRAX B-122 MCP second slice: a get_prompt tool that returns the latest prompt text (the row marked latest in prompts/README.md, today v4.0.0) and a list_samples tool that names the sample tracks, both driven ove (2026-12-11)
- TRAX B-119 Bare pytest leaves no litter: add repo pytest config so a plain pytest run writes no __pycache__ or .pytest_cache, remove the tests/__pycache__ that came back, and make the suite green again (2026-12-11)
- TRAX B-120 MCP server path safety: read_track and validate_track refuse anything that is not a regular .jsonl file under a size cap, with tests/mcp_safety.sh proving a non-track file (for example .env.template o (2026-12-11)
- TRAX B-121 README tells the truth about MCP: replace the 'Coming Soon — MCP Integration' section with how to run the shipped tools/mcp_server.py (the command, the two tools, a client config snippet), and extend (2026-12-11)
- TRAX B-112 Make scout claude-harness-tree-present pass again (2026-12-10)
- TRAX B-096 Validator tells a newcomer how to fix each problem: every failure line from tools/validate_track.py carries the rule id and a one-line 'fix:' hint, proven over every broken fixture (2026-12-05)
- TRAX B-099 No cache litter: running the suite and pytest leaves no __pycache__ or .pytest_cache anywhere in the tree; add tests/no_litter.sh, remove the existing tests/__pycache__, wire into the runner (2026-12-05)
- TRAX B-097 Settings allow-list test: tests/settings_allowlist.sh parses .claude/settings.json and fails if any allow entry mentions git push or a scripts/ path, or if the force-push deny entries are missing; wir (2026-12-05)
- TRAX B-100 First MCP slice: a stdlib-only stdio server (tools/mcp_server.py) exposing validate_track and read_track over JSON-RPC, with a test that drives initialize, tools/list and one tools/call against a samp (2026-12-05)
