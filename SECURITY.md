# Security

## What is protected

A Telegram session file is a key to the whole account. tg-inbox assumes that the model, and any text it reads, may try to misuse it:

- **The session stays local.** It lives in `session_dir` (0700) and is never printed, returned to the model or written to the journal; neither are the API hash and the phone number. Only `tg-inbox login`, typed by you in a terminal, signs in.
- **A fixed allowlist of Telegram requests.** Every API request is checked in the client before it leaves the process. Reading requests pass always, downloads only inside `get_media`, writes (send, react, mark read, transcribe, change a folder) only inside the write tools. Editing and deleting pass only inside `fix_sent`, and only for the id of a message tg-inbox itself sent in the last 48 hours. Forwarding, uploading, contacts and settings cannot pass, whatever the code above the client does.
- **Closed chats.** Login codes (777000, 489000), @BotFather, @SpamBot and the chats in `exclude` are never shown, searched or quoted.
- **Untrusted text.** Message texts, names and transcripts reach the model marked as data written by others; invisible and direction-changing characters are made visible, token-like strings masked.
- **Confirmation.** Every write names the newest message read; Claude Code's `permissions.ask` rules make it ask you before each write call.
- **A journal without texts.** `audit.log` keeps time, tool, ids and counts — no texts or names. A call whose line cannot be written does not run.

## What is not

- Anyone who can run code as your OS user can read the session file. Keep the machine's disk encrypted and your user account to yourself.
- What you approve is sent. Read the text before you say yes.

## Reporting a vulnerability

Please report it privately: [open a security advisory](https://github.com/morgunovtech/tg-inbox/security/advisories/new) in this repository, or write to s@morgunov.tech. Do not open a public issue for it.
