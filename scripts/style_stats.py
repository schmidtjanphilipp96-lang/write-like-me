#!/usr/bin/env python3
"""Measure your writing style and pick few-shot examples.

Reads the JSONL from parse_whatsapp.py and writes:
  - stats.json     measurable habits (length, emojis, punctuation, openers ...)
  - examples.jsonl a diverse set of real reply pairs for few-shot prompting

Numbers beat adjectives: "median 9 words, 0.4 emojis per message,
no full stop at the end in 81 %" steers a model better than "casual".

Usage:
  python3 style_stats.py messages.jsonl --outdir style/ [--examples 40]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

EMOJI = re.compile(
    "[\U0001F300-\U0001F3FA\U0001F400-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]"
)
# Skin tones, variation selectors and joiners belong to the emoji before them.
MODIFIERS = re.compile("[\U0001F3FB-\U0001F3FF\uFE0E\uFE0F\u200D]")
PLACEHOLDER = re.compile(r"<(link|email|phone|iban|code)>")
WORD = re.compile(r"\w+", re.UNICODE)


def pct(n: int, total: int) -> float:
    return round(100 * n / total, 1) if total else 0.0


def first_words(text: str, n: int = 2) -> str:
    return " ".join(WORD.findall(PLACEHOLDER.sub("", text).lower())[:n])


def ending(text: str) -> str:
    """How a message ends: punctuation mark, emoji, or no punctuation at all."""
    t = MODIFIERS.sub("", PLACEHOLDER.sub("", text)).rstrip()
    if not t:
        return "other"
    last = t[-1]
    if EMOJI.match(last):
        return "emoji"
    if last in ".?!":
        return {".": "full stop", "?": "question mark", "!": "exclamation mark"}[last]
    if last.isalnum():
        return "no punctuation"
    return "other"


def compute(msgs: list[dict]) -> dict:
    texts = [MODIFIERS.sub("", m["text"]) for m in msgs]
    total = len(texts)
    words = [len(WORD.findall(t)) for t in texts]
    emojis = Counter(e for t in texts for e in EMOJI.findall(t))
    endings = Counter(ending(t) for t in texts)
    openers = Counter(w for w in (first_words(t) for t in texts) if w)
    lower_start = sum(1 for t in texts if t[:1].islower())
    multi_line = sum(1 for t in texts if "\n" in t)
    laughs = Counter(m.group(0).lower() for t in texts for m in re.finditer(r"\b(?:ha){2,}\b|\bhehe+\b|\blol\b|\bxd\b", t, re.I))

    return {
        "messages": total,
        "words_median": statistics.median(words) if words else 0,
        "words_p90": sorted(words)[int(0.9 * (total - 1))] if words else 0,
        "share_one_liner_under_6_words": pct(sum(w < 6 for w in words), total),
        "emojis_per_message": round(sum(emojis.values()) / total, 2) if total else 0,
        "top_emojis": emojis.most_common(10),
        "message_endings": {k: pct(v, total) for k, v in endings.most_common()},
        "share_starting_lowercase": pct(lower_start, total),
        "share_multi_line": pct(multi_line, total),
        "share_question": pct(sum("?" in t for t in texts), total),
        "share_exclamation": pct(sum("!" in t for t in texts), total),
        "laughter": laughs.most_common(5),
        "top_openers": openers.most_common(15),
    }


SCALARS = ["words_median", "share_one_liner_under_6_words", "emojis_per_message", "share_starting_lowercase",
           "share_multi_line", "share_question", "share_exclamation"]


def contrast(me: dict, others: dict) -> dict:
    """What sets you apart from the people you write with. Only these traits are style;
    everything you share with your partners is just how the chat medium works."""
    out = {}
    for key in SCALARS:
        a, b = me.get(key, 0), others.get(key, 0)
        if b and (a / b >= 1.5 or a / b <= 0.67) or (not b and a):
            out[key] = {"you": a, "partners": b}
    mine = {e for e, _ in me.get("top_emojis", [])}
    theirs = {e for e, _ in others.get("top_emojis", [])}
    out["emojis_only_you_use"] = sorted(mine - theirs)
    return out


BASELINE_KEYS = SCALARS + ["messages", "words_p90"]


def baseline(msgs: list[dict]) -> dict:
    """Partner statistics: numbers and emoji counts only. No words, no names, no text."""
    full = compute(msgs)
    out = {k: full[k] for k in BASELINE_KEYS if k in full}
    out["top_emojis"] = full["top_emojis"]
    out["message_endings"] = full["message_endings"]
    return out


def pick_examples(msgs: list[dict], k: int, seed: int) -> list[dict]:
    """Stratify by length so short and long replies are both represented."""
    pairs = [m for m in msgs if m.get("reply_to") and 2 <= len(m["text"]) <= 600]
    rnd = random.Random(seed)
    buckets: dict[str, list] = {"short": [], "mid": [], "long": []}
    for m in pairs:
        n = len(WORD.findall(m["text"]))
        buckets["short" if n < 6 else "mid" if n < 25 else "long"].append(m)
    quota = {"short": 0.4, "mid": 0.4, "long": 0.2}
    chosen = []
    for name, items in buckets.items():
        rnd.shuffle(items)
        chosen += items[: max(1, int(k * quota[name]))] if items else []
    rnd.shuffle(chosen)
    return [{"incoming": m["reply_to"], "reply": m["text"]} for m in chosen[:k]]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("messages", type=Path)
    ap.add_argument("--outdir", type=Path, default=Path("style"))
    ap.add_argument("--examples", type=int, default=40)
    ap.add_argument("--baseline", type=Path, help="partner stats from parse_whatsapp.py --baseline-out")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)

    from common import private_files
    private_files()
    msgs, broken = [], 0
    for line in args.messages.open(encoding="utf-8"):
        if not line.strip():
            continue
        try:
            msgs.append(json.loads(line))
        except json.JSONDecodeError:
            broken += 1  # never echo the line: it may contain private text
    if broken:
        print(f"Skipped {broken} unreadable lines.")
    msgs = [m for m in msgs if m.get("from_me", True)]
    if len(msgs) < 50:
        print(f"Warning: only {len(msgs)} own messages. Aim for 300+ for a stable profile.")

    args.outdir.mkdir(parents=True, exist_ok=True)
    stats = compute(msgs)
    if args.baseline and args.baseline.exists():
        stats["distinctive_vs_partners"] = contrast(stats, json.loads(args.baseline.read_text(encoding="utf-8")))
    (args.outdir / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    examples = pick_examples(msgs, args.examples, args.seed)
    with (args.outdir / "examples.jsonl").open("w", encoding="utf-8") as fh:
        for ex in examples:
            fh.write(json.dumps(ex, ensure_ascii=False) + "\n")
    print(f"stats.json and {len(examples)} examples written to {args.outdir}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
