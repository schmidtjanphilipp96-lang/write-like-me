# Contributing

Thanks for helping. The most useful contributions right now:

1. **Export formats.** Parsers for more WhatsApp locales and other messengers (Signal, iMessage,
   Instagram, Discord). Each parser yields `{date, time, author, text, chat}` and hands over to
   `scripts/common.py`; see `parse_telegram.py` for a 40-line example.
2. **Style measurements** in `scripts/style_stats.py` that are language-independent and clearly
   change how a draft should look.
3. **Evaluations.** Ways to measure whether drafts sound like the person, without sharing chats.

## Rules

- **No real messages in the repo.** Fixtures use invented names and text. Review your diff for
  phone numbers, emails and names before opening a PR.
- **No dependencies** in `scripts/`. Python standard library only, Python 3.10+.
- Run `pytest -q tests` before you push. CI runs the same.
- Small PRs are merged faster than large ones.

## Setup

```bash
git clone https://github.com/schmidtjanphilipp96-lang/write-like-me
cd write-like-me
python3 -m pip install pytest
pytest -q tests
```
