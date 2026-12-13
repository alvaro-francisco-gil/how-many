#!/usr/bin/env python3
"""The voice of How Many?: send it the whole book, record what it says.

  voice.py book                  fetch the book from Drive into book/ (never committed)
  voice.py ask <voice>           print one answer, record nothing
  voice.py tasting               every voice answers; blind files A, B, C... in tasting/<date>/
  voice.py speak <voice>         one answer, recorded in exchanges/

Each call is one shot: voice/system.md plus the book as it stands, nothing else.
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
import tempfile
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
OPENROUTER_KEY = Path.home() / ".config" / "how-many" / "openrouter.json"
SILENCE = "—"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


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


def ollama(body: dict) -> dict:
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=1800))["message"]


def call(name: str, cfg: dict, system: str, text: str) -> tuple[str, str, dict]:
    """Returns (answer, thinking, settings). Thinking is on for every voice that has it."""
    v, s = cfg["voices"][name], cfg["settings"]
    messages = [{"role": "system", "content": system}, {"role": "user", "content": text}]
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
        key = json.loads(OPENROUTER_KEY.read_text())["api_key"]
        body = {"model": v["model"], "temperature": s["temperature"], "reasoning": {"enabled": True},
                "messages": messages}
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        out = json.load(urllib.request.urlopen(req, timeout=600))
        msg = out["choices"][0]["message"]
        return msg["content"], msg.get("reasoning") or "", {"temperature": s["temperature"], "served_by": out.get("provider")}
    if v["provider"] == "claude":
        # Claude Code headless with its own prompt replaced and everything else off:
        # no tools, no settings, no MCP, no skills, run from an empty folder.
        # Its thinking comes back summarised, not word for word.
        cmd = ["claude", "-p", "--model", v["model"], "--effort", "high", "--system-prompt", system,
               "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands",
               "--settings", json.dumps({"alwaysThinkingEnabled": True, "showThinkingSummaries": True}),
               "--no-session-persistence", "--output-format", "stream-json", "--verbose"]
        with tempfile.TemporaryDirectory() as empty:
            out = subprocess.run(cmd, input=text, capture_output=True, text=True, cwd=empty, check=True)
        thinking, answer = [], ""
        for line in out.stdout.splitlines():
            event = json.loads(line)
            if event.get("type") == "assistant":
                thinking += [b["thinking"] for b in event["message"]["content"] if b.get("type") == "thinking"]
            elif event.get("type") == "result":
                answer = event["result"]
        return answer, "\n\n".join(thinking), {"harness": "claude -p: own system prompt; no tools, settings, MCP or skills; empty folder; thinking summarised"}
    raise SystemExit(f"unknown provider {v['provider']}")


def record(name: str, cfg: dict, system: str, text: str, answer: str, thinking: str, extra: dict,
           voice_shown: bool = True) -> str:
    v = cfg["voices"][name]
    head = {"date": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "system_sha256": sha(system), "book_sha256": sha(text), "book_words": len(text.split())}
    if voice_shown:
        head = {"voice": name, "provider": v["provider"], "model": v["model"], **extra, **head}
    front = "\n".join(f"{k}: {json.dumps(val, ensure_ascii=False)}" for k, val in head.items())
    body = "*(silence)*" if answer.strip() == SILENCE else answer.strip()
    inner = f"\n\n## Thinking\n\n{thinking.strip()}\n" if thinking.strip() else ""
    return f"---\n{front}\n---\n\n{body}\n{inner}"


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
    if a.cmd == "ask":
        answer, thinking, _ = call(a.voice, cfg, system, text)
        print(f"{thinking}\n\n---\n\n{answer}" if thinking else answer)
    elif a.cmd == "speak":
        answer, thinking, extra = call(a.voice, cfg, system, text)
        day = dt.date.today().isoformat()
        n = len(list((ROOT / "exchanges").glob(f"{day}-*.md"))) + 1
        path = ROOT / "exchanges" / f"{day}-{n:02d}.md"
        path.write_text(record(a.voice, cfg, system, text, answer, thinking, extra))
        print(path.relative_to(ROOT))
    elif a.cmd == "tasting":
        names = a.only or list(cfg["voices"])
        random.shuffle(names)
        folder = ROOT / "tasting" / dt.date.today().isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        key = {}
        for letter, name in zip("ABCDEFGH", names):
            try:
                answer, thinking, extra = call(name, cfg, system, text)
            except Exception as e:  # one voice failing should not stop the others
                print(f"{name}: failed ({e})", file=sys.stderr)
                continue
            (folder / f"{letter}.md").write_text(record(name, cfg, system, text, answer, thinking, extra, voice_shown=False))
            key[letter] = {"voice": name, **cfg["voices"][name], **extra}
            print(f"{letter} done", file=sys.stderr)
        (folder / "key.json").write_text(json.dumps(key, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
