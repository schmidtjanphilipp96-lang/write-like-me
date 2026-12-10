import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"


def run(*args, env=None):
    import os
    full_env = {**os.environ, **(env or {})}
    return subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True, check=False, env=full_env)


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


def test_tr_export(tmp_path):
    out = tmp_path / "m.jsonl"
    r = run(ROOT / "scripts/parse_whatsapp.py", FIX / "tr_chat.txt", "--me", "Deniz Örnek", "--out", out)
    assert r.returncode == 0, r.stderr
    msgs = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert [m["text"] for m in msgs] == [
        "olur saat 17 gibi uyar 👍",
        "bu mesajı yanlışlıkla attım",
        "konum <link> adresinde",
    ]
    assert msgs[0]["reply_to"] == "yarın kahveye geçelim mi?"
    assert "Emre Deneme" not in out.read_text(encoding="utf-8")


def test_tr_ios_variants_and_skip_patterns(tmp_path):
    chat = tmp_path / "_chat.txt"
    chat.write_text(
        "[09.12.26, 02.15.30 ÖS] Emre Deneme: \u200eMesajlar ve aramalar uçtan uca şifrelidir.\n"
        "[09.12.26, 02.16.05 ÖS] Emre Deneme: akşam yemeğe ne dersin?\n"
        "[09.12.26, 02.17.10 ÖS] Deniz Örnek: \u200egörüntü dahil edilmedi\n"
        "[09.12.26, 02.18.00 ÖS] Deniz Örnek: Bu mesajı sildiniz\n"
        "[09.12.26, 02.19.00 ÖS] Deniz Örnek: Cevapsız görüntülü arama\n"
        "[09.12.26, 02.20.12 ÖS] Deniz Örnek: süper olur, sekizde buluşalım\n",
        encoding="utf-8",
    )
    out = tmp_path / "m.jsonl"
    r = run(ROOT / "scripts/parse_whatsapp.py", chat, "--me", "Deniz Örnek", "--out", out)
    assert r.returncode == 0, r.stderr
    msgs = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert [m["text"] for m in msgs] == ["süper olur, sekizde buluşalım"]
    assert msgs[0]["time"] == "02.20.12 ÖS"
    assert msgs[0]["reply_to"] == "akşam yemeğe ne dersin?"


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


def test_stats_endings_and_modifiers(tmp_path):
    msgs = tmp_path / "m.jsonl"
    rows = [{"text": "super 👍🏻", "from_me": True}, {"text": "ok.", "from_me": True},
            {"text": "kommst du?", "from_me": True}, {"text": "schau mal <link>", "from_me": True}]
    msgs.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
    r = run(ROOT / "scripts/style_stats.py", msgs, "--outdir", tmp_path / "style")
    assert r.returncode == 0, r.stderr
    st = json.loads((tmp_path / "style/stats.json").read_text())
    assert dict(st["top_emojis"]) == {"👍": 1}  # skin tone not counted separately
    assert st["message_endings"] == {"emoji": 25.0, "full stop": 25.0, "question mark": 25.0, "no punctuation": 25.0}
    assert all("link" not in o for o, _ in st["top_openers"])


def test_redaction():
    import sys as _s
    _s.path.insert(0, str(ROOT / "scripts"))
    from common import redact
    assert redact("IBAN DE89 3704 0044 0532 0130 00 bitte") == "IBAN <iban> bitte"
    assert redact("Code ABCD1234EFGH") == "Code <secret>"
    assert redact("Gutschein ABCD1234EFGH") == "Gutschein <code>"
    assert redact("pw hunter2") == "pw <secret>"
    assert redact("Passwort: geheim") == "Passwort: <secret>"
    assert redact("PIN 1234") == "PIN <secret>"
    assert redact("das ist so ein code den ich mag") == "das ist so ein code den ich mag"
    assert redact("www.x.de/secret") == "<link>"
    assert redact("schau auf example.com/abc") == "schau auf <link>"
    assert redact("key ghp_abcdefghij1234") == "key <secret>"
    assert redact("4111 1111 1111 1111") == "<card>"
    assert redact("ich komme um 19:30") == "ich komme um 19:30"
    assert redact("ruf an: +49 170 1234567") == "ruf an: <phone>"
    assert redact("um 18 Uhr am HBF") == "um 18 Uhr am HBF"


def test_whatsapp_mac_db(tmp_path):
    import sqlite3
    db = tmp_path / "ChatStorage.sqlite"
    con = sqlite3.connect(db)
    con.executescript("""
    CREATE TABLE ZWACHATSESSION (Z_PK INTEGER PRIMARY KEY, ZSESSIONTYPE INTEGER, ZPARTNERNAME TEXT);
    CREATE TABLE ZWAGROUPMEMBER (Z_PK INTEGER PRIMARY KEY, ZCONTACTNAME TEXT, ZFIRSTNAME TEXT);
    CREATE TABLE ZWAMESSAGE (Z_PK INTEGER PRIMARY KEY, ZISFROMME INTEGER, ZTEXT TEXT, ZMESSAGEDATE REAL,
        ZCHATSESSION INTEGER, ZMESSAGETYPE INTEGER, ZGROUPMEMBER INTEGER, ZPUSHNAME TEXT);
    INSERT INTO ZWACHATSESSION VALUES (1, 0, 'Max Muster'), (2, 3, 'Status');
    INSERT INTO ZWAMESSAGE VALUES (1, 0, 'Kino heute?', 800000000, 1, 0, NULL, NULL);
    INSERT INTO ZWAMESSAGE VALUES (2, 1, 'jo bin dabei', 800000060, 1, 0, NULL, NULL);
    INSERT INTO ZWAMESSAGE VALUES (3, 1, NULL, 800000070, 1, 1, NULL, NULL);
    INSERT INTO ZWAMESSAGE VALUES (4, 1, 'status update', 800000080, 2, 0, NULL, NULL);
    INSERT INTO ZWAMESSAGE VALUES (5, 0, 'und morgen?', 800000100, 1, 0, NULL, NULL);
    INSERT INTO ZWAMESSAGE VALUES (6, 1, 'antwort viel spaeter', 800090000, 1, 0, NULL, NULL);
    """)
    con.commit(); con.close()
    out = tmp_path / "m.jsonl"
    r = run(ROOT / "scripts/parse_whatsapp_mac.py", db, "--out", out)
    assert r.returncode != 0 and "WLM_READ_WHATSAPP_DB" in r.stderr  # no consent, no read
    r = run(ROOT / "scripts/parse_whatsapp_mac.py", db, "--out", out, env={"WLM_READ_WHATSAPP_DB": "1"})
    assert r.returncode == 0, r.stderr
    msgs = [json.loads(l) for l in out.read_text().splitlines()]
    assert [m["text"] for m in msgs] == ["jo bin dabei", "antwort viel spaeter"]
    assert msgs[0]["reply_to"] == "Kino heute?"
    assert "reply_to" not in msgs[1]  # 25 h later is not a reply
    assert "ts" not in msgs[0]
    assert msgs[0]["date"] == "2026-05-09"
    assert "Max Muster" not in out.read_text()


def test_privacy_guarantees(tmp_path):
    """The promises in README and SECURITY.md, enforced."""
    import stat
    long_msg = "Hallo Petra Schmidt, " + "x" * 400
    chat = tmp_path / "Petra Schmidt"
    chat.mkdir()
    (chat / "_chat.txt").write_text(
        f"[01.12.26, 10:00:00] Petra Schmidt: {long_msg}\n"
        "[01.12.26, 10:01:00] Alex Beispiel: jo passt\n"
        "[01.12.26, 10:02:00] Petra Schmidt: Hallo Petra nochmal\n", encoding="utf-8")
    out, base = tmp_path / "o" / "m.jsonl", tmp_path / "o" / "partners.json"
    r = run(ROOT / "scripts/parse_whatsapp.py", chat / "_chat.txt", "--me", "Alex Beispiel",
            "--out", out, "--baseline-out", base)
    assert r.returncode == 0, r.stderr
    # 1. Partner baseline: numbers and emojis only, no words from partner messages.
    b = base.read_text()
    for word in ("Hallo", "Petra", "Schmidt", "nochmal"):
        assert word not in b
    assert "top_openers" not in b and "laughter" not in b
    # 2. Contact names do not leak through folder names.
    m = json.loads(out.read_text().splitlines()[0])
    assert "Petra" not in m["chat"]
    # 3. Reply context is truncated.
    assert len(m["reply_to"]) <= 160
    # 4. Files are private to the user.
    for f in (out, base):
        assert stat.S_IMODE(f.stat().st_mode) == 0o600, oct(f.stat().st_mode)
    # 5. --no-context keeps no text from other people at all.
    r = run(ROOT / "scripts/parse_whatsapp.py", chat / "_chat.txt", "--me", "Alex Beispiel", "--out", out, "--no-context")
    assert "Petra" not in out.read_text()
    r = run(ROOT / "scripts/style_stats.py", out, "--outdir", tmp_path / "style")
    assert stat.S_IMODE((tmp_path / "style/stats.json").stat().st_mode) == 0o600


def test_try_example_runs_on_invented_data():
    r = run(ROOT / "examples/try.py")
    assert r.returncode == 0, r.stderr
    assert "311 of your messages analysed" in r.stdout
    assert "emojis only you use" in r.stdout


def test_blind_test_hides_real_replies(tmp_path):
    msgs = tmp_path / "m.jsonl"
    chats = sorted((ROOT / "examples/sample").glob("*/_chat.txt"))
    assert run(ROOT / "scripts/parse_whatsapp.py", *chats, "--me", "Robin Example", "--out", msgs).returncode == 0
    blind = tmp_path / "blind"
    r = run(ROOT / "scripts/blind_test.py", "prepare", msgs, "--outdir", blind, "--n", "6")
    assert r.returncode == 0, r.stderr
    tasks = [json.loads(l) for l in (blind / "tasks.jsonl").read_text().splitlines()]
    key = [json.loads(l) for l in (blind / "key.jsonl").read_text().splitlines()]
    assert len(tasks) == 6 and all(set(t) == {"id", "incoming"} for t in tasks)  # no real reply in tasks
    import stat
    assert stat.S_IMODE((blind / "key.jsonl").stat().st_mode) == 0o600
    (blind / "drafts.jsonl").write_text("".join(json.dumps({"id": k["id"], "draft": k["real"]}) + "\n" for k in key))
    r = run(ROOT / "scripts/blind_test.py", "quiz", blind, "--guesses", "aaaaaa")
    assert r.returncode == 0, r.stderr
    assert json.loads((blind / "result.json").read_text())["tasks"] == 6
