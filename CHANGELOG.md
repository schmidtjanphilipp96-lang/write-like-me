# Changelog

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
