# tg-inbox

[![CI](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml/badge.svg)](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An MCP server that lets [Claude Code](https://claude.com/claude-code) read and triage **your own** Telegram account and answer in it — only after you approve the exact text. One Python file run with [uv](https://docs.astral.sh/uv/), on [Telethon](https://github.com/LonamiWebs/Telethon); no third-party Telegram MCP code.

Ask Claude «what do I need to answer in Telegram?» and it lists the chats where someone waits for you, the promises you made and did not keep, the group mentions — then drafts the answers. Before a draft it shows what is easy to miss across chats: you already answered that person in a group you share, you already said hello today, two people share a first name. Nothing is written to Telegram until you say yes, and Claude Code asks you again before every write.

What Claude reads — the texts of the chats it opens — goes to the model behind your Claude Code, as everything Claude reads does; closed chats never get that far. Where the line runs, and what the server cannot promise: [SECURITY.md](SECURITY.md).

**Why one more Telegram MCP.** A Telegram session is a key to the whole account: whoever holds it reads every chat and writes as you. Here that key is guarded in code, not in a prompt — a fixed allowlist of Telegram requests, chats that are never shown (login codes, bot tokens), no forwarding or uploading at all, no deleting except a message it sent itself, and a journal without texts. The model never sees the session, the API hash or your phone number.

## Requirements

- macOS or Linux, Python 3.12 or newer, [uv](https://docs.astral.sh/uv/)
- Claude Code (any MCP client over stdio works; the confirmation before a write is Claude Code's, not the server's — with another client, run it [read-only](#read-only))
- A Telegram account and an API app of your own; Telegram Premium only for `transcribe`

## What Claude can do with it

| Tool | What it does | Changes anything in Telegram? |
|---|---|---|
| `list_chats` | chats with unread counts, folders, mute state | no |
| `waiting_for_reply` | chats where the last word is not yours, short by default: your own last message, overdue promises (also where your promise is the last word, up to 60 days back), their promises (`they_promised`), group mentions, `answered_elsewhere` (you wrote after their message in a group you share where they write too), `scheduled_reply` (a text you scheduled there still waits), `namesakes` (people with one first name), noise flags (`likely_closed`, `unsolicited`, `bot_mention`; `hide_closed=true` hides them and says how many of each in `hidden_by`, never an overdue promise) | no |
| `read_chat` | messages of one chat; for a person also `greeted_today` (hellos already said today) and `answered_elsewhere`; `promises` (messages that read like a promise, yours and theirs, with the time each is due) and `scheduled` (your texts waiting in the chat's scheduled list) | no — no read receipts |
| `read_chats` | the latest messages of up to 20 chats in one call, over one connection, with `namesakes`; chats that did not fit are named in `not_read` | no — no read receipts |
| `search_messages` | search one chat or all of them | no |
| `lookup_person` | who a @username or a user id is: a contact or not, an existing chat, shared groups — Claude calls it before drafting to a person, so a first name is never taken for a person | no |
| `get_media` | a document, photo, voice or video of a message into a private folder (`tg-inbox-media` in the temporary folder, 0700, up to 50 MB; files older than a day go when the server starts and on a later `get_media`) | no — the download cannot mark anything read or listened |
| `list_folders` | your Telegram folders: id, name, rules, the chats in each | no |
| `send_replies` | replies, follow-ups, reactions and first messages, all approved ones in one call; a text can be scheduled (`schedule_at`, ISO 8601 with an offset) into Telegram's own scheduled messages, and `chat: "me"` with `schedule_at` is a reminder in your Saved Messages | yes — behind your confirmation |
| `fix_sent` | corrects the text of a message `send_replies` sent in the last 48 hours, or deletes it for everyone; not scheduled ones | yes — behind your confirmation |
| `mark_read` | marks chats read without answering; when it fails half-way, it names the chats already marked | yes — behind your confirmation |
| `transcribe` | Telegram's transcript of up to 10 voice and video messages of one chat (Premium) | yes — Telegram shows the sender the voice as listened; behind your confirmation |
| `edit_folder` | creates a folder with chats, or adds and removes chats in one; never deletes a folder or changes a shared one | yes — behind your confirmation |

## Safety, enforced in code

- **Allowlist of Telegram requests.** The client checks every API request before it leaves the process — all of them pass Telethon's `_call`, which the client overrides; only the connection's own handshake is Telethon's: reading requests always, file downloads only inside `get_media`, writing requests (send, react, mark read, transcribe, change a folder) only inside the write tools; a folder change that would delete the folder never passes. Editing and deleting pass only inside `fix_sent` and only for the id of a message it found in its own journal. Forwarding, uploads, contacts and settings cannot pass.
- **Hidden chats.** Telegram's service chats with login codes (777000, 489000), @BotFather, @SpamBot, anything in `exclude` of the config and every chat of the Telegram folders in `exclude_folders` are never shown — not as a chat, not in search, not as a sender or the source of a forward. Saved Messages, channels and the archive are not listed; Saved Messages only take a scheduled reminder and are never read.
- **Untrusted text.** Every name, message and transcript comes back marked as data written by other people; invisible and direction-changing characters are made visible; secrets that look like tokens are masked.
- **Answers only after your yes.** Each reply names the newest message read (`seen_up_to`); a chat with a newer message is refused, a scheduled reply too (a reaction cannot be scheduled). A first message goes only to a person, never to a group or a bot, and at most 5 new chats an hour; at most 60 sent parts an hour in total.
- **Answers only to what was shown.** An id proves no reading, so the journal keeps a receipt of every `read_chat` and `read_chats`: which messages were shown and their newest edit — no text. `send_replies` takes a chat only with such a receipt from the last 48 hours, reads the same messages again and refuses with `stale_context` when one of them was edited or deleted since. A quoted message (`reply_to`) and a reaction's target must be messages of that chat.
- **No blind repeats.** A send that got no answer from Telegram — a lost connection, a timeout — is reported as «outcome unknown», never as «not sent»: it is counted in the hourly limit, written to the journal, and Claude is told to look at the chat before anything else. A text that already waits in a chat's scheduled messages is not scheduled twice.
- **An answer says what it did not cover.** `scan_limit_reached` (the list is the newest 500 chats), `not_looked_at`, `not_read`, `truncated` (a page cut to fit one answer; the cursor continues it), `hidden_by`, `partial`, `greeted_unchecked`, `elsewhere_unchecked`: silence is never «nothing there».
- **Only its own messages can be changed.** `fix_sent` takes a message only if the journal says tg-inbox sent it to that chat in the last 48 hours; what you or others wrote it cannot edit or delete.
- **Folders only after your yes.** `edit_folder` takes only chats the server shows (no archive, channels or closed chats), keeps a folder's name, icon and rules, and refuses a change that would leave it empty: deleting a folder stays yours, in Telegram.
- **Journal without texts.** `~/.local/state/tg-inbox/audit.log` (0600): time, tool, chat ids, counts, message ids, folder ids. No texts, names, folder names or emoji.
- **One login, yours.** Only `tg-inbox login` in a terminal signs in. The server never asks for a phone number or a code.

## Setup

1. Create an app at <https://my.telegram.org/apps> and keep `api_id` and `api_hash` in a `KEY=value` file outside any repo:
   ```
   TG_API_ID=…
   TG_API_HASH=…
   ```
2. Point the config at it — `~/.config/tg-inbox/config.json`:
   ```json
   {"credentials_file": "~/.config/tg-inbox/telegram.env", "exclude": []}
   ```
   Optional keys:

   | Key | What it does |
   |---|---|
   | `exclude` | chat ids or @usernames never to show. Prefer the id (`list_chats` shows it): a chat that changes its @username opens again |
   | `exclude_folders` | names of your Telegram folders whose chats are never shown, such as `["Личное"]` — the chats named in the folder and the ones it takes by a rule (contacts, groups…). A name no folder has stops every call: a renamed folder must not open its chats without a word |
   | `timezone` | your IANA time zone, such as `"Asia/Tashkent"`: «today», «tomorrow» and «already said hello today» are counted by your day, not by the machine's |
   | `read_only` | `true` takes the five tools that write away: [read-only](#read-only) |
   | `session_dir` | default `~/.local/state/tg-inbox`; another tool that keeps a Telethon session may share it, the lock file is shared too |

   The first run adds `account_id`, and later runs refuse a session of another account. A config that is not valid JSON, or holds a value of the wrong kind, stops every call with the key named: a half-understood list of closed chats closes nothing for sure.
3. Sign in, in a terminal (needs [uv](https://docs.astral.sh/uv/)):
   ```bash
   bin/tg-inbox login
   ```
4. Register it for every Claude Code session and make Claude Code ask before each write:
   ```bash
   claude mcp add --scope user tg-inbox -- "$PWD/bin/tg-inbox"
   ```
   and in `~/.claude/settings.json`:
   ```json
   {"permissions": {"ask": ["mcp__tg-inbox__send_replies", "mcp__tg-inbox__fix_sent", "mcp__tg-inbox__mark_read", "mcp__tg-inbox__transcribe", "mcp__tg-inbox__edit_folder"]}}
   ```
5. Check the setup — offline, without opening the session, changing nothing:
   ```bash
   bin/tg-inbox doctor
   ```
   It looks at the config, the credentials, the session file, the file modes and the `permissions.ask` rules in `~/.claude/settings.json`, and names each one that is missing. It reads that one settings file: what a running Claude Code applies (project and managed settings, hooks) it cannot see.
6. Start a new Claude Code session and ask: «what do I need to answer in Telegram?» — in any language.

`bin/tg-inbox logout` ends the session on Telegram's side and deletes its file.

### A session that can do nothing but Telegram

Message texts are other people's, and a text can try to talk Claude into something. In an ordinary session Claude also has a shell, your files and the web. [`agents/tg-triage.md`](agents/tg-triage.md) is a Claude Code agent with the tg-inbox tools and nothing else:

```bash
mkdir -p ~/.claude/agents && cp agents/tg-triage.md ~/.claude/agents/
claude --agent tg-triage
```

Whatever a message says, that session has no shell to run it in and no file to read. The agent file sets no permission mode of its own: the `permissions.ask` rules are your settings, and Claude Code's documentation says a subagent inherits them — for a session started with `--agent` it does not say so in as many words, so see once that Claude Code asks before the first write there. The agent cannot open a file `get_media` saved — it gives you the path. Copy the file again after an update.

### Read-only

`"read_only": true` in the config, or `TG_INBOX_READ_ONLY=1` in the server's environment, takes the five tools that write away: they are not listed and a call to one is refused, so nothing in Telegram can change — no message, no reaction, no read mark, no «listened» on a voice message. Claude reads, triages and drafts; you send from Telegram yourself. Use it with an MCP client that does not ask before a tool call, or for the first days with a new setup.

```bash
claude mcp add --scope user --env TG_INBOX_READ_ONLY=1 tg-inbox -- "$PWD/bin/tg-inbox"
```

## Checks

The same as CI:

```bash
uvx ruff check bin/tg-inbox tests
uv run --isolated --no-project --python 3.12 python3 -I -B tests/test_tg_inbox.py   # without Telethon: the fakes only
uv run --no-project --python 3.12 --with telethon==1.46.0 --with morgunov-botkit==0.2.0 python3 -B tests/test_tg_inbox.py
```

No test touches the network.

## What it creates outside the repo

| Resource | Where | How to remove |
|---|---|---|
| Telegram session «tg-inbox» | Telegram → Settings → Devices; the file `telegram.session` in `session_dir` | `bin/tg-inbox logout` |
| The API app | my.telegram.org/apps | delete the app there |
| The MCP registration | `~/.claude.json` | `claude mcp remove --scope user tg-inbox` |
| The five `permissions.ask` rules | `~/.claude/settings.json` | remove the five entries from the `permissions.ask` list, keeping the JSON valid (no trailing comma) |
| The agent `tg-triage`, if you copied it | `~/.claude/agents/tg-triage.md` | delete the file |
| The API credentials | the file named by `credentials_file` in the config | read the path before deleting the config; delete the file unless another tool uses it |
| Config | `$XDG_CONFIG_HOME/tg-inbox/` (default `~/.config/tg-inbox/`) | delete the folder |
| Journal and session | `$XDG_STATE_HOME/tg-inbox/` (default `~/.local/state/tg-inbox/`), and `session_dir` if the config sets one | delete the folder; in a shared `session_dir`, only `telegram.session` |
| Downloads | `tg-inbox-media` in `$TMPDIR`, or where `python3 -c 'import tempfile; print(tempfile.gettempdir())'` points when `TMPDIR` is unset | delete the folder |

## Removing it completely

Go through the table above, then delete your local clone.

## Security

The threat model and how to report a vulnerability: [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
