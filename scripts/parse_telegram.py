#!/usr/bin/env python3
"""Parse a Telegram Desktop export (result.json) into JSONL.

Runs fully offline. Nothing leaves your machine.

Export in Telegram Desktop: Settings → Advanced → Export Telegram data →
"Personal chats" (and/or groups), format "Machine-readable JSON", no media.
Single-chat exports (chat → ⋮ → Export chat history, JSON) work too.

Usage:
  python3 parse_telegram.py result.json --list-authors
  python3 parse_telegram.py result.json --me "Your Name" --out messages.jsonl
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import run_cli  # noqa: E402


def flatten(text) -> str:
    """Telegram stores formatted text as a list of plain strings and entity dicts."""
    if isinstance(text, str):
        return text
    return "".join(part if isinstance(part, str) else part.get("text", "") for part in text)


def chats(data: dict):
    if "messages" in data:  # single-chat export
        yield data
    for chat in data.get("chats", {}).get("list", []):  # full account export
        yield chat


def load(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    for chat in chats(data):
        name = str(chat.get("id", chat.get("name", "chat")))
        for m in chat.get("messages", []):
            if m.get("type") != "message" or "from" not in m:
                continue
            if any(k in m for k in ("photo", "file", "sticker_emoji", "media_type")) and not flatten(m.get("text", "")):
                continue
            date, _, time = m.get("date", "").partition("T")
            msg = {"date": date, "time": time, "author": m.get("from") or "", "text": flatten(m.get("text", "")), "chat": name}
            if m.get("date_unixtime"):
                msg["ts"] = int(m["date_unixtime"])
            yield msg


if __name__ == "__main__":
    sys.exit(run_cli(load, __doc__))
