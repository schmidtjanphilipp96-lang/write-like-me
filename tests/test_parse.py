import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"


def run(*args):
    return subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True, check=False)


def test_ios_export(tmp_path):
    out = tmp_path / "m.jsonl"
    r = run(ROOT / "scripts/parse_whatsapp.py", FIX / "ios_chat.txt", "--me", "Alex Beispiel", "--out", out)
    assert r.returncode == 0, r.stderr
    msgs = [json.loads(l) for l in out.read_text().splitlines()]
    texts = [m["text"] for m in msgs]
    assert texts == ["jo bin dabei 👍", "um 7 oder?", "hab noch ne frage zu dem plan\nruf mich mal an <phone>", "passt 😂 bis morgen"]
    assert msgs[0]["reply_to"] == "Hey, kommst du morgen mit zum Training?"
    assert msgs[3]["reply_to"] == "Klar, schick mal <link>"
    assert all("author" not in m for m in msgs)  # no names in output
    assert "Max Muster" not in out.read_text()


def test_android_export(tmp_path):
    out = tmp_path / "m.jsonl"
    r = run(ROOT / "scripts/parse_whatsapp.py", FIX / "android_chat.txt", "--me", "Alex Beispiel", "--out", out)
    assert r.returncode == 0, r.stderr
    texts = [json.loads(l)["text"] for l in out.read_text().splitlines()]
    assert texts == ["sure, its <email>"]


def test_unknown_name_fails():
    r = run(ROOT / "scripts/parse_whatsapp.py", FIX / "ios_chat.txt", "--me", "Nobody")
    assert r.returncode == 2


def test_stats(tmp_path):
    msgs = tmp_path / "m.jsonl"
    run(ROOT / "scripts/parse_whatsapp.py", FIX / "ios_chat.txt", "--me", "Alex Beispiel", "--out", msgs)
    r = run(ROOT / "scripts/style_stats.py", msgs, "--outdir", tmp_path / "style", "--examples", "3")
    assert r.returncode == 0, r.stderr
    stats = json.loads((tmp_path / "style/stats.json").read_text())
    assert stats["messages"] == 4
    assert stats["share_starting_lowercase"] == 100.0
    assert (tmp_path / "style/examples.jsonl").read_text().strip()


def test_baseline_contrast(tmp_path):
    msgs, base = tmp_path / "m.jsonl", tmp_path / "base.json"
    r = run(ROOT / "scripts/parse_whatsapp.py", FIX / "ios_chat.txt", "--me", "Alex Beispiel", "--out", msgs, "--baseline-out", base)
    assert r.returncode == 0, r.stderr
    assert "Max Muster" not in base.read_text() and "Training" not in base.read_text()  # numbers only
    r = run(ROOT / "scripts/style_stats.py", msgs, "--outdir", tmp_path / "style", "--baseline", base)
    assert r.returncode == 0, r.stderr
    d = json.loads((tmp_path / "style/stats.json").read_text())["distinctive_vs_partners"]
    assert d["share_starting_lowercase"]["you"] == 100.0
    assert "😂" in d["emojis_only_you_use"]


def test_telegram_export(tmp_path):
    out = tmp_path / "m.jsonl"
    r = run(ROOT / "scripts/parse_telegram.py", FIX / "telegram_result.json", "--me", "Alex Beispiel", "--out", out)
    assert r.returncode == 0, r.stderr
    msgs = [json.loads(l) for l in out.read_text().splitlines()]
    assert [m["text"] for m in msgs] == ["safe 20 uhr 🍕", "<link>"]
    assert msgs[0]["reply_to"] == "Pizza heute?"
    assert "Sam Sample" not in out.read_text()
