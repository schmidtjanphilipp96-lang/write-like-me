#!/usr/bin/env python3
"""Generate the invented sample chats in examples/sample/.

Every person and message here is made up. "Robin" texts short, lowercase, without full
stops and with a few signature emojis; the two friends write longer, capitalised messages.
That contrast is what write-like-me is built to detect.

  python3 examples/make_sample.py   # rewrites examples/sample/*/_chat.txt (deterministic)
"""
import random
from datetime import datetime, timedelta
from pathlib import Path

ME = "Robin Example"
FRIENDS = {"Sam Sample": "sam", "Mia Placeholder": "mia"}

FRIEND_LINES = [
    "Hey! Are you coming to the game on Saturday?",
    "Did you see the message from the landlord? We need to talk about the heating.",
    "I'm running about ten minutes late, sorry!",
    "Can you send me the recipe from last week? It was amazing.",
    "What time works for you tomorrow?",
    "Happy birthday!! Hope you have a great day.",
    "Do you still have my charger by any chance?",
    "We're thinking about pizza tonight. Interested?",
    "How did the interview go?",
    "Are we still on for the climbing gym on Thursday?",
    "Just landed. The flight was terrible, but I'm here.",
    "Can you water my plants while I'm away next week?",
    "Did you finish the book? I need to talk to someone about that ending.",
    "Quick question: do you know a good dentist around here?",
    "I found your keys in my jacket. Long story.",
]
ROBIN_REPLIES = [
    "yes im in 🙌", "sure thing", "haha no way", "on my way", "sounds good",
    "ohh nice", "ugh yes we do", "no worries", "tomorrow at 7?", "can do 🤙",
    "thanks!! 🙌", "omg finally", "yep still have it", "pizza always", "went ok i think",
    "deal", "lol of course", "sure, just send me the address", "not yet, no spoilers",
    "dr meyer on main street is great", "haha classic", "will do 🤙", "almost there",
    "let me check and get back to you", "count me in", "nope not today sorry",
]
ROBIN_STARTERS = [
    "you up for coffee later", "did you see that game last night 😂", "guess who i ran into",
    "running late, 10 min", "free this weekend?", "this made me think of you",
]
FRIEND_ACKS = ["Perfect, see you then!", "Great, thanks a lot.", "Haha, I knew it.",
               "Okay, sounds good to me.", "Sure, let me know."]


def chat(rng: random.Random, friend: str, start: datetime, rounds: int) -> list[str]:
    lines, t = [], start
    for _ in range(rounds):
        t += timedelta(hours=rng.randint(3, 40), minutes=rng.randint(0, 59))
        if rng.random() < 0.7:
            speakers = [(friend, rng.choice(FRIEND_LINES)), (ME, rng.choice(ROBIN_REPLIES))]
            if rng.random() < 0.35:  # Robin often sends a second short message
                speakers.append((ME, rng.choice(ROBIN_REPLIES)))
        else:
            speakers = [(ME, rng.choice(ROBIN_STARTERS)), (friend, rng.choice(FRIEND_ACKS))]
        for who, text in speakers:
            t += timedelta(minutes=rng.randint(0, 12), seconds=rng.randint(1, 59))
            lines.append(f"[{t:%d.%m.%y, %H:%M:%S}] {who}: {text}")
    return lines


def main() -> None:
    rng = random.Random(7)
    out = Path(__file__).resolve().parent / "sample"
    for friend, slug in FRIENDS.items():
        d = out / f"WhatsApp Chat - {slug}"
        d.mkdir(parents=True, exist_ok=True)
        lines = chat(rng, friend, datetime(2026, 6, 1, 9, 0), 120)
        (d / "_chat.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(d / "_chat.txt", len(lines), "lines")


if __name__ == "__main__":
    main()
