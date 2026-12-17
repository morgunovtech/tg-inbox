# Security

## What is protected

A Telegram session file is a key to the whole account. tg-inbox assumes that the model, and any text it reads, may try to misuse it:

- **The session stays local.** It lives in `session_dir` (0700) and is never printed, returned to the model or written to the journal; neither are the API hash and the phone number. Only `tg-inbox login`, typed by you in a terminal, signs in.
- **A fixed allowlist of Telegram requests.** Every API request is checked in the client before it leaves the process. Reading requests pass always, downloads only inside `get_media`, writes (send, react, mark read, transcribe, change a folder) only inside the write tools. Editing and deleting pass only inside `fix_sent`, and only for the id of a message tg-inbox itself sent in the last 48 hours. Forwarding, uploading, contacts and settings cannot pass, whatever the code above the client does.
- **Closed chats.** Login codes (777000, 489000), @BotFather, @SpamBot and the chats in `exclude` are never shown, searched or quoted.
- **Untrusted text.** Message texts, names and transcripts reach the model marked as data written by others; invisible and direction-changing characters are made visible, token-like strings masked.
- **Closed folders.** `exclude_folders` closes every chat of a Telegram folder the same way; a folder name that no longer exists stops every call instead of opening its chats.
- **Confirmation.** Every write names the newest message read; Claude Code's `permissions.ask` rules make it ask you before each write call. `tg-inbox doctor` looks whether the five rules are in `~/.claude/settings.json`.
- **A reply to what was shown.** The journal keeps a receipt of each read — message ids, a count, the newest edit, no text. A send needs such a receipt for the chat, and is refused (`stale_context`) when a message shown then was edited or deleted since.
- **An unknown outcome is said.** A send with no answer from Telegram is reported and journaled as unknown, counted in the hourly limit, and never repeated by the server.
- **Read-only.** `read_only` in the config or `TG_INBOX_READ_ONLY` in the environment removes the five tools that write; the environment can switch writing off, never back on against the config.
- **A journal without texts.** `audit.log` keeps time, tool, ids and counts — no texts or names. A call whose line cannot be written does not run.
- **Errors without texts.** A Telegram error reaches the model and the journal as its class and code; its own text, which may quote the request, does not.

## Where the data goes

tg-inbox itself talks to Telegram and to nothing else. What a tool returns — the texts and names of the chats Claude opened — goes to the MCP client and from there to the model behind it: with Claude Code, to the provider your Claude Code is set up with, under that provider's terms. The server cannot see or limit that. What limits it is what the server never returns: closed chats, `exclude`, `exclude_folders`, channels, the archive, Saved Messages, and token-like strings, which are masked.

## What is not

- Anyone who can run code as your OS user can read the session file. Keep the machine's disk encrypted and your user account to yourself.
- What you approve is sent. Read the text before you say yes.
- **The yes is Claude Code's, not the server's.** The server cannot tell your approval from the model's own call: the prompt before a write is the `permissions.ask` rule. A `PermissionRequest` hook can approve a call without asking you, and `dontAsk` mode or a headless run (`claude -p`) refuses it instead of asking. Another MCP client has no such rule at all — run it read-only. `doctor` reads the user settings file only; project and managed settings and what a running session applies it cannot see.
- **A session with other tools.** A message can try to talk the model into using a shell, files or the web that the same session has. The server marks every text as data; it cannot stop the client's other tools. `agents/tg-triage.md` is a session with the tg-inbox tools only.
- **The check before a send is not atomic.** Between the last look at the chat and Telegram taking the message, a moment remains in which a message can still be edited. A message deleted outside the page that was read is not noticed.
- **An unknown outcome stays unknown** until someone looks: the server does not know whether the message arrived. For a text sent now the next send is refused while the chat has a newer message; a reaction and a scheduled text have no such second line — look before repeating.
- **A list is the newest 500 chats.** Older ones are not looked at; the answer says `scan_limit_reached`.
- **The journal is metadata.** Chat ids, message ids, counts and times say who you talk to and when, to anyone who can read the file (0600).
- **Promises and noise flags are wording, not understanding.** `promise_overdue`, `they_promised`, `likely_closed` are hints for triage; nothing is hidden or sent because of them unless you ask.

## Reporting a vulnerability

Please report it privately: [open a security advisory](https://github.com/morgunovtech/tg-inbox/security/advisories/new) in this repository, or write to s@morgunov.tech. Do not open a public issue for it.
