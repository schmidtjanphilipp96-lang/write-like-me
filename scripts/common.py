"""Shared helpers: redaction, filtering and the command-line flow for all parsers."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Callable, Iterable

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
    # IBAN before phone numbers, otherwise the phone rule eats its digits.
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"), "<iban>"),
    (re.compile(r"https?://\S+"), "<link>"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(r"(?<!\w)\+?\d[\d \-/()]{7,}\d"), "<phone>"),
    # Voucher codes, tracking numbers, one-time codes: 8+ capitals/digits with at least one digit.
    (re.compile(r"\b(?=[A-Z0-9]*\d)[A-Z0-9]{8,}\b"), "<code>"),
]


def redact(text: str) -> str:
    for pattern, repl in REDACTIONS:
        text = pattern.sub(repl, text)
    return text


def clean(messages, keep_raw: bool):
    for msg in messages:
        text = EDITED.sub("", msg["text"]).strip()
        if not text or SKIP.search(text):
            continue
        msg["text"] = text if keep_raw else redact(text)
        yield msg



REPLY_WINDOW_SECONDS = 30 * 60


def close_in_time(prev: dict, msg: dict) -> bool:
    """A real reply follows within 30 minutes. Without timestamps (text exports) we keep the pair."""
    if "ts" not in prev or "ts" not in msg:
        return True
    return 0 <= msg["ts"] - prev["ts"] <= REPLY_WINDOW_SECONDS


Loader = Callable[[Path], Iterable[dict]]


def run_cli(loader: Loader, doc: str, argv=None, default_export: Path | None = None, default_me: str | None = None) -> int:
    """Common CLI: list authors, keep only the user's messages, add reply context, write JSONL."""
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", nargs="*" if default_export else "+", type=Path,
                    default=[default_export] if default_export else None, help="one or more export files")
    ap.add_argument("--me", default=default_me, help="your display name exactly as it appears in the export")
    ap.add_argument("--out", type=Path, help="output JSONL (default: stdout)")
    ap.add_argument("--list-authors", action="store_true", help="print authors with message counts and exit")
    ap.add_argument("--baseline-out", type=Path,
                    help="write aggregated stats of your chat partners (numbers only, no text) "
                         "so style_stats.py can show what is distinctive about you")
    ap.add_argument("--keep-raw", action="store_true", help="do not redact links, emails, phone numbers, IBANs")
    args = ap.parse_args(argv)

    messages = []
    for path in args.export:
        messages.extend(clean(loader(path), args.keep_raw))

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
        from style_stats import compute  # same directory
        others = [m for m in messages if m["author"] != args.me]
        args.baseline_out.parent.mkdir(parents=True, exist_ok=True)
        args.baseline_out.write_text(json.dumps(compute(others), ensure_ascii=False, indent=2), encoding="utf-8")

    for i, msg in enumerate(messages):
        msg["from_me"] = msg["author"] == args.me
        prev = messages[i - 1] if i else None
        # Context for few-shots: the message from someone else the user answered.
        if msg["from_me"] and prev and prev["author"] != args.me and prev["chat"] == msg["chat"] \
                and close_in_time(prev, msg):
            msg["reply_to"] = prev["text"]

    mine = 0
    out = args.out.open("w", encoding="utf-8") if args.out else sys.stdout
    try:
        for msg in messages:
            if not msg["from_me"]:
                continue  # third-party messages only survive as reply context
            mine += 1
            out.write(json.dumps({k: v for k, v in msg.items() if k not in ("author", "ts")}, ensure_ascii=False) + "\n")
    finally:
        if args.out:
            out.close()

    print(f"{len(messages)} messages parsed, {mine} from you written.", file=sys.stderr)
    return 0
