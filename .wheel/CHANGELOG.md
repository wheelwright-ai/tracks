# Changelog: tracks

What reached this project, newest on top: one line per change (kind · initiative · lug). The details, proof and commits live on the lug: `lug history B-NNN`. JSON for other tools: `lug changelog --json`. Generated from the lugs; do not edit by hand.

## The latest week at a glance (7 days to 2027-01-02)

- 7 changes: 3 new, 4 fixes
- I-001 Start here: the current prompt, a sample track and a way to check your own: 3
- I-004 Keep tracks healthy and current: 2
- I-005 Any model can save and check a track: 2

## 2027-01-02

- **Connected assistants can now save valid session records as new files without overwriting anything** · New · I-005 Any model can save and check a track · lug B-026

## 2027-01-01

- **Connected AI clients can now read the track format and unfinished items** · New · I-005 Any model can save and check a track · lug B-016

## 2026-12-31

- **The project's leftover working copies are back within the allowed limit of four** · Fix · I-004 Keep tracks healthy and current · lug B-239 (not on main yet)
- **The automated test job now installs the testing tool its suite needs** · Fix · I-004 Keep tracks healthy and current · lug B-253
- **Newcomers are sent to a prompt with a valid example, with the latest one linked as provisional** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-082
- **The Load sample Track button now works with the local server or file** · Fix · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-243
- **The recommended closing request prompt now asks for tracks in the validator's accepted format** · Fix · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-240

## 2026-12-23

- **You can now get track validation results as machine-readable data, one entry per problem** · New · I-005 Any model can save and check a track · lug B-025
- **The track viewer page now has its own browser tab icon** · Upkeep · I-004 Keep tracks healthy and current · lug B-101

## 2026-12-21

- **The full test run now passes even when old cache folders are lying around** · Fix · I-004 Keep tracks healthy and current · lug B-135

## 2026-12-11

- **The environment template now opens with a header saying where the keys live** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-115

## 2026-12-10

- **The MCP server now offers tools to fetch the latest prompt and list the sample tracks, with tests passing** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-122
- **The MCP server now refuses to read unsafe files such as .env.template, and its tests run with the rest of the suite** · Fix · I-004 Keep tracks healthy and current · lug B-120
- **The README now shows how to run the MCP server, and the old 'Coming Soon' MCP placeholder is gone** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-121
- **Running the test suite now leaves no cache folders or other leftover files in the project** · Fix · I-004 Keep tracks healthy and current · lug B-119
- **The Claude harness settings file and the command manifest are both present in the project tree** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-112

## 2026-12-05

- **Every problem the track validator reports now names its rule and gives a one-line suggestion for fixing it** · Fix · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-096
- **The test suite now fails automatically if running it leaves any Python cache folders behind** · Upkeep · I-004 Keep tracks healthy and current · lug B-099
- **The repo now records a design review verdict for its one UI page, the viewer, and the verdict is that a review is needed** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-109 (not on main yet)
- **Agents can now call the track validator and reader through a dependency-free MCP server, and the test suite covers it** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-100
- **The test suite now checks that the settings allowlist blocks git push and force-push and doesn't allow scripts, and all tests pass** · Fix · I-004 Keep tracks healthy and current · lug B-097
- **The prompts variants table is now guarded by a test that runs with the full suite, which passes** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-095

## 2026-11-29

- **The worktree check now passes, confirming no uncommitted or untracked files are left behind** · Fix · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-090 (not on main yet)
- **The local server now accepts connections only from the same machine and rejects path-traversal requests, and the test suite checks both** · Fix · I-004 Keep tracks healthy and current · lug B-085
- **Tests now run automatically on GitHub for every push and pull request, and the workflow itself is checked locally** · Upkeep · I-004 Keep tracks healthy and current · lug B-084
- **Broken links in the README files, and a broken Start here command, are now caught automatically by the test suite** · Fix · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-083

## 2026-11-19

- **The check that the working tree has no uncommitted changes now passes and ignores the project's own task-store files** · Fix · I-004 Keep tracks healthy and current · lug B-029 (not on main yet)
- **Changes to the lug store files no longer trip the uncommitted-worktree check, while real edits are still caught** · Fix · I-004 Keep tracks healthy and current · lug B-028
- **A fresh clone of the repo now runs the whole test suite and passes, and the run leaves the clone untouched** · Upkeep · I-004 Keep tracks healthy and current · lug B-024
- **Running the scouts no longer dirties the repo, and a test now guards against that and the stray agent-doc block returning** · Fix · I-004 Keep tracks healthy and current · lug B-023
- **Running the project's tests now reports a real test count, and the full test suite still passes** · Upkeep · I-004 Keep tracks healthy and current · lug B-022

## 2026-11-14

- **The worktree check is passing again with no stray changed files** · Fix · I-004 Keep tracks healthy and current · lug B-008
- **The worktree check is passing again with no stray changed files** · Fix · I-004 Keep tracks healthy and current · lug B-014
- **Scout runs no longer dirty the working tree with status files** · Upkeep · I-004 Keep tracks healthy and current · lug B-017

## 2026-11-12

- **The critical-paths check is back to green now that real tests replace the stub** · Fix · I-004 Keep tracks healthy and current · lug B-013 (not on main yet)
- **The placeholder critical-paths script is replaced by real tests of the viewer and validator** · Upkeep · I-004 Keep tracks healthy and current · lug B-011
- **One runner now executes every check in tests and fails if any fails** · Upkeep · I-004 Keep tracks healthy and current · lug B-012
- **The quarantined hook files are decided on, so the folder no longer sits untracked** · Upkeep · I-004 Keep tracks healthy and current · lug B-010

## 2026-11-08

- **Ideas stranded in old tracks are now found and offered as backlog candidates** · New · I-003 The wheel's own sessions pick up from their last track · lug B-006
- **A new session in a project now opens from the last session's track** · New · I-003 The wheel's own sessions pick up from their last track · lug B-005
- **The format spec and validator now agree: every rule is checked and every sample passes** · New · I-002 The format holds: spec, validator and viewer agree · lug B-003
- **A small validator test run now checks every sample against the spec** · Upkeep · I-004 Keep tracks healthy and current · lug B-007
- **Prompt v4.0.0 is now in the library as the latest, marked provisional until the bench names a winner** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-002
- **One start page gives the recommended prompt, a sample track and a way to check your own file** · New · I-001 Start here: the current prompt, a sample track and a way to check your own · lug B-001
- **The viewer now opens any track file dropped onto it as a static page** · New · I-002 The format holds: spec, validator and viewer agree · lug B-004

## 2026-07-15

- **fix(wai-exit): replace divergent fork with the canonical thin wrapper** · Fix · no initiative · commit be173f5

## 2026-06-22

- **fix(restore): track durable work-state; retire blanket spoke/local ignore** · Fix · no initiative · commit 6f48103

## 2026-04-01

- **fix: install missing .claude/commands/wai.md [gardener edge-case]** · Fix · no initiative · commit b969175
