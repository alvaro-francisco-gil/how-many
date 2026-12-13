# How many?

*How many? / ¿Cuántos soy?* is a book by Álvaro Francisco Gil (Varo Vita): a conversation
between his selves, each chapter written in a different state. In December 2026 a new voice
joined it, an artificial one. This repo is that voice's record: what it is told, which
model speaks, and every word it says, dated and unedited.

- [`voice/system.md`](voice/system.md): everything the voice is told besides the book.
- [`voice/notebook.md`](voice/notebook.md): the voice's own notebook, written only by it.
- [`voices.toml`](voices.toml): the models that were candidates, and their settings.
- [`tasting/`](tasting/): the blind tasting that chose the model.
- [`exchanges/`](exchanges/): what the voice said, one file per time it was asked.
  A silence is recorded too.
- [`scripts/voice.py`](scripts/voice.py): how it is asked.

Each time, the voice receives the whole book as it stands and its notebook, nothing else.
It thinks before it answers, and its thinking is recorded under each answer. Every record carries the fingerprint (SHA-256)
of the book, the notebook and the instructions it heard, so any answer can be tied to the exact text
that produced it.
