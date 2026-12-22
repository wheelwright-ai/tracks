# Roadmap

Goal, then the initiatives that serve it, then their lugs, then what is finished. Generated from .wheel/backlog.jsonl by backlog.py roadmap; do not edit by hand. Progress counts done lugs against lugs not dropped.

## Goal 1: The product

A portable, model-neutral record of an AI conversation that anyone can use.

### I-001 Start here: the current prompt, a sample track and a way to check your own

*12 of 15 lugs done (11 dropped, not counted) · active · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** Someone new opens the Tracks README, copies the current recommended prompt, sees a sample track, and checks their own track file in a few steps.
- **Why now:** Anyone can use it is the product goal, but the lab's v4.0.0 prompt written on 10-28 is still not in the library and there is no single place to start.
- **In scope:** A start section at the top of the README with the recommended prompt, a sample track and how to validate a file; v4.0.0 published as the library's current variant with its sample.
- **Not in scope:** The claude.ai connector, a hosted service, or new prompt research.
- **Done when:** The README opens with the start section; the prompt file matches the lab's v4.0.0 text and the variants table lists it as latest (provisional until the lab's bench names a winner); validate_track.py passes on every sample track, including the new one.
- **Measure:** no measure

| rank | lug | kind | status |
|---:|---|---|---|
| 2 | B-082 README Start here names the latest prompt: link prompts/v4.0.0.md (latest, provisional), the variants table and the v4 sample | autopilot | ready |
| 12 | B-034 Add a keep section to I-001 Start here: the current prompt, a sample track and a way to check your own: what must stay true, how it is checked, how often | you | proposed |
| 15 | B-094 Make the baseline promise main pass again | you | blocked |
- Done: B-001 Start here: one page with the recommended prompt, a sample track and how to check your own file, 2026-11-09 (wake-f95d17/checker)
- Done: B-002 Publish v4.0.0 to the library as the latest prompt, marked provisional until track-prompt-lab's bench names a winner, 2026-11-09 (wake-f95d17/checker)
- Done: B-083 Start-here walkthrough test: every relative link in README.md and prompts/README.md resolves and the Start here commands run, wired into the runner, 2026-11-29 (wake-5273c9/checker)
- Done: B-090 Make scout worktree-no-uncommitted pass again, 2026-11-29 (wake-5273c9/checker)
- Done: B-095 Prompt library test: every row of the variants table in prompts/README.md names a prompt file that exists and a sample that validates, exactly one row is marked latest, and it is v4.0.0; wired into th, 2026-12-05 (wake-0e80a1/checker)
- Done: B-100 First MCP slice: a stdlib-only stdio server (tools/mcp_server.py) exposing validate_track and read_track over JSON-RPC, with a test that drives initialize, tools/list and one tools/call against a samp, 2026-12-05 (wake-0e80a1/checker)
- Done: B-109 Design Review Need Judged From Our Pages, 2026-12-05 (wake-0e80a1/checker)
- Done: B-096 Validator tells a newcomer how to fix each problem: every failure line from tools/validate_track.py carries the rule id and a one-line 'fix:' hint, proven over every broken fixture, 2026-12-05 (wake-cb3452/checker)
- Done: B-112 Make scout claude-harness-tree-present pass again, 2026-12-10 (verifier (tools/verify.py))
- Done: B-121 README tells the truth about MCP: replace the 'Coming Soon — MCP Integration' section with how to run the shipped tools/mcp_server.py (the command, the two tools, a client config snippet), and extend, 2026-12-11 (wake-482958/checker)
- Done: B-122 MCP second slice: a get_prompt tool that returns the latest prompt text (the row marked latest in prompts/README.md, today v4.0.0) and a list_samples tool that names the sample tracks, both driven ove, 2026-12-11 (wake-482958/checker)
- Done: B-115 Env Template Says Where Keys Live, 2026-12-11 (wake-dd3c35/checker)
- Dropped: B-019 Remove the GitNexus block (<!-- gitnexus:start --> to <!-- gitnexus:end -->) from CLAUDE.md and AGENTS.md, 2026-12-22 (hub:backlog-review)
- Dropped: B-093 Your tests/readme_start.sh calls itself forever: fix before it lands, 2026-12-22 (hub:backlog-review)
- Dropped: B-116 Make the baseline promise kit_files pass again, 2026-12-22 (hub:backlog-review)
- Dropped: B-125 Make the baseline promise kit pass again, 2026-12-22 (hub:backlog-review)
- Dropped: B-032 Refill I-001 Start here: the current prompt, a sample track and a way to check your own: signed off with no ready lug, the planner writes the next lugs, 2026-12-22 (owner:4f09ae)
- Dropped: B-092 Unstick I-001 Start here: the current prompt, a sample track and a way to check your own: no lug has moved in 5 days, 2026-12-22 (owner:4f09ae)
- Dropped: B-114 Make the baseline promise kit_files pass again, 2026-12-22 (owner:4f09ae)
- Dropped: B-111 Make the baseline promise kit pass again, 2026-12-22 (owner:4f09ae)
- Dropped: B-113 Make the baseline promise kit pass again, 2026-12-22 (owner:4f09ae)
- Dropped: B-118 Make the baseline promise kit pass again, 2026-12-22 (owner:4f09ae)
- Dropped: B-108 Drop the junk 'Add a scout for:' lugs, 2026-12-22 (owner:4f09ae)

### I-002 The format holds: spec, validator and viewer agree

*2 of 3 lugs done · active · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** Every rule in the format spec is checked by the validator, a broken file fails with the rule named, and any valid track opens in the viewer as a static page with no server.
- **Why now:** A portable record is only portable if the spec and the tools agree; today the viewer needs serve.py and no test ties spec rules to validator checks.
- **In scope:** A test mapping each spec rule to a validator check; a broken fixture per rule; the viewer opening a dropped track file as a static page.
- **Not in scope:** Changing the format itself, editing tracks in the viewer, or hosting the viewer.
- **Done when:** A test maps each spec rule to a validator check, all samples pass and a broken fixture fails with its rule named; a browser test drops a sample track on the static viewer and sees its turns, decisions and open items with no server running.
- **Measure:** no measure

| rank | lug | kind | status |
|---:|---|---|---|
| 5 | B-030 Close I-002 The format holds: spec, validator and viewer agree: every lug is done, so its done-when may be met | autopilot | proposed |
- Done: B-004 The viewer opens any track file dropped on it, as a static page, 2026-11-08 (wake-4e0064/checker)
- Done: B-003 Format spec and validator agree: every rule in the spec is checked, every sample passes, 2026-11-09 (wake-f95d17/checker)

### I-004 Keep tracks healthy and current

*19 of 25 lugs done (6 dropped, not counted) · active · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** The project's own checks are trustworthy: tests and CI pass on a clean clone, known security gaps are closed, old uncommitted work is landed or retired, and its tooling follows the wheel's standing directives.
- **Why now:** The advisors' first sweep found broken CI, failing tests, security gaps and stale work that make every other result harder to trust.
- **In scope:** The Spotter's proposed fixes for this project from its first round, approved by the owner: CI, tests, security fixes, stale files, and the bun directive.
- **Not in scope:** New features, redesigns, and anything that changes production data or deploys without the owner.
- **Done when:** Every lug in this initiative is done: CI or the project's tests pass on a clean checkout, the named security fixes have tests, and no file named in the findings stays uncommitted for more than a day.
- **Measure:** no measure

| rank | lug | kind | status |
|---:|---|---|---|
| 1 | B-089 Remove stale and push pre-approvals from .claude/settings.json allow list | autopilot | checking |
| 3 | B-135 Run-all test passes with cache folders already in the tree (tests/no_litter.sh) | autopilot | checking (claimed by owner:4f09ae) |
| 4 | B-110 Commit the no-secret-shapes-in-tree scout with its regex rewritten in character classes so the F-004 pre-commit gate accepts it without an allowlist entry, plus a test that it still catches every key | autopilot | ready |
| 7 | B-101 Add a favicon to your web pages (kit rule 15) | autopilot | ready |
| 10 | B-091 Check 1 lug stuck in checking: B-089 | autopilot | proposed |
| 14 | B-035 Add a keep section to I-004 Keep tracks healthy and current: what must stay true, how it is checked, how often | you | proposed |
- Done: B-007 Add a small validator test run that checks every sample against the spec, 2026-11-09 (wake-f95d17/checker)
- Done: B-010 Decide the fate of .claude/.deploy-quarantine/hooks (9 hook files, not gitignored), 2026-11-12 (wake-3e8b53/checker)
- Done: B-008 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files, 2026-11-12 (wake-3e8b53/checker)
- Done: B-012 Add one runner that executes every tests/ check and exits non-zero on any failure, 2026-11-12 (wake-3e8b53/checker)
- Done: B-011 Replace the red tests/critical_paths.sh stub with real deterministic tests over the viewer, track validator an, 2026-11-12 (wake-3e8b53/checker)
- Done: B-013 Scout critical-paths-stays-red-until-real broke: the stub still exits 1 and says it is not implemented, 2026-11-13 (wake-2e6a57/checker)
- Done: B-014 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files, 2026-11-13 (wake-2e6a57/checker)
- Done: B-017 Stop scout runs from dirtying the tree: untrack and gitignore .wheel/scouts/*/status.json, 2026-11-15 (wake-45c344/checker)
- Done: B-022 Have the overwatch run tests/run_all.sh so the test line stops reading 'none', 2026-11-19 (wake-d21e80/checker)
- Done: B-023 Repo hygiene test: scout status files ignored and untracked, no GitNexus block, wired into the runner, 2026-11-19 (wake-9047ae/checker)
- Done: B-024 Clean-clone test: the full suite passes from a fresh clone with no ignored or local files, 2026-11-19 (wake-9047ae/checker)
- Done: B-028 Make the worktree-no-uncommitted scout ignore the wheel's own lug store files (.wheel/backlog.jsonl, .wheel/BACKLOG.md, .wheel/ROADMAP.md) and add tests/scout_lugstore.sh proving it: in a throwaway clone of HEAD (as tests/clean_clone.sh does), the scout passes when only .wheel/backlog.jsonl is modified and fails when any other file is modified or untracked; wire the test into tests/run_all.sh, 2026-11-20 (wake-5627d9/checker)
- Done: B-029 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files, 2026-11-20 (wake-56a0e9/checker)
- Done: B-084 Add CI: a GitHub Actions workflow that runs tests/run_all.sh on every push and pull request, with a test that the workflow calls the runner, 2026-11-29 (wake-5273c9/checker)
- Done: B-085 serve.py safety test: binds to loopback only and refuses paths outside the repo; fix serve.py if the test finds a gap, 2026-11-29 (wake-5273c9/checker)
- Done: B-097 Settings allow-list test: tests/settings_allowlist.sh parses .claude/settings.json and fails if any allow entry mentions git push or a scripts/ path, or if the force-push deny entries are missing; wir, 2026-12-05 (wake-0e80a1/checker)
- Done: B-099 No cache litter: running the suite and pytest leaves no __pycache__ or .pytest_cache anywhere in the tree; add tests/no_litter.sh, remove the existing tests/__pycache__, wire into the runner, 2026-12-05 (wake-cb3452/checker)
- Done: B-119 Bare pytest leaves no litter: add repo pytest config so a plain pytest run writes no __pycache__ or .pytest_cache, remove the tests/__pycache__ that came back, and make the suite green again, 2026-12-11 (wake-482958/checker)
- Done: B-120 MCP server path safety: read_track and validate_track refuse anything that is not a regular .jsonl file under a size cap, with tests/mcp_safety.sh proving a non-track file (for example .env.template o, 2026-12-11 (wake-482958/checker)
- Dropped: B-021 Land ac69187 on main: untrack and gitignore scout status.json files, 2026-12-22 (hub:backlog-review)
- Dropped: B-098 Land the untracked no-secret-shapes-in-tree scout so the main checkout is clean and the secret scan actually runs, 2026-12-22 (owner:4f09ae)
- Dropped: B-033 Refill I-004 Keep tracks healthy and current: signed off with no ready lug, the planner writes the next lugs, 2026-12-22 (owner:4f09ae)
- Dropped: B-117 Unstick I-004 Keep tracks healthy and current: no lug has moved in 5 days, 2026-12-22 (owner:4f09ae)
- Dropped: B-009 Triage the uncommitted file in the main checkout that has been open since 2026-11-11, 2026-12-22 (owner:4f09ae)
- Dropped: B-020 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files, 2026-12-22 (owner:4f09ae)

### I-005 Any model can save and check a track

*0 of 1 lug done · proposed · owner sign-off: pending*

- **Outcome:** A model connected to Tracks reads the format, checks a track and, if the owner agrees, saves one, without copy and paste.
- **Why now:** The stdio server can only check and read; these lugs sit outside every signed initiative's scope.
- **In scope:** get_spec and track_open_items tools; validator --json; a save_track tool; the owner's connector decision.
- **Not in scope:** A hosted service and new prompt research.
- **Done when:** Each linked lug is done or dropped with a reason, and bash tests/run_all.sh exits 0.
- **Measure:** no measure

| rank | lug | kind | status |
|---:|---|---|---|
| 9 | B-016 MCP server serves the format itself: get_spec and track_open_items tools | autopilot | proposed |

### I-006 Any model can save and check a track

*0 of 0 lugs done · proposed, closed 2026-12-22 · owner sign-off: pending*

- **Outcome:** A model connected to Tracks reads the format, checks a track and, if the owner agrees, saves one, without copy and paste.
- **Why now:** The stdio server can only check and read; these lugs sit outside every signed initiative's scope.
- **In scope:** get_spec and track_open_items tools; validator --json; a save_track tool; the owner's connector decision.
- **Not in scope:** A hosted service and new prompt research.
- **Done when:** Each linked lug is done or dropped with a reason, and bash tests/run_all.sh exits 0.
- **Measure:** no measure (no meter: Duplicate, nothing shipped.)

No lugs yet.

## Goal 2: Use it ourselves

The wheel's own sessions and wake-ups run on Tracks.

### I-003 The wheel's own sessions pick up from their last track

*2 of 3 lugs done · active · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** A new session in a wheel project opens with the last session's open items and decisions from its track, and ideas stranded in old tracks are listed as lug candidates.
- **Why now:** Using Tracks ourselves is the proof it is worth using; the wheel's wake-ups still read other records, and old tracks hold ideas no one picked up.
- **In scope:** A session-start step that prints the last track's open items and decisions; a read-only script that lists open ideas in old tracks with their track and line.
- **Not in scope:** Writing lugs automatically, changing the hub's wake-up beyond reading the last track, or other people's projects.
- **Done when:** In a test project a session start prints the last track's open items and decisions, covered by a fixture test; a script over sample tracks lists open ideas with their track and line and writes nothing.
- **Measure:** no measure

| rank | lug | kind | status |
|---:|---|---|---|
| 6 | B-031 Close I-003 The wheel's own sessions pick up from their last track: every lug is done, so its done-when may be met | autopilot | proposed |
- Done: B-005 A new session in a project opens from the last session's track, 2026-11-09 (wake-f95d17/checker)
- Done: B-006 Find stranded ideas in old tracks and offer them as backlog candidates, 2026-11-09 (wake-8f6ad2/checker)

## Goal 3: Make it the best

Measure prompt variants across models and keep the winner.

No initiative yet.

## Goal 4: Distribute

Define and prove the claude.ai connector.

No initiative yet.

## Lugs not yet in an initiative

| rank | lug | kind | status | goal |
|---:|---|---|---|---|
| 8 | B-025 Validator --json output: one machine-readable result per problem with rule id, line and message | autopilot | proposed | - |
| 11 | B-026 MCP save_track tool: a model hands over points and gets back a validated, correctly named Track file | autopilot | proposed | - |
| 13 | B-018 Owner decision: the shape of the claude.ai connector (hosted remote MCP or local only), and whether the keepalive and db-schema leftovers stay | owner | proposed | - |

## Completed history

- 2026-12-22 · B-134 Clear time savings get built, not put to the owner · dropped by owner:4f09ae (Kirby idea about the wheel harness, not tracks work (rule 13); told kirby in reply to m-20261212T153421Z-a7426e.)
- 2026-12-22 · B-132 Roll out kit 104 gradually, first to one project · dropped by owner:4f09ae (Kirby idea about the wheel harness, not tracks work (rule 13); told kirby in reply to m-20261212T153421Z-a7426e.)
- 2026-12-22 · B-133 Shorter landing tests, full run once a day · dropped by owner:4f09ae (Kirby idea about the wheel harness, not tracks work (rule 13); told kirby in reply to m-20261212T153421Z-a7426e.)
- 2026-12-22 · B-131 Reply style with fixed labels and length limits · dropped by owner:4f09ae (Kirby idea about the wheel harness, not tracks work (rule 13); told kirby in reply to m-20261212T153421Z-a7426e.)
- 2026-12-22 · B-130 Weekly release ask names only what needs the owner · dropped by owner:4f09ae (Kirby idea about the wheel harness, not tracks work (rule 13); told kirby in reply to m-20261212T153421Z-a7426e.)
- 2026-12-22 · B-020 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files · dropped by owner:4f09ae (Duplicate of B-094: the only thing uncommitted in main is the untracked scout folder that B-094 asks the owner about.)
- 2026-12-22 · B-124 Red check scout:worktree-no-uncommitted: failed: c1: 1 line(s), more than 0 · dropped by owner:4f09ae (Duplicate of B-094: the only thing uncommitted in main is the untracked scout folder that B-094 asks the owner about.)
- 2026-12-22 · B-009 Triage the uncommitted file in the main checkout that has been open since 2026-11-11 · dropped by owner:4f09ae (Duplicate of B-094: the only thing uncommitted in main is the untracked scout folder that B-094 asks the owner about.)
- 2026-12-22 · B-027 README: replace 'Coming Soon — MCP Integration' with real setup steps that a test follows · dropped by owner:4f09ae (Done by B-100: README has the MCP server section with setup steps; no 'Coming Soon' text remains.)
- 2026-12-22 · B-015 Tracks MCP server (stdio, Python stdlib only) with a validate_track tool · dropped by owner:4f09ae (Done by B-100: tools/mcp_server.py has validate_track, proven by tests/mcp_server.sh.)
- 2026-12-22 · B-108 Drop the junk 'Add a scout for:' lugs · dropped by owner:4f09ae (Stale: no open 'Add a scout for:' junk lug remains.)
- 2026-12-22 · B-118 Make the baseline promise kit pass again · dropped by owner:4f09ae (Overtaken: the v105 approval ask is stale, the kit is v119 and baseline:kit is not red.)
- 2026-12-22 · B-111 Make the baseline promise kit pass again · dropped by owner:4f09ae (Overtaken: the v105 approval ask is stale, the kit is v119 and baseline:kit is not red.)
- 2026-12-22 · B-113 Make the baseline promise kit pass again · dropped by owner:4f09ae (Overtaken: the v105 approval ask is stale, the kit is v119 and baseline:kit is not red.)
- 2026-12-22 · B-114 Make the baseline promise kit_files pass again · dropped by owner:4f09ae (Cleared: watchman run --only baseline:kit_files shows no red for kit_files on 2026-12-21; nothing left to build.)
- 2026-12-22 · B-092 Unstick I-001 Start here: the current prompt, a sample track and a way to check your own: no lug has moved in 5 days · dropped by owner:4f09ae (The watchman finding it was filed for no longer holds (watchman.py cleared exits 0, 2026-12-21).)
- 2026-12-22 · B-117 Unstick I-004 Keep tracks healthy and current: no lug has moved in 5 days · dropped by owner:4f09ae (The watchman finding it was filed for no longer holds (watchman.py cleared exits 0, 2026-12-21).)
- 2026-12-22 · B-032 Refill I-001 Start here: the current prompt, a sample track and a way to check your own: signed off with no ready lug, the planner writes the next lugs · dropped by owner:4f09ae (The watchman finding it was filed for no longer holds (watchman.py cleared exits 0, 2026-12-21).)
- 2026-12-22 · B-033 Refill I-004 Keep tracks healthy and current: signed off with no ready lug, the planner writes the next lugs · dropped by owner:4f09ae (The watchman finding it was filed for no longer holds (watchman.py cleared exits 0, 2026-12-21).)
- 2026-12-22 · B-098 Land the untracked no-secret-shapes-in-tree scout so the main checkout is clean and the secret scan actually runs · dropped by owner:4f09ae (Superseded by B-110, which commits the same scout with the regex rewritten so no allowlist entry is needed from the owner.)
- 2026-12-22 · B-127 Red check baseline:kit_files: failed: 8 installed kit file(s) differ from the kit's, first: P-019: backlog.py differs from the kit's. · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: stale: kit 119 (the hub's current) is installed per .wheel/kit.json and commit 'Wheel: kit 119'; watchman check not rerun)
- 2026-12-22 · B-128 Red check baseline:main: failed: 3 harness file(s) have sat uncommitted in main over a day, first: .wheel/backlog.jsonl. · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: duplicate: same baseline:main check as B-094)
- 2026-12-22 · B-129 Red check scout:worktree-no-uncommitted: failed: c1: 1 line(s), more than 0 · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: duplicate: same title and scout:worktree-no-uncommitted check as B-124)
- 2026-12-22 · B-123 Red check baseline:main: failed: 2 harness file(s) have sat uncommitted in main over a day, first: .wheel/scouts/no-secret-shapes-in-tree/README. · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: duplicate: same baseline:main check as B-094)
- 2026-12-22 · B-125 Make the baseline promise kit pass again · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: stale: kit 119 (the hub's current) is installed per .wheel/kit.json and commit 'Wheel: kit 119'; watchman check not rerun)
- 2026-12-22 · B-126 Red check baseline:kit: failed: The spoke is on kit v105, 4 behind the hub's v109. · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: stale: kit 119 (the hub's current) is installed per .wheel/kit.json and commit 'Wheel: kit 119'; watchman check not rerun)
- 2026-12-22 · B-106 Add a scout for: accounts anything cannot dashboards · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-107 Add a scout for: command project test · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-116 Make the baseline promise kit_files pass again · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: stale: kit 119 (the hub's current) is installed per .wheel/kit.json and commit 'Wheel: kit 119'; watchman check not rerun)
- 2026-12-22 · B-104 Add a scout for: autopilot lugs · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-105 Add a scout for: check each repo · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-093 Your tests/readme_start.sh calls itself forever: fix before it lands · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: stale: tests/readme_start.sh does not call itself (only a usage comment names it); B-083 is done)
- 2026-12-22 · B-102 Add a scout for: commands name · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-103 Add a scout for: build worktree · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-086 Add a scout for: glob tool · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-087 Add a scout for: claude connector hosted · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-088 Add a scout for: autopilot claude · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-079 Add a scout for: critical deterministic over paths · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-080 Add a scout for: backlog jsonl wheel · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-081 Add a scout for: autopilot check initiative · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-077 Add a scout for: commands repo · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-078 Add a scout for: check checker · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-074 Add a scout for: goal ourselves · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-075 Add a scout for: drop repo · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-076 Add a scout for: blocked needs owner tokens · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-070 Add a scout for: matches track · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-071 Add a scout for: files local · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-072 Add a scout for: already exists repeat · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-073 Add a scout for: needs viewer · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-067 Add a scout for: checker separate · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-068 Add a scout for: goal product · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-069 Add a scout for: last shift since wakes · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-064 Add a scout for: checker wake · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-065 Add a scout for: closed wheel · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-066 Add a scout for: lugs owner · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-061 Add a scout for: next owner work · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-062 Add a scout for: bugfix critical ingestion readiness · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-063 Add a scout for: harness lugs · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-058 Add a scout for: finished goal initiatives lugs · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-059 Add a scout for: tool wheel · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-060 Add a scout for: lugs open recent · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-056 Add a scout for: against counts dropped lugs · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-057 Add a scout for: agents claude · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-054 Add a scout for: automatic collection coming listed · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-055 Add a scout for: spec validator · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-052 Add a scout for: harness lessons seen · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-053 Add a scout for: prompt track · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-049 Add a scout for: check test · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-050 Add a scout for: last track · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-051 Add a scout for: owner without · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-046 Add a scout for: claude connector · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-047 Add a scout for: each session · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-048 Add a scout for: fewer lugs many over · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-043 Add a scout for: database shared · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-044 Add a scout for: owner production worktree · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-045 Add a scout for: anyone conversation model neutral · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-040 Add a scout for: tests tool · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-041 Add a scout for: accepted attempts beyond blocked · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-042 Add a scout for: advisor available best model · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-038 Add a scout for: back free give goal · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-039 Add a scout for: bash tool · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-021 Land ac69187 on main: untrack and gitignore scout status.json files · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: stale: ac69187 is an ancestor of HEAD and no scout status.json is tracked)
- 2026-12-22 · B-036 Add a scout for: security tests · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-037 Add a scout for: last session · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: junk: hub message m-20261204T063345Z asks to drop every open scout-proposal lug (hub B-942); tracked here as B-108)
- 2026-12-22 · B-019 Remove the GitNexus block (<!-- gitnexus:start --> to <!-- gitnexus:end -->) from CLAUDE.md and AGENTS.md · dropped by hub:backlog-review (backlog cleanup on the owner's yes, 2026-12-21: stale: grep -ci gitnexus CLAUDE.md AGENTS.md prints 0 for both)
- 2026-12-22 · I-006 Any model can save and check a track · initiative closed by owner:4f09ae (Duplicate of I-005, filed twice by mistake in this session.)
- 2026-12-11 · B-115 Env Template Says Where Keys Live · done by wake-dd3c35/checker
- 2026-12-11 · B-122 MCP second slice: a get_prompt tool that returns the latest prompt text (the row marked latest in prompts/README.md, today v4.0.0) and a list_samples tool that names the sample tracks, both driven ove · done by wake-482958/checker
- 2026-12-11 · B-119 Bare pytest leaves no litter: add repo pytest config so a plain pytest run writes no __pycache__ or .pytest_cache, remove the tests/__pycache__ that came back, and make the suite green again · done by wake-482958/checker
- 2026-12-11 · B-120 MCP server path safety: read_track and validate_track refuse anything that is not a regular .jsonl file under a size cap, with tests/mcp_safety.sh proving a non-track file (for example .env.template o · done by wake-482958/checker
- 2026-12-11 · B-121 README tells the truth about MCP: replace the 'Coming Soon — MCP Integration' section with how to run the shipped tools/mcp_server.py (the command, the two tools, a client config snippet), and extend · done by wake-482958/checker
- 2026-12-10 · B-112 Make scout claude-harness-tree-present pass again · done by verifier (tools/verify.py)
- 2026-12-05 · B-096 Validator tells a newcomer how to fix each problem: every failure line from tools/validate_track.py carries the rule id and a one-line 'fix:' hint, proven over every broken fixture · done by wake-cb3452/checker
- 2026-12-05 · B-099 No cache litter: running the suite and pytest leaves no __pycache__ or .pytest_cache anywhere in the tree; add tests/no_litter.sh, remove the existing tests/__pycache__, wire into the runner · done by wake-cb3452/checker
- 2026-12-05 · B-097 Settings allow-list test: tests/settings_allowlist.sh parses .claude/settings.json and fails if any allow entry mentions git push or a scripts/ path, or if the force-push deny entries are missing; wir · done by wake-0e80a1/checker
- 2026-12-05 · B-100 First MCP slice: a stdlib-only stdio server (tools/mcp_server.py) exposing validate_track and read_track over JSON-RPC, with a test that drives initialize, tools/list and one tools/call against a samp · done by wake-0e80a1/checker
- 2026-12-05 · B-109 Design Review Need Judged From Our Pages · done by wake-0e80a1/checker
- 2026-12-05 · B-095 Prompt library test: every row of the variants table in prompts/README.md names a prompt file that exists and a sample that validates, exactly one row is marked latest, and it is v4.0.0; wired into th · done by wake-0e80a1/checker
- 2026-11-29 · B-090 Make scout worktree-no-uncommitted pass again · done by wake-5273c9/checker
- 2026-11-29 · B-085 serve.py safety test: binds to loopback only and refuses paths outside the repo; fix serve.py if the test finds a gap · done by wake-5273c9/checker
- 2026-11-29 · B-083 Start-here walkthrough test: every relative link in README.md and prompts/README.md resolves and the Start here commands run, wired into the runner · done by wake-5273c9/checker
- 2026-11-29 · B-084 Add CI: a GitHub Actions workflow that runs tests/run_all.sh on every push and pull request, with a test that the workflow calls the runner · done by wake-5273c9/checker
- 2026-11-20 · B-029 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files · done by wake-56a0e9/checker
- 2026-11-20 · B-028 Make the worktree-no-uncommitted scout ignore the wheel's own lug store files (.wheel/backlog.jsonl, .wheel/BACKLOG.md, .wheel/ROADMAP.md) and add tests/scout_lugstore.sh proving it: in a throwaway clone of HEAD (as tests/clean_clone.sh does), the scout passes when only .wheel/backlog.jsonl is modified and fails when any other file is modified or untracked; wire the test into tests/run_all.sh · done by wake-5627d9/checker
- 2026-11-19 · B-024 Clean-clone test: the full suite passes from a fresh clone with no ignored or local files · done by wake-9047ae/checker
- 2026-11-19 · B-023 Repo hygiene test: scout status files ignored and untracked, no GitNexus block, wired into the runner · done by wake-9047ae/checker
- 2026-11-19 · B-022 Have the overwatch run tests/run_all.sh so the test line stops reading 'none' · done by wake-d21e80/checker
- 2026-11-15 · B-017 Stop scout runs from dirtying the tree: untrack and gitignore .wheel/scouts/*/status.json · done by wake-45c344/checker
- 2026-11-13 · B-014 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files · done by wake-2e6a57/checker
- 2026-11-13 · B-013 Scout critical-paths-stays-red-until-real broke: the stub still exits 1 and says it is not implemented · done by wake-2e6a57/checker
- 2026-11-12 · B-011 Replace the red tests/critical_paths.sh stub with real deterministic tests over the viewer, track validator an · done by wake-3e8b53/checker
- 2026-11-12 · B-012 Add one runner that executes every tests/ check and exits non-zero on any failure · done by wake-3e8b53/checker
- 2026-11-12 · B-008 Scout worktree-no-uncommitted broke: git status shows no changed or untracked files · done by wake-3e8b53/checker
- 2026-11-12 · B-010 Decide the fate of .claude/.deploy-quarantine/hooks (9 hook files, not gitignored) · done by wake-3e8b53/checker
- 2026-11-09 · B-006 Find stranded ideas in old tracks and offer them as backlog candidates · done by wake-8f6ad2/checker
- 2026-11-09 · B-005 A new session in a project opens from the last session's track · done by wake-f95d17/checker
- 2026-11-09 · B-003 Format spec and validator agree: every rule in the spec is checked, every sample passes · done by wake-f95d17/checker
- 2026-11-09 · B-007 Add a small validator test run that checks every sample against the spec · done by wake-f95d17/checker
- 2026-11-09 · B-002 Publish v4.0.0 to the library as the latest prompt, marked provisional until track-prompt-lab's bench names a winner · done by wake-f95d17/checker
- 2026-11-09 · B-001 Start here: one page with the recommended prompt, a sample track and how to check your own file · done by wake-f95d17/checker
- 2026-11-08 · B-004 The viewer opens any track file dropped on it, as a static page · done by wake-4e0064/checker
