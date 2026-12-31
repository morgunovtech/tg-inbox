# tg-inbox

**Zero Inbox in Telegram: Claude goes through your chats, shows who is waiting for your answer and which promises look overdue, drafts the replies and suggests what to archive, mute or leave.** It runs on your computer with [Claude Code](https://claude.com/claude-code), and every message and change waits for your approval; the one exception, off by default, hides new stories on a schedule.

[![CI](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml/badge.svg)](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

It is for managers whose work runs in Telegram and who can't afford to miss a message. По-русски: [README.ru.md](README.ru.md).

<img src="docs/images/triage.png" width="720" alt="A drawn example with invented people: Claude's numbered list of who needs a decision, a reply or a promised file and what is noise, the owner's «2 yes, 3 yes, 5 yes», and the confirmation before sending.">

*A drawn example: the people, chats and messages are made up, and the real Claude Code window looks different.*

## What a morning looks like

You ask: «What do I need to answer in Telegram?» Claude comes back with one numbered list, the most urgent first: what only you can decide, what needs a reply, what you promised, what others owe you, and what is probably noise. You answer by number: «2 yes, 3 yes». Claude Code asks you to confirm, and the replies go out.

## What it does for you

- **Shows who is waiting.** Chats where the last word is not yours, including the ones you opened and forgot, and groups with a mention you haven't opened.
- **Keeps promises in sight.** Yours that are overdue, and what others promised you, with a reminder in Saved Messages if you want one.
- **Drafts replies from the chat itself.** It notices that you already answered this person in a shared group, already said hello today, or know two people with the same first name. Before a draft it looks through the last 12 months of the chat: what each side promised, which files were sent, which questions seem to be left open.
- **Leaves the last word to you.** A reply can wait in the chat's input field for you to finish, and a scheduled one can be changed or cancelled.
- **Cuts the noise.** It goes through every chat, the archive and channels too, and suggests what to archive, mute, leave or put in a folder.
- **Reads quietly.** Reading marks nothing as read, so senders see no read receipt. An approved reply or reaction does mark the chat as read at once, even when the text is scheduled for later; if you want to come back to it, ask to keep the chat unread.

## What stays under your control

**You approve every change.** Claude shows the exact text or list of chats, then Claude Code asks again before the change. That second question comes from the rules in step 4 of the setup, so don't skip them: tg-inbox itself cannot tell your yes from Claude's own call. To rule out sending altogether, start in [read-only](docs/CONFIG.md#read-only) mode. One exception, off until you turn it on: a [schedule that hides new stories](docs/CONFIG.md#hiding-stories-by-itself) without asking each time.

**Some things it cannot do at all.** It cannot forward messages, upload files, delete a chat or change your account settings. Leaving a chat has no undo, so each one is named to you first.

**What Claude reads goes to the model** behind your Claude Code, under your provider's terms: chat names, last messages and the text of the chats it opens. tg-inbox itself talks only to Telegram. Telegram's login codes are never shown. To keep a chat or a folder out, name it in the [config](docs/CONFIG.md#keys); archiving does not hide it.

**What it can miss.** A triage covers the newest 500 chats and the last 14 days unless you ask for more days. An overdue promise of yours is found up to 60 days back only in a private chat where it is still the last message. The archive is looked at when you ask. Promises are recognised by common Russian and English phrases, so an unusual one can slip by; so can an open question. What was said in voice messages is not in that look. A search returns up to 50 messages. When a list of chats or a search is cut short, tg-inbox says so.

More: [how the limits are enforced](docs/SAFETY.md), [the threat model and how to report a vulnerability](SECURITY.md).

## What you need

- A Mac or a Linux computer with a terminal, Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).
- [Claude Code](https://claude.com/claude-code).
- A Telegram account and your own API app (step 1).

tg-inbox is free. Claude Code is separate, and this work counts towards your usage of it. Telegram Premium is needed only for transcripts of voice messages.

## Setup

Get the code. Claude Code will run it from this folder, so don't move it later:

```bash
git clone https://github.com/morgunovtech/tg-inbox.git ~/tg-inbox
cd ~/tg-inbox
mkdir -p ~/.config/tg-inbox
```

1. Create an app at <https://my.telegram.org/apps>. Put its two values into `~/.config/tg-inbox/telegram.env`, and never into a chat with Claude:
   ```
   TG_API_ID=…
   TG_API_HASH=…
   ```
   Close the file to other users: `chmod 600 ~/.config/tg-inbox/telegram.env`.
2. Create `~/.config/tg-inbox/config.json` (with `XDG_CONFIG_HOME` set: `$XDG_CONFIG_HOME/tg-inbox/config.json`, the only one tg-inbox reads then). To keep chats from Claude, put them in one Telegram folder and write its name in `exclude_folders`, exactly as in Telegram; with nothing to hide, leave the list empty:
   ```json
   {"credentials_file": "~/.config/tg-inbox/telegram.env", "exclude_folders": []}
   ```
3. Sign in. You type your phone number, the login code and, if you have one, your two-step password:
   ```bash
   bin/tg-inbox login
   ```
4. Connect it to Claude Code:
   ```bash
   claude mcp add --scope user tg-inbox -- "$PWD/bin/tg-inbox"
   ```
   Then make Claude Code ask before every change: add this to `~/.claude/settings.json`, merging it with what is there:
   ```json
   {"permissions": {"ask": ["mcp__tg-inbox__send_replies", "mcp__tg-inbox__fix_sent", "mcp__tg-inbox__mark_read", "mcp__tg-inbox__mark_unread", "mcp__tg-inbox__transcribe", "mcp__tg-inbox__edit_folder", "mcp__tg-inbox__archive_chats", "mcp__tg-inbox__mute_chats", "mcp__tg-inbox__leave_chats", "mcp__tg-inbox__rename_contacts", "mcp__tg-inbox__hide_stories", "mcp__tg-inbox__delete_saved", "mcp__tg-inbox__save_drafts"]}}
   ```
5. Check the setup. It works offline and names what is missing, except the connection to Claude Code, which `claude mcp list` shows.
   ```bash
   bin/tg-inbox doctor
   ```
6. Install the triage assistant and start it. It has the Telegram tools only: no shell, no files, no web.
   ```bash
   mkdir -p ~/.claude/agents && cp agents/tg-triage.md ~/.claude/agents/
   claude --agent tg-triage
   ```
   Ask: «What do I need to answer in Telegram?», in any language. Before the first change, check that Claude Code really asks you ([why](docs/CONFIG.md#a-session-that-can-do-nothing-but-telegram)).

## Under the hood

tg-inbox is an MCP server: one Python file on [Telethon](https://github.com/LonamiWebs/Telethon).

- [Tools](docs/TOOLS.md) and what each one changes in Telegram.
- [Configuration](docs/CONFIG.md): all keys, read-only, [Saved Messages](docs/CONFIG.md#saved-messages) (closed until you open them), [Hiding stories by itself](docs/CONFIG.md#hiding-stories-by-itself), other MCP clients.
- [Changelog](CHANGELOG.md).

### Checks

The same as CI; no test touches the network:

```bash
uvx ruff check bin/tg-inbox tests
uv run --isolated --no-project --python 3.12 python3 -I -B tests/test_tg_inbox.py   # without Telethon: the fakes only
uv run --no-project --python 3.12 --with telethon==1.46.0 --with morgunov-botkit==0.4.0 python3 -B tests/test_tg_inbox.py
```

## What it creates outside the repo

| Resource | Where | How to remove |
|---|---|---|
| Telegram session «tg-inbox» | Telegram → Settings → Devices; the file `telegram.session` in `session_dir` | `bin/tg-inbox logout` |
| The API app | my.telegram.org/apps | delete the app there |
| The MCP registration | `~/.claude.json` | `claude mcp remove --scope user tg-inbox` |
| The thirteen `permissions.ask` rules | `~/.claude/settings.json`, or `$CLAUDE_CONFIG_DIR/settings.json` when that is set | remove the thirteen entries from the `permissions.ask` list, keeping the JSON valid (no trailing comma) |
| The `permissions.allow` rule for `hide_stories`, if you added it | the same file | remove `mcp__tg-inbox__hide_stories` from the `permissions.allow` list |
| The agent `tg-triage`, if you copied it | `~/.claude/agents/tg-triage.md` | delete the file |
| The schedule of `hide-stories`, if you turned it on | `~/Library/LaunchAgents/tech.morgunov.tg-inbox-stories.plist`, the log `~/Library/Logs/tg-inbox-stories.log` | `bin/tg-inbox hide-stories off` — before `logout` and before deleting the clone —, then delete the log |
| The schedule of `queue`, if you turned it on | `~/Library/LaunchAgents/tech.morgunov.tg-inbox-queue.plist`, the log `~/Library/Logs/tg-inbox-queue.log`, the lists `~/.local/state/tg-inbox/queue.json` | `bin/tg-inbox queue off` — before `logout` and before deleting the clone —, then delete the log |
| The API credentials | the file named by `credentials_file` in the config | read the path before deleting the config; delete the file unless another tool uses it |
| Config | `$XDG_CONFIG_HOME/tg-inbox/` (default `~/.config/tg-inbox/`) | delete the folder |
| Journal and session | `$XDG_STATE_HOME/tg-inbox/` (default `~/.local/state/tg-inbox/`), and `session_dir` if the config sets one | delete the folder; in a shared `session_dir`, only `telegram.session` |
| Downloads | `tg-inbox-media` in `$TMPDIR`, or where `python3 -c 'import tempfile; print(tempfile.gettempdir())'` points when `TMPDIR` is unset | delete the folder |
| SonarQube Cloud: the project `morgunovtech_tg-inbox2` (automatic analysis, no token here) and its GitHub App on this repository | sonarcloud.io; GitHub → Settings → Applications | delete the project on sonarcloud.io, remove the repository from the app's installation |

## Removing it completely

If the schedule of `hide-stories` or `queue` is on, run `bin/tg-inbox hide-stories off` and `bin/tg-inbox queue off` first; a cron job or a systemd timer you set for them yourself, remove where you set it. Then go through the table above, starting with `logout`, and delete your local clone.

## License

[MIT](LICENSE)
