#!/usr/bin/env python3
"""Try write-like-me in 30 seconds on invented sample chats. No data of yours is touched.

  python3 examples/try.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
CHATS = sorted((ROOT / "examples" / "sample").glob("*/_chat.txt"))


def run(*args) -> None:
    subprocess.run([sys.executable, *map(str, args)], check=True)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        print("→ parsing two invented WhatsApp chats as 'Robin Example'", flush=True)
        run(SCRIPTS / "parse_whatsapp.py", *CHATS, "--me", "Robin Example",
            "--out", tmp / "messages.jsonl", "--baseline-out", tmp / "style" / "partners.json")
        print("→ measuring style", flush=True)
        run(SCRIPTS / "style_stats.py", tmp / "messages.jsonl", "--outdir", tmp / "style",
            "--baseline", tmp / "style" / "partners.json")
        print(flush=True)
        run(SCRIPTS / "summary.py", tmp / "style" / "stats.json")
    print("\nNext: install the plugin in Claude Code and say")
    print('  "Build my style profile from my WhatsApp chats"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
