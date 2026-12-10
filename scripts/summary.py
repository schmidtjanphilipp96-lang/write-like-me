#!/usr/bin/env python3
"""Print a short, human-readable summary of style/stats.json.

  python3 scripts/summary.py ~/.write-like-me/style/stats.json
"""
import json
import sys
from pathlib import Path


def summary(stats: dict) -> list[str]:
    s = stats
    endings = s.get("message_endings", {})
    top_end = max(endings, key=endings.get) if endings else "-"
    emojis = " ".join(e for e, _ in s.get("top_emojis", [])[:5]) or "none"
    laugh = ", ".join(w for w, _ in s.get("laughter", [])[:3]) or "none"
    lines = [
        f"{s.get('messages', 0)} of your messages analysed",
        f"median {s.get('words_median')} words · {s.get('share_one_liner_under_6_words')} % under 6 words",
        f"most common ending: {top_end} ({endings.get(top_end, 0)} %)",
        f"lowercase starts: {s.get('share_starting_lowercase')} % · emojis per message: {s.get('emojis_per_message')}",
        f"your emojis: {emojis} · laughter: {laugh}",
    ]
    d = s.get("distinctive_vs_partners") or {}
    if d:
        lines.append("vs. the people you write with:")
        for key, label in [("words_median", "median words"),
                           ("share_starting_lowercase", "% lowercase starts"),
                           ("share_question", "% questions"),
                           ("share_exclamation", "% exclamations")]:
            if key in d:
                lines.append(f"  {label:<20} you {d[key]['you']:>6}   them {d[key]['partners']:>6}")
        if d.get("emojis_only_you_use"):
            lines.append("  emojis only you use: " + " ".join(d["emojis_only_you_use"]))
    return lines


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    stats = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("\n".join(summary(stats)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
