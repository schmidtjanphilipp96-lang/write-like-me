# Changelog

## 0.5.0 (2026-12-10) – blind test

- New `scripts/blind_test.py`: hold out real reply pairs, let Claude draft answers, then guess which reply you really sent (closes #5)
- Skill mode 3 runs the blind test; Claude only ever sees the incoming messages, never your real answers

## 0.4.0 (2026-12-10) – try it without your own data

- `python3 examples/try.py` runs the full pipeline on two invented WhatsApp chats in seconds
- `examples/make_sample.py` regenerates the sample data deterministically (every message is made up)
- New `scripts/summary.py` prints a readable summary of `stats.json`, including how you differ from your contacts
- Animated demo in the README, built from the real output of the example
- Docstrings no longer claim that nothing leaves your machine (see Privacy)

## 0.3.0 (2026-12-09) – security and privacy hardening

- Fix: partner statistics contained the first words of contacts' messages; now numbers only
- Fix: README claimed nothing leaves the machine; the data flow to the model provider is now disclosed, and the skill asks for consent before reading messages
- Skill treats chat content as untrusted data (prompt-injection guard)
- Output files 0600, folders 0700; chat and folder names hashed; reply context cut to 160 characters; new `--no-context`
- Reading the WhatsApp for Mac database requires `WLM_READ_WHATSAPP_DB=1`, 1:1 chats by default
- Redaction now covers passwords after keywords, API tokens, card numbers and links without `https://`
- `.gitignore` covers every output file and export format; working folder moved to `~/.write-like-me`
- CI: actions pinned by SHA, read-only token, checksum-verified gitleaks, Dependabot for actions

## 0.2.0 (2026-12-09)

- New: read WhatsApp Desktop for Mac directly, no export needed (`parse_whatsapp_mac.py`)
- Replies only pair with a message from the last 30 minutes (Mac database, Telegram)
- Fix: skin-tone modifiers no longer counted as separate emojis
- Fix: IBANs were partly redacted as phone numbers
- New: voucher codes, tracking numbers and one-time codes are redacted
- Message endings now reported as punctuation categories instead of last letters
- Tested against 20,481 real messages

## 0.1.0 (2026-12-09)

- WhatsApp parser for iOS and Android exports (German and English date formats)
- Telegram Desktop JSON parser
- Redaction of links, emails, phone numbers, IBANs; other people's names dropped
- Style statistics with contrast against chat partners
- Claude Code skill: build a style profile, draft messages in your voice
- Best practices from building AI twins in production
