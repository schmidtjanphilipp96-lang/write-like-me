#!/usr/bin/env python3
"""Parse an Instagram DM export (JSON) into JSONL.

Runs fully offline and makes no network calls.

Export in Instagram: Accounts Center → Your information and permissions →
Download your information → Messages, format "JSON", no media.

Instagram keeps DMs in messages/inbox/<thread>/message_1.json. Long threads are
split into message_2.json, ...; pass those files oldest page first so reply
context stays in order. Instagram stores messages newest first and escapes
UTF-8 as latin-1 (mojibake); both are undone here.

Usage:
  python3 parse_instagram.py messages/inbox/*/message_*.json --list-authors
  python3 parse_instagram.py messages/inbox/*/message_*.json --me "Your Name" --out messages.jsonl
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import run_cli  # noqa: E402


def unmojibake(text: str) -> str:
    """Instagram writes UTF-8 bytes as latin-1 characters ('GrÃ¼ÃŸe' for 'Grüße')."""
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def load(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    # The thread folder, not the title: titles are the chat partner's display name.
    chat = path.parent.name if path.name.startswith("message_") else path.stem
    msgs = [m for m in data.get("messages", []) if not m.get("is_unsent")]
    for m in sorted(msgs, key=lambda m: m.get("timestamp_ms", 0)):
        stamp = datetime.fromtimestamp(m.get("timestamp_ms", 0) / 1000)
        yield {
            "date": stamp.strftime("%Y-%m-%d"),
            "time": stamp.strftime("%H:%M:%S"),
            "author": unmojibake(m.get("sender_name", "")),
            "text": unmojibake(m.get("content", "")),
            "chat": chat,
            "ts": m.get("timestamp_ms", 0) // 1000,
        }


if __name__ == "__main__":
    sys.exit(run_cli(load, __doc__))
