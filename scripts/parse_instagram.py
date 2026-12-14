#!/usr/bin/env python3
"""Parse Instagram DM JSON from Download your information into JSONL.

Runs fully offline and makes no network calls. Pass a single message_1.json
or its thread folder to include all pages. Dates and times are UTC.

Usage:
  python3 parse_instagram.py messages/inbox/thread/message_1.json --list-authors
  python3 parse_instagram.py messages/inbox/thread --me "Your Name" --out messages.jsonl
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import run_cli  # noqa: E402


def decode(text: str) -> str:
    """Some exports store each UTF-8 byte as a Latin-1 character."""
    try:
        return text.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return text  # already Unicode


def load(path: Path):
    pages = sorted(path.glob("message_[0-9]*.json")) if path.is_dir() else [path]
    rows = []
    for page in pages:
        data = json.loads(page.read_text(encoding="utf-8"))
        # Titles can repeat. Keep separate threads separate even without thread_path.
        chat = data.get("thread_path") or str(path.resolve())
        for msg in data.get("messages", []):
            author, text = msg.get("sender_name"), msg.get("content")
            ms = msg.get("timestamp_ms")
            if msg.get("is_unsent") or not isinstance(ms, int):
                continue
            if not isinstance(author, str) or not author or not isinstance(text, str) or not text:
                continue
            rows.append((ms, author, text, chat))

    # Pages arrive newest first. Order across pages before run_cli pairs replies.
    rows.sort(key=lambda row: row[0])
    for ms, author, text, chat in rows:
        when = datetime.fromtimestamp(ms // 1000, timezone.utc)
        yield {"date": when.date().isoformat(), "time": when.time().isoformat(), "ts": ms / 1000,
               "author": decode(author), "text": decode(text), "chat": chat}


if __name__ == "__main__":
    sys.exit(run_cli(load, __doc__))
