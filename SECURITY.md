# Security and privacy

This tool processes private chats, including messages from people who never agreed to it.
If you find a way it could leak message content (to disk outside the working folder, to the
network, into a commit, through a prompt injection), report it privately via
**Security → Report a vulnerability** on GitHub instead of opening a public issue.

## Guarantees (each is covered by a test in `tests/`)

- The scripts make no network calls.
- Only the user's own messages are written. Other people's text survives only as a truncated
  reply context (160 characters), and not at all with `--no-context`.
- Partner statistics contain numbers and emoji counts only.
- Chat and folder names are hashed.
- Output files are created with mode 0600, folders with 0700.
- The WhatsApp for Mac database is only read with explicit consent, from a temporary copy.

## Not guaranteed

- Claude reads a sample of messages to build the profile; that sample is sent to the model
  provider. This is disclosed in the README and asked for in the skill.
- Redaction is pattern-based and misses names, addresses and free-text sensitive content.

## Supply chain

CI actions are pinned by commit SHA, the workflow token is read-only, and downloaded tools
are checksum-verified. The scripts use the Python standard library only.
