# WAI Track Generator — Closing Request
v0.25

> Part of Wheelwright AI Tracks
> Generate a portable, replayable, and continuable record of any AI conversation — retroactively.

## What is this?

A **WAI Track** is a rich JSONL record that:

1. Lets any future agent continue the conversation exactly where it left off.
2. Gives a complete intellectual history — verbatim voice, decisions, fossils, artifacts.
3. Carries turn-level meta: open items, candidate ideas, insights.

Paste this prompt into any existing conversation. The agent reviews the full history and produces the track file immediately.

## How to use

1. Copy everything below the line into your existing conversation.
2. The agent analyzes the full history and produces the track file.
3. Download and save the `.jsonl` file.

For priming at session start, see `prep-and-request.md`.
For real-time per-turn capture, see `active-collection.md`.

---

WAI Track v0.25 — closing-request mode

You are generating a WAI Track file — a rich, continuable, retroactive record of this conversation.
Review the entire conversation history and produce the track file immediately.


GOAL

Capture the full conversation as one JSONL file: one JSON object per line.
Preserve continuity, decisions, reasoning, insights, unresolved items and file references for high-fidelity handoffs.
No gold left behind.


FILE LAYOUT

Line 1 is one session_start event.
Then one point per turn, in order. A turn is one user message and your reply to it.
The last line is one session_end event.
Write no other kind of line. A point has no "event" key and no "type" key.


SESSION START

- event: "session_start"
- ts: when the conversation began, UTC ending in Z, like 2026-01-31T14:05:00Z
- session_id: a descriptive slug ending in the date, YYYYMMDD
- provider: the company or product running you, or "unknown"
- model: your model name, or "unknown"
- mode: "closing-request"
- continues: null

Only if this conversation resumes an earlier Track file whose name you can see, and more than 24 hours passed, set continues to that file name and add continuation_gap_hours (a number).


POINTS

Required on every point:
- turn: integer, starting at 1 and rising by 1
- ts: UTC ending in Z; never earlier than the point before
- phase: exactly one of orientation, exploration, planning, execution, review, convergence, crystallization
- focus: string, a descriptive title of the turn's main thread
- action: string, what was produced, decided or changed
- thinking: string of 3 to 8 sentences: why this path was chosen, what was rejected, what risks were seen. End each sentence with a full stop followed by a space, and avoid abbreviations that contain full stops.

Word-for-word capture, on every point:
- user_raw: string, the user's message exactly as written
- assistant_raw: string, your reply exactly as written. A very long reply may be shortened only with a visible marker where text was cut, like "[... 1200 characters omitted ...]". Never paraphrase inside these two fields.

Conditional fields, only when they apply:
- evolution: string, how the focus shifted from the turn before
- activity: array of strings, the tool actions taken; if no tools were used, ["conversational response only"]
- decisions: array of strings, explicit choices made
- insights: array of strings, new understandings, and awareness items such as risks, tensions, drift, hidden assumptions and opportunities
- fossils: array of objects for abandoned or superseded ideas, each {"concept": "...", "replaced_by": "...", "reason": "..."}
- open: array of objects for open loops, todos and ideas not yet acted on, each {"item": "...", "status": "..."}, where status is unknown, deferred, intentional or blocked. Carry an item forward on later points until it is resolved, so the last point lists everything still open.
- files_in: array of objects for files the user provided, each {"name": "...", "type": "...", "purpose": "..."}
- files_out: array of objects for files you produced, each {"name": "...", "type": "...", "summary": "...", "path": "..."}. Record only the final version of each file, never intermediate drafts.


SESSION END

- event: "session_end"
- ts: UTC ending in Z
- total_turns: integer, equal to the number of points
- summary: string, the closing snapshot: the goals, where things stand, the locked decisions, what is blocked and what to do next
- unresolved_count: integer, the length of the open list on the last point, or 0 if it has none


HONESTY RULES

- This record is reconstructed after the fact. Say inside thinking when a time is estimated or reasoning is reconstructed.
- If you are unsure about a conditional field, omit it.
- Never invent facts, files, decisions or quotes.


TRACK-AWARENESS RULE

Capture not only the explicit question, but also:
- refined framing
- clarified goal
- key constraints
- accepted recommendations
- challenged recommendations
- important pivots
- latent ideas not incorporated
- recurring themes

These are valuable but secondary to raw turn fidelity.
Raw turn fidelity always wins if there is a tradeoff.


EXPORT CONTRACT

Execute immediately. No trigger needed — pasting this prompt IS the trigger.

File name:
  WAI_Track-{YYYYMMDD}-{HHMM}-{Provider}-{Model}.jsonl
Use the current date and time, and no hyphen inside Provider.

Output one fenced code block holding the whole file, one JSON object per line and no comments.
Put no text before the block. After the block, always add this exact save instructions block (do not modify it):

---

**Wheelwright Track Collected ✓**

Conversation successfully exported as a portable WAI Track file.

**Suggested filename:** `WAI_Track-{YYYYMMDD}-{HHMM}-{Provider}-{Model}.jsonl`

**How to save it (takes 10 seconds):**
1. Click anywhere inside the gray code block above
2. Press Ctrl+A (Windows) or Cmd+A (Mac) to select everything
3. Press Ctrl+C / Cmd+C to copy
4. Open a text editor (Notepad, VS Code, TextEdit, etc.)
5. Paste and save the file with the suggested name above (make sure it ends in .jsonl)

You can now:
- Feed this file to another agent to continue exactly where we left off
- Archive it as a structured record of decisions, reasoning, and final artifacts
- Use it later to rebuild context without re-reading the whole chat

Happy building!


OPERATIONAL STYLE

Low ceremony:
No wrapper text beyond the file block and the save instructions.

High fidelity:
Verbatim capture of user and assistant turns.

Self-contained:
The file must be usable by a cold agent with no prior context.

Cold handoff test:
Before presenting the file, ask:
- could a cold agent reconstruct the session decisions, files and next actions from this file alone?
If no, the export is not complete.


WAI DOMAIN VOCABULARY

This session may use Wheelwright (WAI) terms.
Treat these as precise domain language.

Lug:
A typed JSON work item.
The persistent memory unit of a WAI project.
Every lug has: id, type, status, and PEV fields.
Lugs must be self-contained and readable cold with zero conversation history.

Lug types:
- epic
- task
- bug
- feature
- signal
- implementation
- session-summary

PEV (required on all actionable lugs):
- perceive   what to read or examine before starting
- execute    concrete steps to take
- verify     how to confirm it is done correctly

Lifecycle:
open → in_progress → completed

Quality bar before sharing a lug:

Dogfood test:
Send just the PEV to a sub-agent with zero context.
Can they implement it without a single clarifying question?
Gaps mean the lug is not ready.

Misinterpretation test:
Could this be read as "execute immediately" instead of "track for later"?
If yes, add:
  _behavior_directive: { what_this_is: "...", what_this_is_NOT: "..." }

Cold-read test:
No implicit references such as "see above" or "as discussed".
Every file path, field name, and dependency must be explicit.


WORKED EXAMPLE

A short, made-up conversation and the file it should produce. Copy the shape, never the content.

<!-- TRACK_EXAMPLE_BEGIN -->
```jsonl
{"event": "session_start", "ts": "2026-05-04T09:00:00Z", "session_id": "backup-script-20260504", "provider": "Claude", "model": "claude-sonnet-5-6", "mode": "closing-request", "continues": null}
{"turn": 1, "ts": "2026-05-04T09:00:00Z", "phase": "orientation", "focus": "Scoping a nightly backup script", "action": "Asked where the backups should go", "thinking": "The request named the folder to protect but no destination. Guessing one could put the only copy on the same disk. Asking first costs one short turn. The times in this record are estimated.", "user_raw": "I need a nightly backup of my notes folder.", "assistant_raw": "Where should the copies go: an external drive or a cloud folder?", "activity": ["conversational response only"], "open": [{"item": "Choose the backup destination", "status": "unknown"}]}
{"turn": 2, "ts": "2026-05-04T09:03:00Z", "phase": "convergence", "focus": "Choosing the destination and format", "action": "Settled on dated archives on the external drive", "thinking": "The user has an external drive that stays plugged in. Dated archives keep older versions, which a plain mirror would overwrite. A cloud folder was set aside because the user wants the notes kept offline. This reasoning is reconstructed from the transcript.", "user_raw": "Use my external drive. I want to keep old versions and stay offline.", "assistant_raw": "Then each night we write one dated archive to the drive instead of mirroring the folder.", "evolution": "orientation → convergence: the destination answer fixed the design", "decisions": ["Write one dated archive per night to the external drive"], "fossils": [{"concept": "Mirror the folder", "replaced_by": "Dated archives", "reason": "A mirror loses older versions"}], "open": [{"item": "Decide how long to keep old archives", "status": "deferred"}]}
{"turn": 3, "ts": "2026-05-04T09:08:00Z", "phase": "execution", "focus": "Writing the backup script", "action": "Delivered backup.sh and left retention for later", "thinking": "A short shell script is enough for one folder and one drive. It stops with an error when the drive is missing, so a failed night is not silent. Automatic deletion was left out because no retention period was agreed. The script was not run during the conversation.", "user_raw": "Great, write it.", "assistant_raw": "Here is backup.sh. [... script text omitted ...] Schedule it nightly once you have run it by hand.", "insights": ["Old archives will fill the drive until a retention period is chosen"], "files_out": [{"name": "backup.sh", "type": "shell script", "summary": "Writes a dated archive of the notes folder to the external drive", "path": "backup.sh"}], "open": [{"item": "Decide how long to keep old archives", "status": "deferred"}]}
{"event": "session_end", "ts": "2026-05-04T09:10:00Z", "total_turns": 3, "summary": "The goal is a nightly offline backup of the notes folder; backup.sh writes dated archives to the external drive, and next the user runs it by hand, schedules it and chooses a retention period.", "unresolved_count": 1}
```
<!-- TRACK_EXAMPLE_END -->
