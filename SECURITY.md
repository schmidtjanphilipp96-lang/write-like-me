# Security and privacy

This tool processes private chats. If you find a way it could leak message content (to disk
outside the working folder, to the network, into a commit), please report it privately via
**Security → Report a vulnerability** on GitHub instead of opening a public issue.

Design guarantees we test for:
- The scripts make no network calls.
- Only the user's own messages are written; other people's names are dropped.
- Partner statistics contain numbers only, no text.
