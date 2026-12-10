#!/usr/bin/env python3
"""Parse a WhatsApp chat export (_chat.txt) into JSONL.

Runs fully offline and makes no network calls.

Supports the common export formats:
  iOS:      [09.12.26, 14:03:11] Name: text
  Android:  09.12.26, 14:03 - Name: text
  US:       12/9/26, 2:03 PM - Name: text

Usage:
  python3 parse_whatsapp.py _chat.txt --list-authors
  python3 parse_whatsapp.py _chat.txt --me "Your Name" --out messages.jsonl
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import run_cli  # noqa: E402

# Invisible marks WhatsApp puts into exports.
INVISIBLE = dict.fromkeys(map(ord, "‎‏‪‬﻿"), None)

HEADER = re.compile(
    r"^\[?(?P<date>\d{1,4}[./-]\d{1,2}[./-]\d{2,4}),?\s+"
    r"(?P<time>\d{1,2}[:.]\d{2}(?:[:.]\d{2})?(?:\s?(?:[APap]\.?\s?[Mm]\.?|Ö[ÖS]|öö|ös))?)\]?"
    r"(?:\s+-|\s*)\s*(?P<author>[^:]{1,80}?):\s(?P<text>.*)$"
)


def parse(lines):
    """Yield dicts {date, time, author, text}. Continuation lines are appended."""
    current = None
    for raw in lines:
        line = raw.rstrip("\n").translate(INVISIBLE)
        m = HEADER.match(line)
        if m:
            if current:
                yield current
            current = {k: m.group(k).strip() for k in ("date", "time", "author", "text")}
        elif current is not None:
            current["text"] += "\n" + line
    if current:
        yield current


def load(path: Path):
    chat = path.parent.name if path.name == "_chat.txt" else path.stem
    with path.open(encoding="utf-8", errors="replace") as fh:
        for msg in parse(fh):
            msg["chat"] = chat
            yield msg


if __name__ == "__main__":
    sys.exit(run_cli(load, __doc__))
