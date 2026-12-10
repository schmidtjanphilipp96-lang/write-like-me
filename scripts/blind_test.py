#!/usr/bin/env python3
"""Blind test: can you tell your real reply from Claude's draft?

1. prepare  picks real reply pairs that are NOT in the few-shot set and writes
            tasks.jsonl (only the incoming message) and key.jsonl (your real reply).
2. Claude   reads tasks.jsonl and the profile, writes drafts.jsonl: {"id": .., "draft": ".."}
            It must not read key.jsonl.
3. quiz     shows each incoming message with two replies in random order. You pick the
            one you really sent. A hit rate near 50 % means the drafts pass as you.

  python3 scripts/blind_test.py prepare ~/.write-like-me/messages.jsonl \\
      --examples ~/.write-like-me/style/examples.jsonl --outdir ~/.write-like-me/blind
  python3 scripts/blind_test.py quiz ~/.write-like-me/blind

Runs offline. Files are readable by you only.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import private_files  # noqa: E402


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def prepare(args) -> int:
    msgs = read_jsonl(args.messages)
    used = set()
    if args.examples and args.examples.exists():
        used = {e.get("reply") for e in read_jsonl(args.examples)}
    pairs = [m for m in msgs if m.get("reply_to") and 2 <= len(m.get("text", "")) <= 300
             and m["text"] not in used and "<" not in m["text"]]
    if len(pairs) < args.n:
        print(f"only {len(pairs)} usable reply pairs, need {args.n}", file=sys.stderr)
        return 1
    random.Random(args.seed).shuffle(pairs)
    chosen = pairs[: args.n]
    args.outdir.mkdir(parents=True, exist_ok=True)
    write_jsonl(args.outdir / "tasks.jsonl", [{"id": i, "incoming": m["reply_to"]} for i, m in enumerate(chosen)])
    write_jsonl(args.outdir / "key.jsonl", [{"id": i, "real": m["text"]} for i, m in enumerate(chosen)])
    print(f"{args.n} tasks written to {args.outdir}/tasks.jsonl. Now let Claude write drafts.jsonl.")
    return 0


def verdict(rate: float) -> str:
    if rate <= 60:
        return "indistinguishable: the drafts pass as you"
    if rate <= 75:
        return "close: some drafts give themselves away"
    return "easy to tell apart: refine the profile and try again"


def quiz(args) -> int:
    d = args.dir
    key = {r["id"]: r["real"] for r in read_jsonl(d / "key.jsonl")}
    drafts = {r["id"]: r["draft"] for r in read_jsonl(d / "drafts.jsonl")}
    tasks = [t for t in read_jsonl(d / "tasks.jsonl") if t["id"] in key and t["id"] in drafts]
    if not tasks:
        print("no tasks with both a real reply and a draft", file=sys.stderr)
        return 1
    rnd = random.Random(args.seed)
    guesses = list(args.guesses) if args.guesses else None
    hits, log = 0, []
    for n, t in enumerate(tasks, 1):
        real_first = rnd.random() < 0.5
        a, b = (key[t["id"]], drafts[t["id"]]) if real_first else (drafts[t["id"]], key[t["id"]])
        if guesses is None:
            print(f"\n[{n}/{len(tasks)}] They wrote: {t['incoming']}\n  a) {a}\n  b) {b}")
            g = ""
            while g not in ("a", "b"):
                g = input("Which one did you really send? (a/b) ").strip().lower()
        else:
            g = guesses[n - 1] if n <= len(guesses) else "a"
        hit = (g == "a") == real_first
        hits += hit
        log.append({"id": t["id"], "hit": hit})
    rate = round(100 * hits / len(tasks), 1)
    (d / "result.json").write_text(json.dumps({"tasks": len(tasks), "hits": hits, "hit_rate": rate,
                                               "answers": log}, indent=1), encoding="utf-8")
    print(f"\nYou spotted your real reply {hits} of {len(tasks)} times ({rate} %): {verdict(rate)}.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("messages", type=Path)
    p.add_argument("--examples", type=Path, help="examples.jsonl, excluded from the test")
    p.add_argument("--outdir", type=Path, default=Path("blind"))
    p.add_argument("--n", type=int, default=20)
    p.add_argument("--seed", type=int, default=11)
    q = sub.add_parser("quiz")
    q.add_argument("dir", type=Path)
    q.add_argument("--seed", type=int, default=3)
    q.add_argument("--guesses", help="non-interactive answers, e.g. abba... (for tests)")
    args = ap.parse_args(argv)
    private_files()
    return prepare(args) if args.cmd == "prepare" else quiz(args)


if __name__ == "__main__":
    sys.exit(main())
