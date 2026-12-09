#!/usr/bin/env python3
"""Read your messages straight from WhatsApp for Mac. No export needed.

WhatsApp Desktop for macOS keeps a local database (ChatStorage.sqlite). This script
copies it to a temporary folder, opens the copy read-only and yields text messages.
Your own messages are marked as author "Me". Runs fully offline.

Usage:
  WLM_READ_WHATSAPP_DB=1 python3 parse_whatsapp_mac.py --out ~/.write-like-me/messages.jsonl \
      --baseline-out ~/.write-like-me/style/partners.json

Reading the database needs explicit consent: set WLM_READ_WHATSAPP_DB=1.

Options specific to this source (environment variables, to keep the shared CLI):
  WLM_READ_WHATSAPP_DB=1  required: you agree to read your WhatsApp database
  WLM_INCLUDE_GROUPS=1    also read group chats (default: only 1:1 chats)
  WLM_SINCE=2025-01-01    only messages from this date on

The copy of the database lives in a private temporary folder (0700) and is deleted
when the script ends.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import run_cli  # noqa: E402

DEFAULT_DB = Path.home() / "Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite"
APPLE_EPOCH = 978307200  # 2001-01-01 in Unix time
PRIVATE, GROUP = 0, 1

QUERY = """
SELECT m.ZISFROMME, m.ZTEXT, m.ZMESSAGEDATE, m.ZCHATSESSION, s.ZSESSIONTYPE,
       COALESCE(g.ZCONTACTNAME, g.ZFIRSTNAME, m.ZPUSHNAME, s.ZPARTNERNAME, 'Other')
FROM ZWAMESSAGE m
JOIN ZWACHATSESSION s ON s.Z_PK = m.ZCHATSESSION
LEFT JOIN ZWAGROUPMEMBER g ON g.Z_PK = m.ZGROUPMEMBER
WHERE m.ZMESSAGETYPE = 0 AND m.ZTEXT IS NOT NULL AND s.ZSESSIONTYPE IN (?, ?)
  AND m.ZMESSAGEDATE >= ?
ORDER BY m.ZCHATSESSION, m.ZMESSAGEDATE
"""


def load(path: Path):
    if not path.exists():
        sys.exit(f"WhatsApp database not found at {path}. Is WhatsApp for Mac installed and synced?")
    if os.environ.get("WLM_READ_WHATSAPP_DB") != "1":
        sys.exit("This reads all your WhatsApp chats from the local database. "
                 "Set WLM_READ_WHATSAPP_DB=1 to confirm.")
    types = (PRIVATE, GROUP) if os.environ.get("WLM_INCLUDE_GROUPS") == "1" else (PRIVATE, PRIVATE)
    since = os.environ.get("WLM_SINCE")
    since_apple = (datetime.fromisoformat(since).replace(tzinfo=timezone.utc).timestamp() - APPLE_EPOCH) if since else -1e12
    with tempfile.TemporaryDirectory() as tmp:
        # Copy first: the live file is locked by WhatsApp and must never be modified.
        for suffix in ("", "-wal", "-shm"):
            src = Path(str(path) + suffix)
            if src.exists():
                shutil.copy2(src, Path(tmp) / (path.name + suffix))
        con = sqlite3.connect(f"file:{Path(tmp) / path.name}?mode=ro", uri=True)
        try:
            for from_me, text, date, chat, _stype, name in con.execute(QUERY, (*types, since_apple)):
                ts = datetime.fromtimestamp((date or 0) + APPLE_EPOCH, tz=timezone.utc)
                yield {"date": ts.date().isoformat(), "time": ts.strftime("%H:%M:%S"),
                       "author": "Me" if from_me else (name or "Other"), "text": text, "chat": str(chat),
                       "ts": ts.timestamp()}
        finally:
            con.close()


if __name__ == "__main__":
    sys.exit(run_cli(load, __doc__, default_export=DEFAULT_DB, default_me="Me"))
