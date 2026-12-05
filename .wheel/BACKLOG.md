# Lugs

Force-ranked, one unique rank per open lug. Generated from .wheel/backlog.jsonl by backlog.py render; do not edit by hand. The roadmap (goal, initiative, lugs, history) is in .wheel/ROADMAP.md.

| rank | id | area | title | kind | status | value/effort | initiative |
|---:|---|---|---|---|---|---|---|
| 1 | B-015 | TRAX | Tracks MCP server (stdio, Python stdlib only) with a validate_track tool | autopilot | proposed | 5/3 | - |
| 2 | B-018 | TRAX | Owner decision: the shape of the claude.ai connector (hosted remote MCP or local only), and whether the keepalive and db-schema leftovers stay | owner | proposed | 4/1 | - |
| 3 | B-026 | TRAX | MCP save_track tool: a model hands over points and gets back a validated, correctly named Track file | autopilot | proposed | 5/3 | - |
| 4 | B-089 | TRAX | Remove stale and push pre-approvals from .claude/settings.json allow list | autopilot | checking | 2/1 | I-004 |
| 5 | B-082 | TRAX | README Start here names the latest prompt: link prompts/v4.0.0.md (latest, provisional), the variants table and the v4 sample | autopilot | ready | 4/1 | I-001 |
| 6 | B-098 | TRAX | Land the untracked no-secret-shapes-in-tree scout so the main checkout is clean and the secret scan actually runs | owner | blocked | 4/1 | I-004 |
| 7 | B-095 | TRAX | Prompt library test: every row of the variants table in prompts/README.md names a prompt file that exists and a sample that validates, exactly one row is marked latest, and it is v4.0.0; wired into th | autopilot | checking | 4/2 | I-001 |
| 8 | B-097 | TRAX | Settings allow-list test: tests/settings_allowlist.sh parses .claude/settings.json and fails if any allow entry mentions git push or a scripts/ path, or if the force-push deny entries are missing; wir | autopilot | checking | 4/2 | I-004 |
| 9 | B-100 | TRAX | First MCP slice: a stdlib-only stdio server (tools/mcp_server.py) exposing validate_track and read_track over JSON-RPC, with a test that drives initialize, tools/list and one tools/call against a samp | autopilot | checking | 5/4 | I-001 |
| 10 | B-025 | TRAX | Validator --json output: one machine-readable result per problem with rule id, line and message | autopilot | proposed | 3/1 | - |
| 11 | B-016 | TRAX | MCP server serves the format itself: get_spec, get_prompt and track_open_items tools | autopilot | proposed | 4/2 | - |
| 12 | B-027 | TRAX | README: replace 'Coming Soon — MCP Integration' with real setup steps that a test follows | autopilot | proposed | 4/2 | - |
| 13 | B-091 | TRAX | Check 1 lug stuck in checking: B-089 | autopilot | proposed | 3/1 | I-004 |
| 14 | B-092 | TRAX | Unstick I-001 Start here: the current prompt, a sample track and a way to check your own: no lug has moved in 5 days | autopilot | proposed | 3/1 | I-001 |
| 15 | B-109 | TRAX | Design Review Need Judged From Our Pages | autopilot | ready | 3/1 | I-001 |
| 16 | B-036 | TRAX | Add a scout for: security tests | autopilot | proposed | 3/2 | - |
| 17 | B-037 | TRAX | Add a scout for: last session | autopilot | proposed | 3/2 | - |
| 18 | B-038 | TRAX | Add a scout for: back free give goal | autopilot | proposed | 3/2 | - |
| 19 | B-039 | TRAX | Add a scout for: bash tool | autopilot | proposed | 3/2 | - |
| 20 | B-040 | TRAX | Add a scout for: tests tool | autopilot | proposed | 3/2 | - |
| 21 | B-041 | TRAX | Add a scout for: accepted attempts beyond blocked | autopilot | proposed | 3/2 | - |
| 22 | B-042 | TRAX | Add a scout for: advisor available best model | autopilot | proposed | 3/2 | - |
| 23 | B-043 | TRAX | Add a scout for: database shared | autopilot | proposed | 3/2 | - |
| 24 | B-044 | TRAX | Add a scout for: owner production worktree | autopilot | proposed | 3/2 | - |
| 25 | B-045 | TRAX | Add a scout for: anyone conversation model neutral | autopilot | proposed | 3/2 | - |
| 26 | B-046 | TRAX | Add a scout for: claude connector | autopilot | proposed | 3/2 | - |
| 27 | B-047 | TRAX | Add a scout for: each session | autopilot | proposed | 3/2 | - |
| 28 | B-048 | TRAX | Add a scout for: fewer lugs many over | autopilot | proposed | 3/2 | - |
| 29 | B-049 | TRAX | Add a scout for: check test | autopilot | proposed | 3/2 | - |
| 30 | B-050 | TRAX | Add a scout for: last track | autopilot | proposed | 3/2 | - |
| 31 | B-051 | TRAX | Add a scout for: owner without | autopilot | proposed | 3/2 | - |
| 32 | B-052 | TRAX | Add a scout for: harness lessons seen | autopilot | proposed | 3/2 | - |
| 33 | B-053 | TRAX | Add a scout for: prompt track | autopilot | proposed | 3/2 | - |
| 34 | B-054 | TRAX | Add a scout for: automatic collection coming listed | autopilot | proposed | 3/2 | - |
| 35 | B-055 | TRAX | Add a scout for: spec validator | autopilot | proposed | 3/2 | - |
| 36 | B-056 | TRAX | Add a scout for: against counts dropped lugs | autopilot | proposed | 3/2 | - |
| 37 | B-057 | TRAX | Add a scout for: agents claude | autopilot | proposed | 3/2 | - |
| 38 | B-058 | TRAX | Add a scout for: finished goal initiatives lugs | autopilot | proposed | 3/2 | - |
| 39 | B-059 | TRAX | Add a scout for: tool wheel | autopilot | proposed | 3/2 | - |
| 40 | B-060 | TRAX | Add a scout for: lugs open recent | autopilot | proposed | 3/2 | - |
| 41 | B-061 | TRAX | Add a scout for: next owner work | autopilot | proposed | 3/2 | - |
| 42 | B-062 | TRAX | Add a scout for: bugfix critical ingestion readiness | autopilot | proposed | 3/2 | - |
| 43 | B-063 | TRAX | Add a scout for: harness lugs | autopilot | proposed | 3/2 | - |
| 44 | B-064 | TRAX | Add a scout for: checker wake | autopilot | proposed | 3/2 | - |
| 45 | B-065 | TRAX | Add a scout for: closed wheel | autopilot | proposed | 3/2 | - |
| 46 | B-066 | TRAX | Add a scout for: lugs owner | autopilot | proposed | 3/2 | - |
| 47 | B-067 | TRAX | Add a scout for: checker separate | autopilot | proposed | 3/2 | - |
| 48 | B-068 | TRAX | Add a scout for: goal product | autopilot | proposed | 3/2 | - |
| 49 | B-069 | TRAX | Add a scout for: last shift since wakes | autopilot | proposed | 3/2 | - |
| 50 | B-070 | TRAX | Add a scout for: matches track | autopilot | proposed | 3/2 | - |
| 51 | B-071 | TRAX | Add a scout for: files local | autopilot | proposed | 3/2 | - |
| 52 | B-072 | TRAX | Add a scout for: already exists repeat | autopilot | proposed | 3/2 | - |
| 53 | B-073 | TRAX | Add a scout for: needs viewer | autopilot | proposed | 3/2 | - |
| 54 | B-074 | TRAX | Add a scout for: goal ourselves | autopilot | proposed | 3/2 | - |
| 55 | B-075 | TRAX | Add a scout for: drop repo | autopilot | proposed | 3/2 | - |
| 56 | B-076 | TRAX | Add a scout for: blocked needs owner tokens | autopilot | proposed | 3/2 | - |
| 57 | B-077 | TRAX | Add a scout for: commands repo | autopilot | proposed | 3/2 | - |
| 58 | B-078 | TRAX | Add a scout for: check checker | autopilot | proposed | 3/2 | - |
| 59 | B-079 | TRAX | Add a scout for: critical deterministic over paths | autopilot | proposed | 3/2 | - |
| 60 | B-080 | TRAX | Add a scout for: backlog jsonl wheel | autopilot | proposed | 3/2 | - |
| 61 | B-081 | TRAX | Add a scout for: autopilot check initiative | autopilot | proposed | 3/2 | - |
| 62 | B-086 | TRAX | Add a scout for: glob tool | autopilot | proposed | 3/2 | - |
| 63 | B-087 | TRAX | Add a scout for: claude connector hosted | autopilot | proposed | 3/2 | - |
| 64 | B-088 | TRAX | Add a scout for: autopilot claude | autopilot | proposed | 3/2 | - |
| 65 | B-093 | TRAX | Your tests/readme_start.sh calls itself forever: fix before it lands | autopilot | proposed | 3/2 | I-001 |
| 66 | B-094 | TRAX | Make the baseline promise main pass again | autopilot | ready | 3/2 | I-001 |
| 67 | B-099 | TRAX | No cache litter: running the suite and pytest leaves no __pycache__ or .pytest_cache anywhere in the tree; add tests/no_litter.sh, remove the existing tests/__pycache__, wire into the runner | autopilot | ready | 3/2 | I-004 |
| 68 | B-101 | TRAX | Add a favicon to your web pages (kit rule 15) | autopilot | proposed | 3/2 | I-001 |
| 69 | B-102 | TRAX | Add a scout for: commands name | autopilot | proposed | 3/2 | - |
| 70 | B-103 | TRAX | Add a scout for: build worktree | autopilot | proposed | 3/2 | - |
| 71 | B-104 | TRAX | Add a scout for: autopilot lugs | autopilot | proposed | 3/2 | - |
| 72 | B-105 | TRAX | Add a scout for: check each repo | autopilot | proposed | 3/2 | - |
| 73 | B-106 | TRAX | Add a scout for: accounts anything cannot dashboards | autopilot | proposed | 3/2 | - |
| 74 | B-107 | TRAX | Add a scout for: command project test | autopilot | proposed | 3/2 | - |
| 75 | B-108 | TRAX | Drop the junk 'Add a scout for:' lugs | autopilot | proposed | 3/2 | I-001 |
| 76 | B-033 | TRAX | Refill I-004 Keep tracks healthy and current: signed off with no ready lug, the planner writes the next lugs | autopilot | proposed | 2/1 | I-004 |
| 77 | B-030 | TRAX | Close I-002 The format holds: spec, validator and viewer agree: every lug is done, so its done-when may be met | autopilot | proposed | 2/1 | I-002 |
| 78 | B-031 | TRAX | Close I-003 The wheel's own sessions pick up from their last track: every lug is done, so its done-when may be met | autopilot | proposed | 2/1 | I-003 |
| 79 | B-032 | TRAX | Refill I-001 Start here: the current prompt, a sample track and a way to check your own: signed off with no ready lug, the planner writes the next lugs | autopilot | proposed | 2/1 | I-001 |
| 80 | B-035 | TRAX | Add a keep section to I-004 Keep tracks healthy and current: what must stay true, how it is checked, how often | owner | proposed | 3/1 | I-004 |
| 81 | B-034 | TRAX | Add a keep section to I-001 Start here: the current prompt, a sample track and a way to check your own: what must stay true, how it is checked, how often | owner | proposed | 3/1 | I-001 |
| 82 | B-009 | TRAX | Triage the uncommitted file in the main checkout that has been open since 2026-11-11 | owner | blocked | 3/1 | I-004 |
| 83 | B-020 | TRAX | Scout worktree-no-uncommitted broke: git status shows no changed or untracked files | owner | blocked | 3/2 | I-004 |
| 84 | B-019 | TRAX | Remove the GitNexus block (<!-- gitnexus:start --> to <!-- gitnexus:end -->) from CLAUDE.md and AGENTS.md | autopilot | blocked | 3/2 | I-001 |
| 85 | B-096 | TRAX | Validator tells a newcomer how to fix each problem: every failure line from tools/validate_track.py carries the rule id and a one-line 'fix:' hint, proven over every broken fixture | autopilot | ready | 3/3 | I-001 |
| 86 | B-021 | TRAX | Land ac69187 on main: untrack and gitignore scout status.json files | autopilot | blocked | 2/2 | I-004 |

## Recently done

- TRAX B-090 Make scout worktree-no-uncommitted pass again (2026-11-29)
- TRAX B-085 serve.py safety test: binds to loopback only and refuses paths outside the repo; fix serve.py if the test finds a gap (2026-11-29)
- TRAX B-083 Start-here walkthrough test: every relative link in README.md and prompts/README.md resolves and the Start here commands run, wired into the runner (2026-11-29)
- TRAX B-084 Add CI: a GitHub Actions workflow that runs tests/run_all.sh on every push and pull request, with a test that the workflow calls the runner (2026-11-29)
- TRAX B-029 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files (2026-11-20)
- TRAX B-028 Make the worktree-no-uncommitted scout ignore the wheel's own lug store files (.wheel/backlog.jsonl, .wheel/BACKLOG.md, .wheel/ROADMAP.md) and add tests/scout_lugstore.sh proving it: in a throwaway clone of HEAD (as tests/clean_clone.sh does), the scout passes when only .wheel/backlog.jsonl is modified and fails when any other file is modified or untracked; wire the test into tests/run_all.sh (2026-11-20)
- TRAX B-024 Clean-clone test: the full suite passes from a fresh clone with no ignored or local files (2026-11-19)
- TRAX B-023 Repo hygiene test: scout status files ignored and untracked, no GitNexus block, wired into the runner (2026-11-19)
- TRAX B-022 Have the overwatch run tests/run_all.sh so the test line stops reading 'none' (2026-11-19)
- TRAX B-017 Stop scout runs from dirtying the tree: untrack and gitignore .wheel/scouts/*/status.json (2026-11-15)
