#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = ["anthropic"]
# ///
"""The voice of How Many?: send it the whole book, record what it says.

  voice.py book                  fetch the book from Drive into book/ (never committed)
  voice.py ask <voice>           print one answer, record nothing
  voice.py tasting               every voice answers; blind files A, B, C... in tasting/<date>/
  voice.py speak <voice>         one answer, recorded in exchanges/; its notes go to its notebook

Each call is one shot: voice/system.md, then the book as it stands, then the voice's
notebook. Nothing else. Thinking is on for every voice that has it, and recorded.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import random
import re
import subprocess
import sys
import tomllib
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
DOCX = BOOK_DIR / "how_many.docx"
TEXT = BOOK_DIR / "how_many.txt"
DRIVE = "drive-powervaro:Books/how_many.docx"
SYSTEM = ROOT / "voice" / "system.md"
NOTEBOOK = ROOT / "voice" / "notebook.md"
KEYS = Path.home() / ".config" / "how-many"
SILENCE = "—"
NOTE = re.compile(r"<notebook>(.*?)</notebook>", re.S)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def key(name: str) -> str:
    return json.loads((KEYS / f"{name}.json").read_text())["api_key"]


def fetch_book() -> str:
    BOOK_DIR.mkdir(exist_ok=True)
    subprocess.run(["rclone", "copyto", DRIVE, str(DOCX)], check=True)
    xml = zipfile.ZipFile(DOCX).read("word/document.xml").decode()
    paras = re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S)
    lines = [html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))) for p in paras]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"
    TEXT.write_text(text)
    return text


def book() -> str:
    return TEXT.read_text() if TEXT.exists() else fetch_book()


def config() -> dict:
    return tomllib.loads((ROOT / "voices.toml").read_text())


def prompt(text: str, notebook: str) -> str:
    return f"{text}\n\n---\n\nYour notebook:\n\n{notebook.strip() or '(empty)'}\n"


def ollama(body: dict) -> dict:
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=1800))["message"]


def call(name: str, cfg: dict, system: str, user: str) -> tuple[str, str, dict]:
    """Returns (reply, thinking, settings)."""
    v, s = cfg["voices"][name], cfg["settings"]
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    if v["provider"] == "ollama":
        body = {"model": v["model"], "stream": False, "think": True, "messages": messages,
                "options": {"temperature": s["temperature"], "seed": s["seed"], "num_ctx": s["num_ctx"]}}
        try:
            msg = ollama(body)
        except urllib.error.HTTPError as e:
            if e.code != 400:
                raise
            body["think"] = False  # a model without thinking refuses the flag
            msg = ollama(body)
        return msg["content"], msg.get("thinking", ""), {"temperature": s["temperature"], "seed": s["seed"]}
    if v["provider"] == "openrouter":
        body = {"model": v["model"], "temperature": s["temperature"], "reasoning": {"enabled": True},
                "messages": messages}
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {key('openrouter')}"})
        out = json.load(urllib.request.urlopen(req, timeout=600))
        msg = out["choices"][0]["message"]
        return msg["content"], msg.get("reasoning") or "", {"temperature": s["temperature"], "served_by": out.get("provider")}
    if v["provider"] == "anthropic":
        import anthropic

        # No refusal fallbacks on purpose: a different model must never speak as this voice.
        client = anthropic.Anthropic(api_key=key("anthropic"))
        with client.messages.stream(
            model=v["model"], max_tokens=64000, system=system,
            thinking={"type": "adaptive", "display": "summarized"},
            output_config={"effort": s["effort"]},
            messages=[{"role": "user", "content": user}],
        ) as stream:
            msg = stream.get_final_message()
        if msg.stop_reason == "refusal":
            return f"*(refused: {msg.stop_details.category if msg.stop_details else 'no category'})*", "", {}
        reply = "".join(b.text for b in msg.content if b.type == "text")
        thinking = "\n\n".join(b.thinking for b in msg.content if b.type == "thinking" and b.thinking)
        return reply, thinking, {"effort": s["effort"], "thinking": "summarised by the API"}
    raise SystemExit(f"unknown provider {v['provider']}")


def record(name: str, cfg: dict, system: str, text: str, notebook: str, reply: str, thinking: str,
           extra: dict, voice_shown: bool = True) -> str:
    v = cfg["voices"][name]
    head = {"date": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "system_sha256": sha(system), "book_sha256": sha(text), "book_words": len(text.split()),
            "notebook_sha256": sha(notebook)}
    if voice_shown:
        head = {"voice": name, "provider": v["provider"], "model": v["model"], **extra, **head}
    front = "\n".join(f"{k}: {json.dumps(val, ensure_ascii=False)}" for k, val in head.items())
    words = NOTE.sub("", reply).strip()
    out = f"---\n{front}\n---\n\n{'*(silence)*' if words in ('', SILENCE) else words}\n"
    notes = [n.strip() for n in NOTE.findall(reply)]
    if notes:
        out += "\n## Notebook\n\n" + "\n\n".join(notes) + "\n"
    if thinking.strip():
        out += f"\n## Thinking\n\n{thinking.strip()}\n"
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("book")
    sub.add_parser("ask").add_argument("voice")
    sub.add_parser("speak").add_argument("voice")
    t = sub.add_parser("tasting")
    t.add_argument("--only", nargs="*", help="voices to include (default: all)")
    a = p.parse_args()

    if a.cmd == "book":
        text = fetch_book()
        print(f"{len(text.split())} words, sha256 {sha(text)}")
        return
    cfg, system, text = config(), SYSTEM.read_text(), book()
    notebook = NOTEBOOK.read_text() if NOTEBOOK.exists() else ""
    user = prompt(text, notebook)
    if a.cmd == "ask":
        reply, thinking, _ = call(a.voice, cfg, system, user)
        print(f"{thinking}\n\n---\n\n{reply}" if thinking else reply)
    elif a.cmd == "speak":
        reply, thinking, extra = call(a.voice, cfg, system, user)
        day = dt.date.today().isoformat()
        n = len(list((ROOT / "exchanges").glob(f"{day}-*.md"))) + 1
        path = ROOT / "exchanges" / f"{day}-{n:02d}.md"
        path.write_text(record(a.voice, cfg, system, text, notebook, reply, thinking, extra))
        notes = [n.strip() for n in NOTE.findall(reply)]
        if notes:
            NOTEBOOK.write_text(notebook + f"\n## {day}\n\n" + "\n\n".join(notes) + "\n")
        print(path.relative_to(ROOT))
    elif a.cmd == "tasting":
        # Every candidate hears the same thing; notes written here are recorded, never kept.
        names = a.only or list(cfg["voices"])
        random.shuffle(names)
        folder = ROOT / "tasting" / dt.date.today().isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        keyfile = {}
        for letter, name in zip("ABCDEFGH", names):
            try:
                reply, thinking, extra = call(name, cfg, system, user)
            except Exception as e:  # one voice failing should not stop the others
                print(f"{name}: failed ({e})", file=sys.stderr)
                continue
            (folder / f"{letter}.md").write_text(
                record(name, cfg, system, text, notebook, reply, thinking, extra, voice_shown=False))
            keyfile[letter] = {"voice": name, **cfg["voices"][name], **extra}
            print(f"{letter} done", file=sys.stderr)
        (folder / "key.json").write_text(json.dumps(keyfile, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
