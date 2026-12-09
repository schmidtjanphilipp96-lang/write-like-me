# What makes a model write like a specific person

Lessons from building AI twins of real people in production. Each point was measured, not assumed.

## 1. Build the profile from real text, never from the model's memory

Ask a model "how does X write?" and it returns a caricature: the clichés of the genre, not the
person. Every trait in a style profile needs a verbatim quote from the person's own messages.
If there is no quote, the trait does not go in.

## 2. Few-shots beat rules

Adding more and more style rules barely moves the output. Real example replies do. In one
measurement, 15 extra general rules left the share of answers formatted with Markdown roughly
unchanged; a handful of real example answers plus three targeted rules took it from 38 % to 0 %.
Use rules only for what examples cannot show (e.g. "never use bullet points").

## 3. Numbers instead of adjectives

"Casual" means something different to every model. "Median 9 words, no full stop at the end in
81 % of messages, 0.4 emojis per message, mostly 😂 and 👍" is unambiguous and checkable.

## 4. The more specific instruction wins

When a general base prompt and a person-specific rule disagree, the model follows the more
specific one. Put the style profile last and make it concrete, and do not leave contradicting
general rules ("be helpful and thorough") in the base prompt.

## 5. Everything in the context colours the tone

Closing blocks, signatures or boilerplate inside the material you feed the model get copied
into the output. In one case a closing note repeated in the source documents produced a
"see also …" reflex in 48 % of answers. Strip boilerplate before it reaches the context.

## 6. Bigger models generalise style, small ones copy it

Small models reproduce the style well on questions close to the examples and fall back to
their default voice on new topics. Larger models carry the style over to topics never seen in
the examples. If drafts sound generic, try a larger model before adding rules.

## 7. Evaluate on fresh questions

A profile that reproduces the examples perfectly can still fail on everything else. Test with
messages that are not in the few-shots, and let the person judge: "would you have sent this?"
