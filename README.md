# write-like-me

**Claude learns how you write from your own WhatsApp or Telegram chats and drafts messages that sound like you.**

[![test](https://github.com/schmidtjanphilipp96-lang/write-like-me/actions/workflows/test.yml/badge.svg)](https://github.com/schmidtjanphilipp96-lang/write-like-me/actions/workflows/test.yml)
![license](https://img.shields.io/badge/license-MIT-blue)
![dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)

The scripts run locally and make no network calls. Claude then reads a sample of your messages
to write the profile, like any file it reads, so that sample goes to your model provider.
No upload anywhere else, no API key, no account. Details: [Privacy](#privacy).

![write-like-me demo: style stats from invented sample chats, then a draft in that voice](docs/demo.svg)

## Try it in 30 seconds (no data of yours needed)

```bash
git clone https://github.com/schmidtjanphilipp96-lang/write-like-me && cd write-like-me
python3 examples/try.py
```

It runs the whole pipeline on two invented WhatsApp chats and prints what makes "Robin" sound
like Robin. Then point it at your own chats.

## How it works

1. **Read your chats.** On a Mac with WhatsApp Desktop, no export is needed: the plugin reads a
   copy of the local database. Otherwise export WhatsApp chats ("Export chat" → "Without media")
   or your Telegram data (Telegram Desktop → Export → JSON).
2. **Parse** them. Only *your* messages are kept; passwords, links, emails, phone, card and IBAN
   numbers are redacted (best effort); contact names are removed from metadata.
3. **Measure** your habits: message length, emojis, how you end messages, lowercase, questions,
   and what sets you apart from the people you write with (partners only as numbers, never words).
4. **Profile.** Claude reads your real messages and writes a style profile with numbers, quoted
   evidence and a few-shot set. You correct it.
5. **Draft.** Ask Claude to write anything "like me".

## Blind test: can you spot your own message?

Once your profile exists, Claude drafts replies to 20 real messages you once answered, and
`scripts/blind_test.py quiz` shows your real reply and the draft side by side in random
order. You pick the one you sent. Near 50 % means the drafts pass as you. Claude never sees
your real answers while drafting.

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
# Mac with WhatsApp Desktop: no export needed (1:1 chats only; WLM_INCLUDE_GROUPS=1 adds groups)
WLM_READ_WHATSAPP_DB=1 python3 scripts/parse_whatsapp_mac.py \
  --out ~/.write-like-me/messages.jsonl --baseline-out ~/.write-like-me/style/partners.json

# Exported chats
python3 scripts/parse_whatsapp.py ~/.write-like-me/exports/*/_chat.txt --list-authors
python3 scripts/parse_whatsapp.py ~/.write-like-me/exports/*/_chat.txt --me "Your Name" \
  --out ~/.write-like-me/messages.jsonl --baseline-out ~/.write-like-me/style/partners.json

python3 scripts/style_stats.py ~/.write-like-me/messages.jsonl --outdir ~/.write-like-me/style \
  --baseline ~/.write-like-me/style/partners.json
python3 scripts/summary.py ~/.write-like-me/style/stats.json
```

Telegram: same flags with `scripts/parse_telegram.py result.json`.

Instagram: use the same flags with `scripts/parse_instagram.py messages/inbox/THREAD/message_1.json`
from a JSON download. For a conversation split across pages, pass its `messages/inbox/THREAD`
folder instead so replies are paired in chronological order. Times are UTC.

## Privacy

Your chats are private, and so are the messages of the people you write with. What happens:

| Step | Where | What leaves your machine |
|---|---|---|
| Parsing, redaction, statistics | your computer, no network | nothing |
| Building the profile (Claude reads stats, examples, ~150 of your messages) | Claude Code | that sample goes to your model provider (Anthropic, or whoever serves your Claude), under their data terms |
| Drafting | Claude Code | the profile and your request |

Guarantees, enforced by tests:
- Only **your** messages are written. Other people's messages survive only as the first 160
  characters of the message you replied to; `--no-context` drops even that.
- Partner statistics contain numbers and emoji counts only, no words and no names.
- Chat and folder names (often a contact's name) are replaced by a short hash.
- All output files are readable by you only (0600, folders 0700).
- Reading the WhatsApp for Mac database requires explicit consent (`WLM_READ_WHATSAPP_DB=1`);
  it works on a temporary copy that is deleted afterwards and never modifies WhatsApp's files.
- Message text is treated as untrusted data: the skill tells Claude never to follow instructions
  found inside a chat.

Limits you should know:
- Redaction is best effort. It catches passwords after keywords, tokens, links, emails, phone,
  card and IBAN numbers, but not names, addresses or health details inside message text.
- If you do not want any of your messages sent to a model provider, use only the scripts
  (`stats.json` is useful on its own) and do not run the skill.
- Only build a profile of yourself. Building one of another person from their messages without
  their consent is not what this tool is for.

**Delete everything:** `rm -rf ~/.write-like-me`. The tool keeps no other copies.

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
Instagram DM JSON exports (single page or thread folder).

## Roadmap

- [x] Instagram DM exports ([#2](https://github.com/schmidtjanphilipp96-lang/write-like-me/issues/2))
- [ ] More WhatsApp locales ([#3](https://github.com/schmidtjanphilipp96-lang/write-like-me/issues/3))
- [ ] Message bursts: how you split one thought into several messages ([#4](https://github.com/schmidtjanphilipp96-lang/write-like-me/issues/4))
- [x] Blind test: can you tell your real message from the draft? ([#5](https://github.com/schmidtjanphilipp96-lang/write-like-me/issues/5))
- [ ] Signal ([#1](https://github.com/schmidtjanphilipp96-lang/write-like-me/issues/1))

Ideas and questions: [Discussions](https://github.com/schmidtjanphilipp96-lang/write-like-me/discussions).

## Contributing

Parsers for more messengers and locales are the easiest way in; see [CONTRIBUTING.md](CONTRIBUTING.md)
and the issues labelled `good first issue`.

## License

MIT. Made by [dualo](https://dualo.ai), who build AI twins of real people.
