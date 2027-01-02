# Tracks

> Every AI conversation produces intellectual work. When the session ends, that work is trapped. Track files free it and give it back to you.

[![Wheelwright AI](https://img.shields.io/badge/Wheelwright-AI-orange)](https://wheelwright.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Framework](https://img.shields.io/badge/framework-wheelwright--ai%2Fframework-blue)](https://github.com/wheelwright-ai/framework)

---

## Start here

You can have a Track in a few minutes. No install, no account.

1. **Get the prompt.** Open [`prompts/closing-request.md`](prompts/closing-request.md) and copy everything below its line. This is the recommended prompt: it works on any chat you have already had, in any model. (Prompt versions are provisional until the prompt lab names a winner.)
2. **Paste it into your conversation.** The agent reads the whole history and writes out a `.jsonl` Track.
3. **Save the file** as `WAI_Track-YYYYMMDD-HHMM-Provider-Model.jsonl` (see [spec/track-format.md](spec/track-format.md)).
4. **Check your file:**
   ```bash
   python3 tools/validate_track.py path/to/your-track.jsonl
   ```
   It prints `OK` and exits 0 when the file follows the spec, or lists each problem with its line number. Python 3 only, no packages.
5. **Look at it.** Run `python3 serve.py`, open the viewer it prints, and drop your file on the page. Or open `viewer/index.html` directly and drop the file there.

**See a finished one first:** [`samples/coding-session.jsonl`](samples/coding-session.jsonl) is a complete Track (12 lines: start event, 10 turns, end event). Check it with
`python3 tools/validate_track.py samples/*.jsonl`, or open the viewer and press *Load sample Track*.

**Latest prompt:** [`prompts/v4.0.0.md`](prompts/v4.0.0.md) is the latest, provisional prompt, not yet benchmarked.
[`prompts/README.md`](prompts/README.md) lists the variants, and [`samples/v4-session.jsonl`](samples/v4-session.jsonl) is its sample, an illustration in the spec format.
In a plain chat v4.0.0 exports Markdown, which the
validator does not check.

Want it recorded as you go instead? See [Three Ways to Generate a Track](#three-ways-to-generate-a-track).

---

## What is a Track?

A **Track** is a structured record of an AI conversation — every decision made,
every concept explored, every idea that evolved or was abandoned. It is a JSONL
file where each line is a single **WAI Point** representing one turn of the
conversation.

Track files are not summaries. They are telemetry. A future agent reading a Track
file can reconstruct what happened, why it happened, and what was left unresolved —
without having access to the original conversation.

---

## Why This Matters

Every productive AI session generates real intellectual work: architectural
decisions, strategy pivots, research synthesis, creative breakthroughs. That work
is yours — but right now it is trapped inside the chat interface of whatever
platform you used. When the session ends, the context evaporates. The next session
starts cold. A different model cannot access it. A colleague cannot pick up where
you left off.

**Track files free your intellectual product and give it back to you.**

Take it to any model, any platform, any person. Use it to seed a new project,
hand off a half-finished idea, or build a library of knowledge that compounds
across months of work. No provider is giving you this. Track files are how you
claim what is already yours.

| Use Case | What It Unlocks |
|----------|----------------|
| **Switch models** | Export a Track from Claude, resume in GPT or Gemini with zero lost context |
| **Merge conversations** | Two separate threads on related topics — feed both Tracks to a new session and work from combined knowledge |
| **Async handoff** | Hand a project to another person or AI instance mid-stream with full fidelity |
| **Knowledge library** | Accumulate Tracks as a personal or team knowledge base — searchable, reusable, composable |
| **Cold start prevention** | Never brief an AI from scratch again — feed a Track and skip the ramp-up entirely |
| **Pattern detection** | Review Tracks across sessions and surface recurring decisions, bottlenecks, insights |

---

## Terminology

**Track** — A JSONL record of an AI conversation: every decision, concept, and pivot from session start to end.

**Lug** — A work unit within the Wheelwright framework capturing a task, feature, bug, or signal with full decision context.

**Spoke** — A project or service within the Wheelwright fleet, equipped with an autonomous advisory system and persistent state.

**Wheel** — An active spoke instance with its own `WAI-Spoke/` directory tree and session continuity.

**Signal** — A cross-spoke notification of patterns, observations, or framework-level events requiring coordinated action.

**Teaching** — A packaged framework improvement or pattern update distributed from the hub to all wheels for adoption.

For deeper technical details, see [AGENTS.md](../framework/AGENTS.md) or the framework's [CLAUDE.md](../framework/CLAUDE.md).

---

## For Engineers: Internal Architecture

New contributors to the Tracks spoke should start with **[ARCHITECTURE.md](ARCHITECTURE.md)** — a comprehensive guide covering spoke identity, directory structure, lug schema, advisor system, signal routing, and the full work lifecycle.

Quick reference:
- **[AGENTS.md](AGENTS.md)** — Universal Wheelwright bootstrap and WAI patterns
- **[CLAUDE.md](CLAUDE.md)** — Claude Code IDE integration and session protocol
- **[ARCHITECTURE.md](ARCHITECTURE.md)** — Engineering onboarding guide (you are here)

---

## Three Ways to Generate a Track

### Start here — Closing Request

Already had a conversation? Extract a Track from it after the fact. Drop the
prompt into any existing session and get a Track file of what happened. This is
the fastest way to try it — no setup, works retroactively on any chat.

**[prompts/closing-request.md](prompts/closing-request.md)**

Give an LLM the raw URL of that file and say "follow these instructions." It will
understand the assignment.

---

### Next level — Prep and Request

Starting a new session? Give the agent the prompt at the beginning. Work normally.
Say **"collect tracks"** when you want a snapshot. The agent knows the format in
advance and produces higher-fidelity output because it is primed from turn one.

**[prompts/prep-and-request.md](prompts/prep-and-request.md)**

---

### Full integration — Active Collection

The agent records a WAI Point on every single turn, in real time. Nothing to
remember, nothing to request. This is what Wheelwright AI does natively — this
prompt lets you approximate it manually.

**[prompts/active-collection.md](prompts/active-collection.md)**

---

## The Wheelwright Advantage

The prompts in this repo get you the Track. Wheelwright AI gets you the system.

- **Active collection is built in** — every Wheelwright session records automatically, nothing to trigger
- **Cross-spoke continuity** — a strategy session's Track seeds an implementation session in a different project without any manual transfer
- **Historian advisor** — reviews your Track library over time and surfaces patterns you would never think to look for: recurring decision points, bottlenecks, drift from original intent
- **Track files as persistent intelligence** — the foundation of a project context that outlives any individual session or model

The manual technique in this repo is available to anyone, right now, with no
tooling. The Wheelwright framework is what happens when you stop doing it manually.

**[wheelwright.ai](https://wheelwright.ai) | [wheelwright-ai/framework](https://github.com/wheelwright-ai/framework)**

---

## Track Format

Track files are JSONL. One line per turn. The first line is a `session_start`
event, the last is a `session_end` event, and every line between is a WAI Point.

See **[spec/track-format.md](spec/track-format.md)** for the complete format specification.

See **[samples/](samples/)** for real examples you can feed to any LLM today to
demonstrate portability.

---

## Track Viewer

A zero-build web viewer now lives in **[viewer/](viewer/)**.

It supports:
- local Track file upload
- direct loading by relative path or URL
- turn-by-turn timeline navigation
- search and phase filtering
- optional library mode via a JSON or JSONL registry that points at Track files
- optional hub mode that can ingest `hub-registry.json` or `wheel-projects.json`
  and resolve Track files from `WAI-Spoke/sessions/` when your server exposes
  those wheel paths

Quick start:

```bash
cd /home/mario/projects/wheelwright/tracks
python3 -m http.server 8000
```

Then open:
- `http://localhost:8000/viewer/`
- `http://localhost:8000/viewer/?track=../samples/coding-session.jsonl`
- `http://localhost:8000/viewer/?registry=./library.example.json`

For hub registry mode:

- serve a parent directory that includes both `tracks/` and `hub/`
- or serve `/home/mario/projects` and set:
  - server root filesystem path: `/home/mario/projects`
  - server root URL prefix: `/`

Then the viewer can map absolute wheel paths from `hub-registry.json` or
`wheel-projects.json` back into browser-fetchable URLs and auto-discover Track
files under each wheel's `WAI-Spoke/sessions/` directory.

---

## Improve This

These prompts are a starting point. Adapt them to your domain — adjust the schema,
add fields that matter for your work, tune the phase vocabulary. When you find
something that works better, open a PR.

The optimal path is through Wheelwright, where collection is automatic and Tracks
compose across projects. But the technique belongs to everyone.

---

## MCP server

Tracks ships an MCP server (stdio, Python standard library only). Run it from the repo root:

```
python3 tools/mcp_server.py
```

It reads newline-delimited JSON-RPC on stdin and answers on stdout. Seven tools; `save_track` is the only one that writes:

- `validate_track` — takes `path` to a `.jsonl` Track and checks it against `spec/track-format.md`.
- `read_track` — takes `path` and returns the parsed lines of the Track.
- `get_prompt` — no arguments; returns the latest prompt.
- `list_samples` — no arguments; lists the sample Tracks in `samples/`.
- `get_spec` — no arguments; returns the full text of `spec/track-format.md`.
- `track_open_items` — takes `path` and returns the open items (`line`, `status`, `item`) of the last point that has an `open` list, leaving out `intentional` ones.
- `save_track` — takes `dir` (an existing directory), `session_id`, `provider`, `model`, `points` (array of point objects), and optionally `mode` and `summary`. It validates the Track and creates `WAI_Track-YYYYMMDD-HHMM-Provider-Model.jsonl` in `dir`, returning the file name and point count. It never overwrites a file, and writes nothing if validation fails.

Client config (for example Claude Desktop's `mcpServers`); use absolute paths, and `cwd` so relative track paths resolve:

```json
{
  "mcpServers": {
    "tracks": {
      "command": "python3",
      "args": ["/path/to/tracks/tools/mcp_server.py"],
      "cwd": "/path/to/tracks"
    }
  }
}
```

Check it works: `bash tests/mcp_server.sh`.

---

## License

MIT — see [LICENSE](LICENSE)

**Built by [Wheelwright AI](https://wheelwright.ai)**
