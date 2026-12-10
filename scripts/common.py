"""Shared helpers: redaction, filtering and the command-line flow for all parsers."""
from __future__ import annotations

import argparse
import hashlib
import os
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Callable, Iterable

# Placeholders and system lines that carry no style signal.
SKIP_PATTERNS = [
    r"<(Medien|Media) (ausgeschlossen|omitted)>|<Medya dahil edilmedi>",
    r"^(image|video|audio|sticker|GIF|document) omitted$",
    r"^(Bild|Video|Audio|Sticker|GIF|Dokument) weggelassen$",
    r"^(görüntü|video|ses|çıkartma|GIF|belge) dahil edilmedi$",
    r"(Diese Nachricht wurde gelöscht|This message was deleted|Du hast diese Nachricht gelöscht|You deleted this message|Bu mesaj silindi|Bu mesajı sildiniz)",
    r"^<(Diese Nachricht wurde bearbeitet|This message was edited|Bu mesaj düzenlendi)>$",
    r"Ende-zu-Ende-verschlüsselt|end-to-end encrypted|uçtan uca şifrelidir",
    r"^(Verpasster|Missed) (Sprachanruf|Videoanruf|voice call|video call)",
    r"^Cevapsız (sesli|görüntülü) arama",
    r"^null$",
]
SKIP = re.compile("|".join(SKIP_PATTERNS), re.IGNORECASE)
EDITED = re.compile(r"\s*<(Diese Nachricht wurde bearbeitet|This message was edited|Bu mesaj düzenlendi)>\s*$")

REDACTIONS = [
    # Order matters: specific patterns first, the broad phone rule late.
    # Secrets after a keyword: "pw: hunter2", "Passwort hunter2".
    (re.compile(r"(?i)\b(pw|pwd|pass(?:wort|word)?|kennwort)\b(\s*[:=]?\s*)\S+"), r"\1\2<secret>"),
    # Weaker keywords only with ":"/"=" or a value that contains a digit ("PIN 1234", not "code den").
    (re.compile(r"(?i)\b(pin|puk|tan|otp|code|login)\b(\s*[:=]\s*\S+|\s+(?=\S*\d)\S+)"), r"\1 <secret>"),
    # API keys and tokens: known prefixes or long mixed strings.
    (re.compile(r"\b(?:sk|pk|rk|ghp|gho|github_pat|xox[abpr]|AKIA|AIza)[-_A-Za-z0-9]{8,}"), "<secret>"),
    (re.compile(r"\b(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{24,}\b"), "<secret>"),
    # IBAN before numbers, otherwise the number rules eat its digits.
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"), "<iban>"),
    (re.compile(r"\b(?:\d[ -]?){12,18}\d\b"), "<card>"),
    (re.compile(r"(?:https?://|www\.)\S+", re.I), "<link>"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(r"\b[\w-]+\.(?:com|de|org|net|io|ai|app|me|co|at|ch|eu|info|biz|dev|ly|gl|gg|tv)(?:/\S*)?\b", re.I), "<link>"),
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
REPLY_CONTEXT_CHARS = 160  # keep only the start of the other person's message


def private_files() -> None:
    """Everything this tool writes is readable by the current user only (0600 / 0700)."""
    os.umask(0o077)


def chat_id(name: str) -> str:
    """Folder and file names often carry a contact's name. Store a short hash instead."""
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:10]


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
                    help="write aggregated numbers about your chat partners (no text, no names) "
                         "so style_stats.py can show what is distinctive about you")
    ap.add_argument("--keep-raw", action="store_true", help="do not redact (not recommended)")
    ap.add_argument("--no-context", action="store_true",
                    help="do not keep the message you replied to (no text from other people at all)")
    args = ap.parse_args(argv)
    private_files()
    if args.keep_raw:
        print("Warning: --keep-raw writes passwords, numbers and links unredacted.", file=sys.stderr)

    messages = []
    for path in args.export:
        for msg in clean(loader(path), args.keep_raw):
            msg["chat"] = chat_id(str(msg.get("chat", "")))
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
        from style_stats import baseline  # same directory
        others = [m for m in messages if m["author"] != args.me]
        args.baseline_out.parent.mkdir(parents=True, exist_ok=True)
        args.baseline_out.write_text(json.dumps(baseline(others), ensure_ascii=False, indent=2), encoding="utf-8")

    for i, msg in enumerate(messages):
        msg["from_me"] = msg["author"] == args.me
        prev = messages[i - 1] if i else None
        # Context for few-shots: the message from someone else the user answered.
        if msg["from_me"] and prev and prev["author"] != args.me and prev["chat"] == msg["chat"] \
                and close_in_time(prev, msg) and not args.no_context:
            msg["reply_to"] = prev["text"][:REPLY_CONTEXT_CHARS]

    mine = 0
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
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
