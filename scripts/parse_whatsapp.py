#!/usr/bin/env python3
"""Parse a WhatsApp chat export (_chat.txt) into JSONL.

Runs fully offline. Nothing leaves your machine.

Supports the common export formats:
  iOS:      [09.12.26, 14:03:11] Name: text
  Android:  09.12.26, 14:03 - Name: text
  US:       12/9/26, 2:03 PM - Name: text

Usage:
  python3 parse_whatsapp.py _chat.txt --me "Your Name" --out messages.jsonl
  python3 parse_whatsapp.py _chat.txt --list-authors
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

# Invisible marks WhatsApp puts into exports.
INVISIBLE = dict.fromkeys(map(ord, "‎‏‪‬﻿"), None)

HEADER = re.compile(
    r"^\[?(?P<date>\d{1,4}[./-]\d{1,2}[./-]\d{2,4}),?\s+"
    r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap]\.?\s?[Mm]\.?)?)\]?"
    r"(?:\s+-|\s*)\s*(?P<author>[^:]{1,80}?):\s(?P<text>.*)$"
)

# Placeholders and system lines that carry no style signal.
SKIP_PATTERNS = [
    r"<(Medien|Media) (ausgeschlossen|omitted)>",
    r"^(image|video|audio|sticker|GIF|document) omitted$",
    r"^(Bild|Video|Audio|Sticker|GIF|Dokument) weggelassen$",
    r"(Diese Nachricht wurde gelöscht|This message was deleted|Du hast diese Nachricht gelöscht|You deleted this message)",
    r"^<(Diese Nachricht wurde bearbeitet|This message was edited)>$",
    r"Ende-zu-Ende-verschlüsselt|end-to-end encrypted",
    r"^(Verpasster|Missed) (Sprachanruf|Videoanruf|voice call|video call)",
    r"^null$",
]
SKIP = re.compile("|".join(SKIP_PATTERNS), re.IGNORECASE)
EDITED = re.compile(r"\s*<(Diese Nachricht wurde bearbeitet|This message was edited)>\s*$")

REDACTIONS = [
    (re.compile(r"https?://\S+"), "<link>"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(r"(?<!\w)\+?\d[\d \-/()]{7,}\d"), "<phone>"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}\b"), "<iban>"),
]


def redact(text: str) -> str:
    for pattern, repl in REDACTIONS:
        text = pattern.sub(repl, text)
    return text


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


def clean(messages, keep_raw: bool):
    for msg in messages:
        text = EDITED.sub("", msg["text"]).strip()
        if not text or SKIP.search(text):
            continue
        msg["text"] = text if keep_raw else redact(text)
        yield msg


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", nargs="+", type=Path, help="one or more _chat.txt files")
    ap.add_argument("--me", help="your display name exactly as it appears in the export")
    ap.add_argument("--out", type=Path, help="output JSONL (default: stdout)")
    ap.add_argument("--list-authors", action="store_true", help="print authors with message counts and exit")
    ap.add_argument("--baseline-out", type=Path,
                    help="write aggregated stats of your chat partners (numbers only, no text) "
                         "so style_stats.py can show what is distinctive about you")
    ap.add_argument("--keep-raw", action="store_true", help="do not redact links, emails, phone numbers, IBANs")
    args = ap.parse_args(argv)

    messages = []
    for path in args.export:
        with path.open(encoding="utf-8", errors="replace") as fh:
            for msg in clean(parse(fh), args.keep_raw):
                msg["chat"] = path.parent.name if path.name == "_chat.txt" else path.stem
                messages.append(msg)

    if args.list_authors:
        for author, n in Counter(m["author"] for m in messages).most_common():
            print(f"{n:6d}  {author}")
        return 0

    if not args.me:
        ap.error("--me is required (use --list-authors to see the names in the export)")

    authors = {m["author"] for m in messages}
    if args.me not in authors:
        print(f"Name {args.me!r} not found. Authors: {sorted(authors)}", file=sys.stderr)
        return 2

    if args.baseline_out:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from style_stats import compute  # noqa: E402
        others = [m for m in messages if m["author"] != args.me]
        args.baseline_out.write_text(json.dumps(compute(others), ensure_ascii=False, indent=2), encoding="utf-8")

    out = args.out.open("w", encoding="utf-8") if args.out else sys.stdout
    try:
        for i, msg in enumerate(messages):
            msg["from_me"] = msg["author"] == args.me
            # Context for few-shots: the previous message from someone else.
            prev = messages[i - 1] if i else None
            if msg["from_me"] and prev and prev["author"] != args.me and prev["chat"] == msg["chat"]:
                msg["reply_to"] = prev["text"]
        mine = 0
        for msg in messages:
            if not msg["from_me"]:
                continue  # third-party messages only survive as reply context
            mine += 1
            msg.pop("author")
            out.write(json.dumps(msg, ensure_ascii=False) + "\n")
    finally:
        if args.out:
            out.close()

    print(f"{len(messages)} messages parsed, {mine} from you written.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
