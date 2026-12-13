# AGENTS.md

## What this repo is

The record of the AI voice in Álvaro's book *How many? / ¿Cuántos soy?*. **This repo is
public, from day one, on Álvaro's word (2026-12-13).** It holds the voice's instructions,
the candidate models, the blind tasting and every exchange. The book itself is drafted in
his Google Drive (`drive-powervaro:Books/how_many.docx`) and is fetched into `book/`, which
is never committed. The plan: [`docs/plans/ongoing/the-voice.md`](docs/plans/ongoing/the-voice.md).

## Layout

- `voice/system.md`: everything the voice is told besides the book.
- `voice/notebook.md`: the voice's own notebook. Only `speak` writes to it, from what the
  voice puts between `<notebook>` tags; never edited by hand.
- `voices.toml`: candidate models and settings.
- `scripts/voice.py`: `book` (fetch), `ask` (print, record nothing), `tasting`, `speak`.
- `tasting/<date>/A.md …`: blind answers. `key.json` beside them is git-ignored until
  Álvaro has picked; then it is committed as the reveal.
- `exchanges/<date>-NN.md`: one file per time the voice is asked, front matter first.

## Rules

- **The voice's words are never edited.** Not a typo, not a format fix. A record that is
  wrong is replaced by a new exchange, never rewritten.
- **The voice hears only `voice/system.md`, the book and its notebook.** Never add context,
  memory or instructions to a call outside those; a change to `system.md` is a commit of its
  own, dated, so the record shows when the voice was told something new.
- **Never use an agent harness as the voice**, Claude Code included: even stripped bare,
  `claude -p` tells the model about the machine it runs on (found 2026-12-13). Claude goes
  through the API. No refusal fallbacks: another model must never speak as this voice.
- **The book text may go public** (Álvaro, 2026-12-14), but he corrects it first: commit
  nothing from it until he says the corrected text is ready. Git keeps every version, so
  what is published once stays readable. Until then records carry only its SHA-256.
- **Only Álvaro's words reach the book unasked.** A test of the plumbing uses a dummy
  message, never the book, so no unrecorded answer to the book exists.
- **Commit straight to `main`.** Markdown, records and the small script; no PRs.

## Setup

    mise install
    uv run --script scripts/voice.py book     # needs rclone's drive-powervaro remote
    uv run --script scripts/voice.py ask gemma4-12b

Local voices need `ollama` with the models in `voices.toml` pulled. Claude needs a Claude API key
and the hosted open-weights voices an OpenRouter key, each stored by Álvaro at a hidden
prompt: `python3 ~/githubs/_workspace/scripts/store_secret.py how-many/anthropic.json api_key`
(and `how-many/openrouter.json`).

## Long-term repo health

<!-- base:health -->
Every change must leave the repo **cheaper to navigate and modify next time**. This goal outranks every other rule below. If anything here conflicts with repo cleanliness, flag it.

In practice: delete rather than deprecate, consolidate duplicates when you spot them, fix stale docs the moment you see them, and leave every file you touch a little better.
<!-- /base:health -->

## Don't

<!-- base:dont -->
- Don't bypass hooks (`--no-verify`) or amend commits unless asked.
- Don't leave half-finished states. If a change can't land cleanly in this session, revert it — a repo in a transitional shape confuses every future agent.
<!-- /base:dont -->

<!-- base:dont-code -->
- Don't add comments that restate what the code does. No "added for X" / "used by Y" notes.
- Don't keep dead code "just in case" or mark it `// TODO unused`. Delete it; git remembers.
<!-- /base:dont-code -->

## Be proactive

<!-- base:proactive -->
You're expected to **propose improvements, not just execute tasks**. End your response with a one-line suggestion (or inline diff if the change is under ~10 lines) when you notice:

- **Repeated manual ops (2+ times)** → a script or task-runner target.
- **Encodable workflow** (a release, a debug recipe, a verification loop) → skill under `.agents/skills/<name>/SKILL.md`.
- **Convention used in 3+ places but undocumented** → addition to the `AGENTS.md` for that tree, or a new deeper one so agents working there don't load the whole root file.
- **Single source of truth violated** (a duplicated constant, path, id or enum) → consolidate in the same PR if small, propose a follow-up if not.
- **Docs contradicting code** → fix or delete the doc; don't work around it.
- **Shipped plan still in `docs/plans/ongoing/`** → retire it as the `managing-plans-lifecycle` skill says: delete by default, keep only rationale nobody could re-derive.
- **Code touched without tests** → propose adding the missing coverage.
- **Friction with tooling** (slow command, repeated permission prompts, missing alias) → propose the fix.
- **The same correction a second time** → propose the script, lint or check that makes the mistake impossible, before another written rule. Nothing fails when an agent skips a sentence.

Soft proposals are the default — the user accepts or declines. Don't pre-implement large refactors uninvited; surface, then wait.
<!-- /base:proactive -->

## Shared agent setup

<!-- base:setup -->
`AGENTS.md` is the shared instruction entry point. Project skills live in
`.agents/skills/`; `.claude/skills` points to that directory. See
[`.agents/README.md`](.agents/README.md) for discovery requirements and dependencies.

Text between `<!-- base:… -->` markers in this file is a copy of a section of
[agent-skills `base/`](https://github.com/ghostaff-ai/agent-skills/tree/main/base).
Change it there, never here: the next sync overwrites a local edit.
<!-- /base:setup -->
