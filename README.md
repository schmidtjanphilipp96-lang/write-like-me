# write-like-me

**Claude learns how you write from your own WhatsApp or Telegram chats and drafts messages that sound like you.**

[![test](https://github.com/schmidtjanphilipp96-lang/write-like-me/actions/workflows/test.yml/badge.svg)](https://github.com/schmidtjanphilipp96-lang/write-like-me/actions/workflows/test.yml)
![license](https://img.shields.io/badge/license-MIT-blue)
![dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)

Runs locally. Your chats never leave your machine. No API key, no account, no upload.

```
You:    Answer this like I would: "Hey, are you coming to the barbecue on Saturday?"
Claude: jo bin dabei 👍
        bring ich was mit?
```

## How it works

1. **Read your chats.** On a Mac with WhatsApp Desktop, no export is needed: the plugin reads a
   copy of the local database. Otherwise export WhatsApp chats ("Export chat" → "Without media")
   or your Telegram data (Telegram Desktop → Export → JSON).
2. **Parse** them. Only *your* messages are kept; links, emails, phone numbers and IBANs are
   redacted; other people's names are dropped.
3. **Measure** your habits: message length, emojis, how you end messages, lowercase, questions,
   and what sets you apart from the people you write with (partners only as numbers, never text).
4. **Profile.** Claude reads your real messages and writes a style profile with numbers, quoted
   evidence and a few-shot set. You correct it.
5. **Draft.** Ask Claude to write anything "like me".

## Why not fine-tuning?

Projects like [WeClone](https://github.com/xming521/WeClone) fine-tune a model on your chats.
That gives a strong clone but needs a GPU, hours of setup and a model you have to host.
write-like-me takes the other route: no training, no dependencies, works inside Claude Code
in five minutes, and the profile is a readable file you can correct by hand.

The approach and why it works: [docs/best-practices.md](docs/best-practices.md).

## Install (Claude Code)

```
/plugin marketplace add schmidtjanphilipp96-lang/write-like-me
/plugin install write-like-me@write-like-me
```

Then in Claude Code: *"Build my style profile from my WhatsApp exports"*.

Without Claude Code, the scripts work on their own (Python 3.10+, no dependencies):

```bash
# Mac with WhatsApp Desktop: no export needed (only 1:1 chats)
WLM_PRIVATE_ONLY=1 python3 scripts/parse_whatsapp_mac.py --out messages.jsonl --baseline-out partners.json

# Exported chats
python3 scripts/parse_whatsapp.py exports/*/_chat.txt --list-authors
python3 scripts/parse_whatsapp.py exports/*/_chat.txt --me "Your Name" --out messages.jsonl --baseline-out partners.json
python3 scripts/style_stats.py messages.jsonl --outdir style/ --baseline partners.json
```

Telegram: same flags with `scripts/parse_telegram.py result.json`.

## Privacy

- Everything stays on your machine. `.gitignore` excludes exports and everything derived from them.
- Only your own messages are kept. The message you replied to is kept as context (redacted) so
  Claude can learn *how* you answer; it stays local.
- Only build a profile of yourself. Building one of another person from their messages without
  their consent is not what this tool is for.

## Tested on real data

Developed against one maintainer's own WhatsApp history: 20,481 own messages from 1:1 chats,
parsed and measured in under one second. That run found and fixed four bugs no synthetic test
caught (skin-tone emojis counted twice, IBANs eaten by the phone-number rule, voucher codes not
redacted, replies paired with messages they did not answer). Replies now only count as a pair
when they follow within 30 minutes.

## Supported formats

WhatsApp Desktop for Mac (local database, no export). WhatsApp iOS and Android exports in German and English date formats (`[09.12.26, 14:03:11] Name: …`,
`09.12.26, 14:03 - Name: …`, `12/9/26, 2:03 PM - Name: …`). Other locales: open an issue with
an anonymised sample line.
Telegram Desktop JSON exports (single chat or full account).

## Contributing

Parsers for more messengers and locales are the easiest way in; see [CONTRIBUTING.md](CONTRIBUTING.md)
and the issues labelled `good first issue`.

## License

MIT. Made by [dualo](https://dualo.ai), who build AI twins of real people.
