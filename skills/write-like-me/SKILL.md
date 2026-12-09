---
name: write-like-me
description: Learns how the user writes from their own exported WhatsApp or Telegram chats and then drafts messages in that voice. Use when the user asks to "write like me", "answer this in my style", "draft a reply that sounds like me", wants to build or refresh their style profile from WhatsApp exports, or asks why a draft does not sound like them.
---

# Write like me

Builds a style profile from the user's **own** WhatsApp messages and uses it to draft new
messages. Everything runs locally; chat exports never leave the machine.

## Files

Default working folder: `~/.write-like-me/` (ask once if the user wants another place).

| File | Made by | Content |
|---|---|---|
| `exports/*/_chat.txt` | user | WhatsApp exports ("Export chat" → "Without media") |
| `exports/*.json` | user | Telegram Desktop export (`result.json`, JSON format, no media); use `parse_telegram.py` with the same flags |
| `messages.jsonl` | `parse_whatsapp.py` | only the user's messages, redacted, plus the message they replied to |
| `style/stats.json` | `style_stats.py` | measured habits |
| `style/examples.jsonl` | `style_stats.py` | real reply pairs for few-shots |
| `style/profile.md` | you (this skill) | the style profile used for drafting |

Scripts live next to this skill in `${CLAUDE_PLUGIN_ROOT}/scripts/` (or `scripts/` in the repo).

## Mode 1: Build the profile

1. **Source.** On macOS, first check for WhatsApp Desktop's database
   (`~/Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite`). If it
   exists, ask the user once whether to read it, then run
   `WLM_PRIVATE_ONLY=1 python3 scripts/parse_whatsapp_mac.py --out messages.jsonl --baseline-out style/partners.json`
   (author is always "Me") and skip to step 4. Otherwise, if `exports/` is empty, tell the user how to export: chat → ⋮ / contact name →
   "Export chat" → "Without media", unzip into `exports/<chat-name>/`. Recommend 5–10 chats with
   different people (friends, family, work) and 300+ own messages in total. Group chats work too.
2. **Find the name.** `python3 scripts/parse_whatsapp.py exports/*/_chat.txt --list-authors` and
   ask the user which name is theirs (it can differ between exports; run per chat if needed).
3. **Parse.** `python3 scripts/parse_whatsapp.py exports/*/_chat.txt --me "<name>" --out messages.jsonl --baseline-out style/partners.json`
4. **Measure.** `python3 scripts/style_stats.py messages.jsonl --outdir style/ --baseline style/partners.json`
   `distinctive_vs_partners` in stats.json lists what sets the user apart from the people they
   write with. Build the profile around these traits; habits everyone in the chat shares are
   just how WhatsApp works and make every draft sound generic.
5. **Read real messages, not your memory of the person.** Read `style/stats.json`, all of
   `style/examples.jsonl` and at least 150 random lines of `messages.jsonl`. Never fill gaps from
   what you think this kind of person usually writes — that produces a caricature.
6. **Write `style/profile.md`** with exactly these sections:
   - **Numbers** — copy the key figures from stats.json (median length, emoji rate and which
     emojis, how messages end, lowercase share, question share). Numbers, not adjectives.
   - **Habits** — 5–10 concrete observations, each with one verbatim quote as evidence.
     ("Splits thoughts into several short messages instead of one long one: 'ok' / 'bin gleich da'")
   - **Never** — things the user demonstrably does not do (e.g. no semicolons, no "Liebe Grüße",
     no bullet points). Only list what the data shows is absent.
   - **By audience** — if the chats differ (friends vs. work), a short note per audience.
   - **Few-shots** — pick 12 pairs from examples.jsonl that together cover short, long, warm,
     practical and declining replies. Keep them verbatim.
7. Show the user the profile and ask: "Does this sound like you? What is wrong?" Fold corrections
   into the profile. The user's word beats the statistics.

## Mode 2: Draft a message

1. Load `style/profile.md`. If missing, offer Mode 1 first.
2. Ask only what is missing: who it is for, what it must say. If the user pasted an incoming
   message, that is the context.
3. Pick the 3–5 few-shots closest to this situation and write the draft **as if continuing those
   examples**. Match the numbers: if the median is 9 words, a 60-word draft is wrong even if
   the content is right.
4. Check before showing: length near the user's typical range, emoji rate and kind match,
   ending matches, nothing from the **Never** list, no phrase the user never uses.
5. Show the draft as plain text, ready to copy. If several messages are typical for the user,
   show them as separate lines. Offer one shorter alternative.

## Rules

- **Privacy.** Only the user's own messages go into the profile. Messages from others are used
  as reply context only and are never quoted in the profile except inside few-shot pairs, which
  stay local. Never commit `exports/`, `messages.jsonl` or `style/` to a repository.
- **Do not send.** This skill drafts. The user sends.
- **No impersonation of others.** Only build a profile for the person who wrote the messages and
  is asking. Refuse to build a profile of someone else from their chats.
- **Stronger model, better style.** Style transfer to new topics works noticeably better on the
  larger models; if drafts sound generic, suggest switching.
