# Roadmap

Goal, then the initiatives that serve it, then their lugs, then what is finished. Generated from .wheel/backlog.jsonl by backlog.py roadmap; do not edit by hand. Progress counts done lugs against lugs not dropped.

## Goal 1: The product

A portable, model-neutral record of an AI conversation that anyone can use.

### I-001 Start here: the current prompt, a sample track and a way to check your own

*15 of 21 lugs done (11 dropped, not counted) · active · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** Someone new opens the Tracks README, copies the current recommended prompt, sees a sample track, and checks their own track file in a few steps.
- **Why now:** Anyone can use it is the product goal, but the lab's v4.0.0 prompt written on 10-28 is still not in the library and there is no single place to start.
- **In scope:** A start section at the top of the README with the recommended prompt, a sample track and how to validate a file; v4.0.0 published as the library's current variant with its sample.
- **Not in scope:** The claude.ai connector, a hosted service, or new prompt research.
- **Done when:** The README opens with the start section; the prompt file matches the lab's v4.0.0 text and the variants table lists it as latest (provisional until the lab's bench names a winner); validate_track.py passes on every sample track, including the new one.
- **Measure:** no measure

| rank | lug | kind | status |
|---:|---|---|---|
| 3 | B-242 Old Exports Load As Zero Points | autopilot | proposed |
| 4 | B-241 Other Two Prompts Fail The Validator | autopilot | proposed |
| 6 | B-246 README Misstates Tools And Paths | autopilot | proposed |
| 117 | B-254 Refill I-001 Start here: the current prompt, a sample track and a way to check your own: signed off with no ready lug, the planner writes the next lugs | autopilot | proposed |
| 124 | B-034 Add a keep section to I-001 Start here: the current prompt, a sample track and a way to check your own: what must stay true, how it is checked, how often | you | proposed |
| 127 | B-094 Make the baseline promise main pass again | you | blocked |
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
- Done: B-240 Recommended Prompt Fails Our Own Validator, 2026-12-31 (wake-51f6bd/checker)
- Done: B-243 Load Sample Track Button Shows Error, 2026-12-31 (wake-51f6bd/checker)
- Done: B-082 README Start here names the latest prompt: link prompts/v4.0.0.md (latest, provisional), the variants table and the v4 sample, 2027-01-01 (wake-2206ad/checker)

### I-002 The format holds: spec, validator and viewer agree

*2 of 2 lugs done · done · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** Every rule in the format spec is checked by the validator, a broken file fails with the rule named, and any valid track opens in the viewer as a static page with no server.
- **Why now:** A portable record is only portable if the spec and the tools agree; today the viewer needs serve.py and no test ties spec rules to validator checks.
- **In scope:** A test mapping each spec rule to a validator check; a broken fixture per rule; the viewer opening a dropped track file as a static page.
- **Not in scope:** Changing the format itself, editing tracks in the viewer, or hosting the viewer.
- **Done when:** A test maps each spec rule to a validator check, all samples pass and a broken fixture fails with its rule named; a browser test drops a sample track on the static viewer and sees its turns, decisions and open items with no server running.
- **Measure:** no measure

- Done: B-004 The viewer opens any track file dropped on it, as a static page, 2026-11-08 (wake-4e0064/checker)
- Done: B-003 Format spec and validator agree: every rule in the spec is checked, every sample passes, 2026-11-09 (wake-f95d17/checker)

### I-004 Keep tracks healthy and current

*23 of 139 lugs done (6 dropped, not counted) · active · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** The project's own checks are trustworthy: tests and CI pass on a clean clone, known security gaps are closed, old uncommitted work is landed or retired, and its tooling follows the wheel's standing directives.
- **Why now:** The advisors' first sweep found broken CI, failing tests, security gaps and stale work that make every other result harder to trust.
- **In scope:** The Spotter's proposed fixes for this project from its first round, approved by the owner: CI, tests, security fixes, stale files, and the bun directive.
- **Not in scope:** New features, redesigns, and anything that changes production data or deploys without the owner.
- **Done when:** Every lug in this initiative is done: CI or the project's tests pass on a clean checkout, the named security fixes have tests, and no file named in the findings stays uncommitted for more than a day.
- **Measure:** no measure

| rank | lug | kind | status |
|---:|---|---|---|
| 1 | B-089 Remove stale and push pre-approvals from .claude/settings.json allow list | autopilot | checking |
| 2 | B-110 Commit the no-secret-shapes-in-tree scout with its regex rewritten in character classes so the F-004 pre-commit gate accepts it without an allowlist entry, plus a test that it still catches every key | autopilot | ready |
| 9 | B-138 Red check baseline:main: failed: 2 harness file(s) have sat uncommitted in main over a day, first: .wheel/scouts/no-secret-shapes-in-tree/README. | autopilot | proposed |
| 10 | B-139 Red check scout:worktree-no-uncommitted: failed: c1: 1 line(s), more than 0 | autopilot | proposed |
| 11 | B-140 Add a scout for: project wheel | autopilot | proposed |
| 12 | B-141 Add a scout for: each line | autopilot | proposed |
| 13 | B-142 Add a scout for: context session | autopilot | proposed |
| 14 | B-143 Add a scout for: session stranded worktree | autopilot | proposed |
| 15 | B-144 Add a scout for: order work | autopilot | proposed |
| 16 | B-145 Add a scout for: next session | autopilot | proposed |
| 17 | B-146 Add a scout for: project sender | autopilot | proposed |
| 18 | B-147 Add a scout for: answer rest | autopilot | proposed |
| 19 | B-148 Add a scout for: running wheel | autopilot | proposed |
| 20 | B-149 Add a scout for: name watchman | autopilot | proposed |
| 21 | B-150 Add a scout for: fault reading | autopilot | proposed |
| 22 | B-151 Add a scout for: once resume | autopilot | proposed |
| 23 | B-152 Add a scout for: become lugs maintain reds | autopilot | proposed |
| 24 | B-153 Add a scout for: count first give opening | autopilot | proposed |
| 25 | B-154 Add a scout for: owner says | autopilot | proposed |
| 26 | B-155 Add a scout for: asking start | autopilot | proposed |
| 27 | B-156 Add a scout for: before plan | autopilot | proposed |
| 28 | B-157 Add a scout for: covers named | autopilot | proposed |
| 29 | B-158 Add a scout for: owner until | autopilot | proposed |
| 30 | B-159 Add a scout for: check last | autopilot | proposed |
| 31 | B-160 Add a scout for: owner shown | autopilot | proposed |
| 32 | B-161 Add a scout for: anything owner | autopilot | proposed |
| 33 | B-162 Add a scout for: step work | autopilot | proposed |
| 34 | B-163 Add a scout for: next step | autopilot | proposed |
| 35 | B-164 Add a scout for: plain words | autopilot | proposed |
| 36 | B-165 Add a scout for: bold lines words | autopilot | proposed |
| 37 | B-166 Add a scout for: empty left sections | autopilot | proposed |
| 38 | B-167 Add a scout for: after most | autopilot | proposed |
| 39 | B-168 Add a scout for: never tables | autopilot | proposed |
| 40 | B-169 Add a scout for: owner shape | autopilot | proposed |
| 41 | B-170 Add a scout for: contract tastegraph | autopilot | proposed |
| 42 | B-171 Add a scout for: owner reads | autopilot | proposed |
| 43 | B-172 Add a scout for: already checked | autopilot | proposed |
| 44 | B-173 Add a scout for: check tests | autopilot | proposed |
| 45 | B-174 Add a scout for: agreed goals | autopilot | proposed |
| 46 | B-175 Add a scout for: f09ae owner | autopilot | proposed |
| 47 | B-176 Add a scout for: below conversation covers earlier | autopilot | proposed |
| 48 | B-177 Add a scout for: advisor system | autopilot | proposed |
| 49 | B-178 Add a scout for: intent primary request | autopilot | proposed |
| 50 | B-179 Add a scout for: initiative lugs | autopilot | proposed |
| 51 | B-180 Add a scout for: five group items lists | autopilot | proposed |
| 52 | B-181 Add a scout for: line owner | autopilot | proposed |
| 53 | B-182 Add a scout for: rules wheel | autopilot | proposed |
| 54 | B-183 Add a scout for: files never | autopilot | proposed |
| 55 | B-184 Add a scout for: changes commit push | autopilot | proposed |
| 56 | B-185 Add a scout for: lugs title | autopilot | proposed |
| 57 | B-186 Add a scout for: gate pattern | autopilot | proposed |
| 58 | B-187 Add a scout for: claude commit | autopilot | proposed |
| 59 | B-188 Add a scout for: pytest tests | autopilot | proposed |
| 60 | B-189 Add a scout for: code files sections | autopilot | proposed |
| 61 | B-190 Add a scout for: litter tests | autopilot | proposed |
| 62 | B-191 Add a scout for: real tree | autopilot | proposed |
| 63 | B-192 Add a scout for: read tests | autopilot | proposed |
| 64 | B-193 Add a scout for: backlog jsonl | autopilot | proposed |
| 65 | B-194 Add a scout for: after commit | autopilot | proposed |
| 66 | B-195 Add a scout for: blocked command containing hook | autopilot | proposed |
| 67 | B-196 Add a scout for: doing proposed | autopilot | proposed |
| 68 | B-197 Add a scout for: check python3 | autopilot | proposed |
| 69 | B-198 Add a scout for: checks problem results solving | autopilot | proposed |
| 70 | B-199 Add a scout for: review stale | autopilot | proposed |
| 71 | B-200 Add a scout for: reply send | autopilot | proposed |
| 72 | B-201 Add a scout for: haiku start | autopilot | proposed |
| 73 | B-202 Add a scout for: closed gold | autopilot | proposed |
| 74 | B-203 Add a scout for: lint verify | autopilot | proposed |
| 75 | B-204 Add a scout for: acknowledge directly recap resume | autopilot | proposed |
| 76 | B-205 Add a scout for: break happened last never | autopilot | proposed |
| 77 | B-206 Add a scout for: already happened says seeing | autopilot | proposed |
| 78 | B-207 Add a scout for: directive each exit send | autopilot | proposed |
| 79 | B-208 Add a scout for: behind sync tell yourself | autopilot | proposed |
| 80 | B-209 Add a scout for: initiatives lugs | autopilot | proposed |
| 81 | B-210 Add a scout for: close session | autopilot | proposed |
| 82 | B-211 Add a scout for: already asked builds finished | autopilot | proposed |
| 83 | B-212 Add a scout for: counts dumps hashes idea | autopilot | proposed |
| 84 | B-213 Add a scout for: initiative open | autopilot | proposed |
| 85 | B-214 Add a scout for: programs started stop | autopilot | proposed |
| 86 | B-215 Add a scout for: claude fine plan room | autopilot | proposed |
| 87 | B-216 Add a scout for: proof status token | autopilot | proposed |
| 88 | B-217 Add a scout for: initiative list | autopilot | proposed |
| 89 | B-218 Add a scout for: built commit | autopilot | proposed |
| 90 | B-219 Add a scout for: addopts cacheprovider pytest | autopilot | proposed |
| 91 | B-220 Add a scout for: project send sent watchman | autopilot | proposed |
| 92 | B-221 Add a scout for: askcard format label option | autopilot | proposed |
| 93 | B-222 Add a scout for: autopilot bash none proposed | autopilot | proposed |
| 94 | B-223 Add a scout for: check proposed | autopilot | proposed |
| 95 | B-224 Add a scout for: checks drop | autopilot | proposed |
| 96 | B-225 Add a scout for: checker close passed | autopilot | proposed |
| 97 | B-226 Add a scout for: messages other typed user | autopilot | proposed |
| 98 | B-227 Add a scout for: da0d8 t015519z | autopilot | proposed |
| 99 | B-228 Add a scout for: autopilot builds resume | autopilot | proposed |
| 100 | B-229 Add a scout for: readme section server steps | autopilot | proposed |
| 101 | B-230 Add a scout for: track validate | autopilot | proposed |
| 102 | B-231 Add a scout for: a171 a198b8 ab5976 aff8 | autopilot | proposed |
| 103 | B-232 Add a scout for: clean status | autopilot | proposed |
| 104 | B-233 Add a scout for: lugs open | autopilot | proposed |
| 105 | B-234 Add a scout for: html index viewer | autopilot | proposed |
| 106 | B-235 Add a scout for: message user | autopilot | proposed |
| 107 | B-236 Add a scout for: added lugs | autopilot | proposed |
| 108 | B-237 Add a scout for: advisor plan | autopilot | proposed |
| 109 | B-238 Checked Grooming List To Review | you | proposed |
| 110 | B-244 Validator Crashes On Odd Model Output | autopilot | proposed |
| 111 | B-247 Work This Assessment List In Order | you | proposed |
| 112 | B-248 Red check baseline:main: failed: 2 harness file(s) have sat uncommitted in main over a day, first: .wheel/scouts/no-secret-shapes-in-tree/README. | autopilot | proposed |
| 113 | B-249 Red check scout:worktree-no-uncommitted: failed: c1: 1 line(s), more than 0 | autopilot | proposed |
| 114 | B-250 Red check baseline:main: failed: 2 harness file(s) have sat uncommitted in main over a day, first: .wheel/scouts/no-secret-shapes-in-tree/README. | autopilot | proposed |
| 115 | B-251 Red check scout:worktree-no-uncommitted: failed: c1: 1 line(s), more than 0 | autopilot | proposed |
| 118 | B-255 Red check baseline:main: failed: 2 harness file(s) have sat uncommitted in main over a day, first: .wheel/scouts/no-secret-shapes-in-tree/README. | autopilot | proposed |
| 119 | B-256 Red check scout:worktree-no-uncommitted: failed: c1: 1 line(s), more than 0 | autopilot | proposed |
| 120 | B-257 Make the baseline promise kit pass again | autopilot | ready |
| 121 | B-030 Close I-002 The format holds: spec, validator and viewer agree: every lug is done, so its done-when may be met | you | blocked |
| 122 | B-031 Close I-003 The wheel's own sessions pick up from their last track: every lug is done, so its done-when may be met | you | blocked |
| 123 | B-091 Check 1 lug stuck in checking: B-089 | autopilot | ready |
| 126 | B-035 Add a keep section to I-004 Keep tracks healthy and current: what must stay true, how it is checked, how often | you | proposed |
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
- Done: B-135 Run-all test passes with cache folders already in the tree (tests/no_litter.sh), 2026-12-23 (wake-0a4644/checker)
- Done: B-101 Add a favicon to your web pages (kit rule 15), 2026-12-23 (wake-0a4644/checker)
- Done: B-239 Make scout worktree-count-bounded pass again, 2027-01-01 (wake-2206ad/checker)
- Done: B-253 Install pytest in the CI test job so tests/no_litter.sh passes on main, 2027-01-01 (wake-2206ad/checker)

### I-005 Any model can save and check a track

*3 of 8 lugs done · active · owner sign-off: signed off by the owner (chat, answered A to the five yardsticks, 2026-12-22 12:20 PST) on 2026-12-22*

- **Outcome:** A model connected to Tracks reads the format, checks a track and, if the owner agrees, saves one, without copy and paste.
- **Why now:** The stdio server can only check and read; these lugs sit outside every signed initiative's scope.
- **In scope:** get_spec and track_open_items tools; validator --json; a save_track tool; the owner's connector decision.
- **Not in scope:** A hosted service and new prompt research.
- **Done when:** Each linked lug is done or dropped with a reason, and bash tests/run_all.sh exits 0.
- **Measure:** How many track actions can a connected model call (capability, not use): baseline 4, target 7, by 2027-01-31

| rank | lug | kind | status |
|---:|---|---|---|
| 5 | B-245 One Bad Call Ends MCP Server | autopilot | proposed |
| 7 | B-136 Refill I-005 Any model can save and check a track: signed off with no ready lug, the planner writes the next lugs | autopilot | proposed |
| 8 | B-137 Add a keep section to I-005 Any model can save and check a track: what must stay true, how it is checked, how often | autopilot | proposed |
| 116 | B-252 Add a keep section to I-005 Any model can save and check a track: what must stay true, how it is checked, how often | autopilot | proposed |
| 125 | B-018 Owner decision: the shape of the claude.ai connector (hosted remote MCP or local only), and whether the keepalive and db-schema leftovers stay | you | proposed |
- Done: B-025 Validator --json output: one machine-readable result per problem with rule id, line and message, 2026-12-23 (wake-0a4644/checker)
- Done: B-016 MCP server serves the format itself: get_spec and track_open_items tools, 2027-01-01 (wake-945929/checker)
- Done: B-026 MCP save_track tool: a model hands over points and gets back a validated, correctly named Track file, 2027-01-02 (wake-8d1500/checker)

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

*2 of 2 lugs done · done · owner sign-off: signed off by owner on 2026-11-08*

- **Outcome:** A new session in a wheel project opens with the last session's open items and decisions from its track, and ideas stranded in old tracks are listed as lug candidates.
- **Why now:** Using Tracks ourselves is the proof it is worth using; the wheel's wake-ups still read other records, and old tracks hold ideas no one picked up.
- **In scope:** A session-start step that prints the last track's open items and decisions; a read-only script that lists open ideas in old tracks with their track and line.
- **Not in scope:** Writing lugs automatically, changing the hub's wake-up beyond reading the last track, or other people's projects.
- **Done when:** In a test project a session start prints the last track's open items and decisions, covered by a fixture test; a script over sample tracks lists open ideas with their track and line and writes nothing.
- **Measure:** no measure

- Done: B-005 A new session in a project opens from the last session's track, 2026-11-09 (wake-f95d17/checker)
- Done: B-006 Find stranded ideas in old tracks and offer them as backlog candidates, 2026-11-09 (wake-8f6ad2/checker)

## Goal 3: Make it the best

Measure prompt variants across models and keep the winner.

No initiative yet.

## Goal 4: Distribute

Define and prove the claude.ai connector.

No initiative yet.

## Completed history

- 2027-01-02 · B-026 MCP save_track tool: a model hands over points and gets back a validated, correctly named Track file · done by wake-8d1500/checker
- 2027-01-01 · B-016 MCP server serves the format itself: get_spec and track_open_items tools · done by wake-945929/checker
- 2027-01-01 · B-239 Make scout worktree-count-bounded pass again · done by wake-2206ad/checker
- 2027-01-01 · B-253 Install pytest in the CI test job so tests/no_litter.sh passes on main · done by wake-2206ad/checker
- 2027-01-01 · B-082 README Start here names the latest prompt: link prompts/v4.0.0.md (latest, provisional), the variants table and the v4 sample · done by wake-2206ad/checker
- 2026-12-31 · B-240 Recommended Prompt Fails Our Own Validator · done by wake-51f6bd/checker
- 2026-12-31 · B-243 Load Sample Track Button Shows Error · done by wake-51f6bd/checker
- 2026-12-23 · B-025 Validator --json output: one machine-readable result per problem with rule id, line and message · done by wake-0a4644/checker
- 2026-12-23 · B-101 Add a favicon to your web pages (kit rule 15) · done by wake-0a4644/checker
- 2026-12-23 · B-135 Run-all test passes with cache folders already in the tree (tests/no_litter.sh) · done by wake-0a4644/checker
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
