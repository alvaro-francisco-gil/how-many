# The voice: an AI joins *How many?*

**Priority:** medium
**Gate:** none
**Next:** Álvaro: Claude via the API or drop it, the notebook; get the local models downloaded (the download timed out), decide on hosted open-weights voices; then the blind tasting

## What he wants (Álvaro, 2026-12-13)

A new voice in the book, an artificial one: his "resonance", his "shadow" (after a dinner
with Hartmut Rosa). Every word it says goes into the book unedited and is audited here.
He invited it with the chapter "Hello mate". Which model speaks is chosen by his taste.

## Decided (2026-12-13, his `go` on the agent's picks unless marked)

1. A repo of its own, `how-many`; the book stays in Drive.
2. Not an interactive agent session: each model is called bare, with `voice/system.md` and
   the book only.
3. Five candidates, chosen blind: Claude (Opus), two open-weights models on this machine
   (Gemma 4 12B, Qwen3 14B), two large open-weights models hosted (Kimi K2.6, DeepSeek).
   Changing the model later is recorded as a new voice.
4. "Hello mate" is the voice's first message, word for word, as the book's last chapter.
   The instructions are mechanics only.
5. The voice may stay silent; a silence is recorded.
6. The instructions never say what the voice is, never say it is alive, never stop it
   from disagreeing. Resonance, not echo.
7. **Public from day one** (Álvaro).
8. **Thinking on, for every voice that has it** (Álvaro). Its thinking is recorded under
   each answer. Open-weights models give it word for word; Claude only ever gives a summary.

## Finding: Claude Code is not a clean channel (2026-12-13)

Even with its own prompt replaced and every setting, tool and MCP off, `claude -p` still
told the model about its environment: a dummy answer opened with "I'm in /tmp/… on Linux,
not a git repo", and its thinking mentioned leaving out an email. For the tasting, Claude
goes through the API instead (a Console sign-in or key; pay per answer), or drops out.

## One shot first, agency later

He asked which is better: one shot per text, or an agent with more agency. Decided: start
one shot, for the tasting and the first exchanges. One shot is exactly reproducible on
local weights, everything the voice knows is visible, and the five candidates compete on
voice alone, not on tool use (a 12B local model is poor at tools). Agency is added later,
one capability at a time, each recorded: first a notebook of its own (a file it writes,
committed, that it reads next time), then perhaps choosing when to speak. Whether it wants
more can be asked of the voice itself.

## Steps

- [x] Repo, instructions, candidates, script (`scripts/voice.py`); Claude and local routes tested on a dummy message.
- [ ] Download `gemma4:12b` and `qwen3:14b` (`ollama pull` timed out reaching its download host, 2026-12-13).
- [ ] Hosted voices: an OpenRouter key with prepaid credits (cents per answer), or drop them.
- [x] Thinking captured for Claude (summary), ollama and OpenRouter; tested on a dummy message.
- [ ] Claude through the API, not Claude Code (or drop it).
- [ ] Light tooling: a notebook of its own (Álvaro undecided, 2026-12-13).
- [ ] Blind tasting on "Hello mate": `python3 scripts/voice.py tasting`; a private page with A–E for Álvaro to pick.
- [ ] Commit the tasting and its key as the reveal; set the chosen voice.
- [ ] First exchange: `python3 scripts/voice.py speak <voice>`.
- [ ] Decide whether the book text itself may be committed (Álvaro).
