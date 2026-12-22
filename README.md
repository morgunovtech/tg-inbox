# tg-inbox

[![CI](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml/badge.svg)](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An MCP server that lets [Claude Code](https://claude.com/claude-code) read and triage **your own** Telegram account, answer in it and keep it tidy — only after you approve the exact text or the exact list of chats. One Python file run with [uv](https://docs.astral.sh/uv/), on [Telethon](https://github.com/LonamiWebs/Telethon); no third-party Telegram MCP code.

Ask Claude «what do I need to answer in Telegram?» and it lists the chats where someone waits for you, the promises you made and did not keep, the group mentions — then drafts the answers. Before a draft it shows what is easy to miss across chats: you already answered that person in a group you share, you already said hello today, two people share a first name. Ask it to tidy the account and it goes through every chat — the main list, the archive, the channels — and proposes what to archive or take back, mute or unmute, leave, keep, or gather in a folder, and which folder to mute whole. If you open your Saved Messages to it, it goes through them too, so that what is worth keeping moves into your notes and files and the rest is deleted. Nothing is written to Telegram until you say yes, and Claude Code asks you again before every write.

What Claude reads — the texts of the chats it opens — goes to the model behind your Claude Code, as everything Claude reads does; closed chats never get that far. Where the line runs, and what the server cannot promise: [SECURITY.md](SECURITY.md).

**Why one more Telegram MCP.** A Telegram session is a key to the whole account: whoever holds it reads every chat and writes as you. Here that key is guarded in code, not in a prompt — a fixed allowlist of Telegram requests, chats that are never shown (login codes, bot tokens), no forwarding or uploading at all, no deleting except a message it sent itself and, once you open them, messages of your own Saved Messages you named, no leaving except a group or a channel you approved by name, and a journal without texts. The model never sees the session, the API hash or your phone number.

## Requirements

- macOS or Linux, Python 3.12 or newer, [uv](https://docs.astral.sh/uv/)
- Claude Code (any MCP client over stdio works; the confirmation before a write is Claude Code's, not the server's — with another client, run it [read-only](#read-only))
- A Telegram account and an API app of your own; Telegram Premium only for `transcribe`

## What Claude can do with it

| Tool | What it does | Changes anything in Telegram? |
|---|---|---|
| `list_chats` | chats with unread counts, folders, mute state; the main list, or the archive with `archived=true` | no |
| `overview_chats` | every chat of the account in one list — the main list, the archive, channels — for deciding what to tidy, without a message text: kind, `archived`, `muted` (`muted_until`, or `muted_by_default` when it is the account's setting for that kind of chat), folders, unread, the last message's date, your own part (`my_last` or `never_wrote`), and for a group or a channel `public`, `creator`, `admin`, `members`. Filters (`archived`, `kinds`, `muted`, `folder`, `query`, `quiet_days`), `sort`, pages; `totals` counts the whole account; `own_activity=false` skips your own part for a faster first pass. The account is read once and kept in the server's memory for 10 minutes, with its folders, so the pages are one list and a filter gives the same chats on each (`as_of`; `refresh=true` reads it again) | no |
| `waiting_for_reply` | chats where the last word is not yours, short by default: your own last message, overdue promises (also where your promise is the last word, up to 60 days back), their promises (`they_promised`), group mentions, `answered_elsewhere` (you wrote after their message in a group you share where they write too), `scheduled_reply` (a text you scheduled there still waits), `my_reaction` (your own reaction on their last message), `namesakes` (people with one first name), `birthdays_today` (your contacts whose birthday is today and who show it to you, waiting for you or not; one whose chat is in the archive only with `archived=true`), noise flags (`likely_closed`, `unsolicited`, `bot_mention`; `hide_closed=true` hides them and says how many of each in `hidden_by`, never an overdue promise); `archived=true` looks through the archive instead | no |
| `read_chat` | messages of one chat — a person, a bot, a group, a channel, in the main list or the archive; for a person also `greeted_today` (hellos already said today) and `answered_elsewhere`; `promises` (messages that read like a promise, yours and theirs, with the time each is due) and `scheduled` (your texts waiting in the chat's scheduled list); `my_reaction` on a message you have reacted to | no — no read receipts |
| `read_chats` | the latest messages of up to 20 chats in one call, over one connection, with `namesakes`; chats that did not fit are named in `not_read`; `new_only=true` is a second look in the same session: only what came since a chat was shown (`shown_up_to`), or, when a message shown before was edited or deleted, all of it once more (`shown_again`) | no — no read receipts |
| `search_messages` | search one chat (a channel or an archived one too) or all chats of the main list; `archived=true` searches the archive's chats; `days` keeps to the last so many days | no |
| `lookup_person` | who a @username or a user id is: a contact or not, an existing chat, shared groups, the `birthday` if they show it to you (`birthday_today`) — Claude calls it before drafting to a person, so a first name is never taken for a person | no |
| `get_media` | a document, photo, voice or video of a message into a private folder (`tg-inbox-media` in the temporary folder, 0700, up to 50 MB, or `media_max_mb` of the config; files older than a day go when the server starts and on a later `get_media`); `chat: "me"` takes a file from Saved Messages once they are open, never a key or a certificate (`.pfx`, `.p12`, `.pem`, `.kdbx`…) | no — the download cannot mark anything read or listened |
| `list_folders` | your Telegram folders: id, name, rules, the chats named in each — people, bots, groups and channels, archived ones marked | no |
| `read_saved` | your Saved Messages, a page at a time, for sorting them into notes, lists and files: the text, `links` (addresses hidden behind words or on buttons), `preview` (the page behind a link), `source` (the channel post), `quote` with `quote_from`, `place`, the file with its `size`, `album`; `masked`, `cut` and `withheld` mark a message that is not shown whole. Closed until you set [`saved_messages`](#saved-messages) | no |
| `list_stories` | whose stories stand in the row above your chat list now — people, channels, groups, bots, with how many each — or, with `hidden=true`, whose are hidden; only authors with a story up now | no — no story is marked viewed |
| `send_replies` | replies, follow-ups, reactions and first messages, all approved ones in one call, one reply per chat; a text can be scheduled (`schedule_at`, ISO 8601 with an offset) into Telegram's own scheduled messages, and `chat: "me"` with `schedule_at` is a reminder in your Saved Messages (so one reminder a call); a reaction that is already there stops nothing (`reaction_unchanged`) | yes — behind your confirmation |
| `fix_sent` | corrects the text of a message `send_replies` sent in the last 48 hours, or deletes it for everyone; not scheduled ones | yes — behind your confirmation |
| `mark_read` | marks chats read without answering; when it fails half-way, it names the chats already marked | yes — behind your confirmation |
| `transcribe` | Telegram's transcript of up to 10 voice and video messages of one chat (Premium) | yes — Telegram shows the sender the voice as listened; behind your confirmation |
| `edit_folder` | creates a folder with chats, or adds and removes chats in one — any chat that is not closed, a channel or an archived one too; never deletes a folder or changes a shared one | yes — behind your confirmation |
| `archive_chats` | moves up to 100 chats into the archive or back to the main list; per chat `archived` / `unarchived`, `unchanged`, `failed`, `unknown`, `not_done` | yes — behind your confirmation |
| `mute_chats` | mutes or unmutes up to 100 chats, or every chat Telegram shows in one folder now; `until` ends the mute at a moment. Telegram has no mute for a folder itself, so the chats are changed one by one and a chat that joins the folder later is not covered (`folder_chats`, `closed_skipped`, `folder_unchecked`, `left_for_next_call` — the next hundred of those are named, `not_done`) | yes — behind your confirmation |
| `leave_chats` | you leave up to 10 groups or unsubscribe from channels; never a chat with a person or a bot, never a chat you created; a private one only when named in `invite_only` too. Per chat `rejoin`: by @username, or invite only | yes — no undo; behind your confirmation |
| `rename_contacts` | gives up to 30 of your contacts another first and last name — in your account only: the person is not told, and their profile stays as it is. Each line carries the name as it is now (`current_name`); the answer gives the old one back (`was`), so a rename can be undone; `was_inexact` marks an old name that cannot be given back exactly (hidden characters, no first name). Never adds a contact | yes — behind your confirmation |
| `hide_stories` | takes stories off the row above your chat list: of the authors you name, or of everyone shown there now, up to 100 a call (`left_for_next_call` says how many wait for the next). `hide=false` with their ids puts them back. Telegram keeps hidden stories in the archived chats; the author is not told. Somebody who posts for the first time later is shown until the next call | yes — behind your confirmation, or by [a standing yes](#hiding-stories-by-itself) |
| `delete_saved` | deletes up to 50 of your Saved Messages, 300 an hour — only ones `read_saved` showed whole in the last 48 hours and nobody edited since; answers `deleted`, `failed` (still there), `already_gone` | yes — no undo; behind your confirmation |

## Safety, enforced in code

- **Allowlist of Telegram requests.** The client checks every API request before it leaves the process — all of them pass Telethon's `_call`, which the client overrides; only the connection's own handshake is Telethon's: reading requests always, file downloads only inside `get_media`, writing requests (send, react, mark read, transcribe, change a folder, move a chat into the archive or back, mute or unmute one chat, hide or show one author's stories) only inside the write tools; a folder change that would delete the folder never passes, a move goes only into the archive or out of it, and a mute goes to one chat, never to the account's default settings. Editing and deleting pass only inside `fix_sent` and only for the id of a message it found in its own journal; deleting also inside `delete_saved`, only for the Saved Messages it has just checked. Leaving passes only inside `leave_chats`, only for the chat it has just checked, and takes only you out of a group — nobody else, and no history is deleted for others. A contact's name passes only inside `rename_contacts`, only for the contact it has just checked, and never with the permission to see your phone number. Forwarding, uploads, deleting a contact and the account's settings cannot pass.
- **Hidden chats.** Telegram's service chats with login codes (777000, 489000), @BotFather, @SpamBot, anything in `exclude` of the config and every chat of the Telegram folders in `exclude_folders` are never shown — not as a chat, not in search, not as a sender or the source of a forward — and no tool archives, mutes, leaves or files them; `overview_chats` only counts them (`closed_chats`). Saved Messages take a scheduled reminder and are otherwise closed, until you open them with `saved_messages`; even then the lists, the searches and `read_chat` leave them out. The archive and channels are not closed: triage leaves them out (channels are listed by `overview_chats` only, the archive with `archived=true`), and `read_chat` opens any of them. To keep a chat from Claude, put it in `exclude` or its folder in `exclude_folders` — archiving it does not.
- **Untrusted text.** Every name, message and transcript comes back marked as data written by other people; invisible and direction-changing characters are made visible; secrets that look like tokens are masked.
- **Answers only after your yes.** Each reply names the newest message read (`seen_up_to`); a chat with a newer message is refused, a scheduled reply too (a reaction cannot be scheduled). A first message goes only to a person, never to a group or a bot, and at most 5 new chats an hour; at most 60 sent parts an hour in total.
- **Answers only to what was shown.** An id proves no reading, so the journal keeps a receipt of every `read_chat` and `read_chats`: which messages were shown and their newest edit — no text. `send_replies` takes a chat only with such a receipt from the last 48 hours, reads the same messages again and refuses with `stale_context` when one of them was edited or deleted since. A quoted message (`reply_to`) and a reaction's target must be messages of that chat.
- **No blind repeats.** A send that got no answer from Telegram — a lost connection, a timeout — is reported as «outcome unknown», never as «not sent»: it is counted in the hourly limit, written to the journal, and Claude is told to look at the chat before anything else. A text that already waits in a chat's scheduled messages is not scheduled twice.
- **An answer says what it did not cover.** `scan_limit_reached` (the list is the newest 500 chats), `not_looked_at`, `not_read`, `truncated` (a page cut to fit one answer; the cursor continues it), `hidden_by`, `partial`, `greeted_unchecked`, `elsewhere_unchecked`, `my_last_unchecked` (your own part was not looked up for that many chats), `folder_unchecked`, `left_for_next_call`, `chats_unchecked` (`list_folders` when Telegram asked to wait: the folders without their chats), `birthdays_unchecked` and `birthday_unchecked` (Telegram did not say whose birthday it is), `muted_unchecked` (the account's default mutes could not be read: `muted` is each chat's own setting only), and per chat of a change `failed`, `unknown`, `not_done`: silence is never «nothing there». `overview_chats` looks through the newest 3000 chats of the main list and of the archive, and says `scan_limit_reached` with the list (`scan_limit_in`) when one is longer.
- **Only its own messages can be changed.** `fix_sent` takes a message only if the journal says tg-inbox sent it to that chat in the last 48 hours; what you or others wrote it cannot edit or delete.
- **Saved Messages are deleted only as they were shown.** `delete_saved` takes the ids of messages `read_saved` showed whole — the journal proves it — looks at each again, and refuses the whole call when one is not in Saved Messages (Telegram takes a bare id, which could belong to any private chat) or was edited since. It cannot know whether a copy was made elsewhere: that is for Claude to check and for you to ask.
- **Folders only after your yes.** `edit_folder` takes any chat that is not closed — a channel or an archived one too — keeps a folder's name, icon and rules, and refuses a change that would leave it empty: deleting a folder stays yours, in Telegram.
- **Tidying only after your yes, chat by chat.** `archive_chats`, `mute_chats` and `leave_chats` check every chat before the first one is touched, write the list of ids to the journal before any request, and answer per chat: done, `unchanged`, `failed` (Telegram refused that chat), `unknown` (the request left and no answer came — not repeated), `not_done` (the call stopped before it), with `partial` and `stopped_by` on top. At most 300 moves and 300 mutes an hour.
- **Stories: hidden or shown again, nothing else.** `hide_stories` changes one author at a time and answers per author like the tools above, at most 300 an hour. It archives, mutes and leaves no chat. Marking a story viewed, reacting to it, posting and deleting are not on the allowlist, and neither is Telegram's switch for everyone at once: its documentation does not say whether it covers whoever posts later. Authors closed to tg-inbox are left as they are and counted (`closed_skipped`), so a story of theirs may stay in the row; `stories_unchecked` counts authors Telegram did not name, or named too briefly to tell whether they are closed or to change anything for them.
- **Leaving is the one change with no way back.** `leave_chats` takes at most 10 chats a call and 10 an hour, only chats `overview_chats` showed in the last 48 hours (the journal's proof, as for a reply), never a chat with a person or a bot — tg-inbox deletes no private chat and no history — and never a group or a channel you created. A private one (no @username, back only by an invite) must be named twice: in `chats` and in `invite_only`.
- **A new name only for the person you saw.** `rename_contacts` takes a contact by id (never by @username, which can pass to someone else) together with the name they have now, and stops before any change when Telegram shows another one; each contact is looked at again right before its own change, which leaves only a moment in which one you delete on another device would be added back ([SECURITY.md](SECURITY.md)); a person who is not your contact, a bot and a closed chat are refused. The contact's phone number and your private note on it are sent back with the new name. The answer says what did not come through: `unconfirmed` (Telegram's reply does not show the new name), `phone_changed`, `note_changed` (the note is read again after the change), `note_unchecked` (it could not be) — never the number or the note itself. An edit you make on another device in that same moment is overwritten, and no flag can show it. At most 100 contacts an hour.
- **Journal without texts.** `~/.local/state/tg-inbox/audit.log` (0600): time, tool, chat ids, counts, message ids, folder ids. No texts, names, folder names or emoji.
- **One login, yours.** Only `tg-inbox login` in a terminal signs in. The server never asks for a phone number or a code.

## Setup

1. Create an app at <https://my.telegram.org/apps> and keep `api_id` and `api_hash` in a `KEY=value` file outside any repo:
   ```
   TG_API_ID=…
   TG_API_HASH=…
   ```
   `TG_API_ID` and `TG_API_HASH` set in the server's environment take the place of the file's.
2. Point the config at it — `~/.config/tg-inbox/config.json`:
   ```json
   {"credentials_file": "~/.config/tg-inbox/telegram.env", "exclude": []}
   ```
   Optional keys:

   | Key | What it does |
   |---|---|
   | `exclude` | chat ids or @usernames never to show. Prefer the id (`list_chats` shows it): a chat that changes its @username opens again |
   | `exclude_folders` | names of your Telegram folders whose chats are never shown, such as `["Личное"]` — the chats named in the folder and the ones it takes by a rule (contacts, groups…). A name no folder has stops every call: a renamed folder must not open its chats without a word |
   | `timezone` | your IANA time zone, such as `"Asia/Tashkent"`: «today», «tomorrow», «already said hello today» and a birthday are counted by your day, not by the machine's |
   | `saved_messages` | `true` opens your Saved Messages to `read_saved`, `delete_saved` and `get_media`: [Saved Messages](#saved-messages). Default `false` |
   | `media_max_mb` | the largest file `get_media` downloads, in megabytes, 1 to 250. Default 50. While a file downloads, other sessions that use the same Telegram login wait and give up after a minute: 74 MB took two and a half minutes here, and a download is stopped after ten |
   | `read_only` | `true` takes the eleven tools that write away: [read-only](#read-only) |
   | `session_dir` | default `~/.local/state/tg-inbox`; another tool that keeps a Telethon session may share it, the lock file is shared too |

   The first run adds `account_id`, and later runs refuse a session of another account. A config that is not valid JSON, or holds a value of the wrong kind — a `null` too: leave the key out instead — stops every call with the key named: a half-understood list of closed chats closes nothing for sure.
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
   {"permissions": {"ask": ["mcp__tg-inbox__send_replies", "mcp__tg-inbox__fix_sent", "mcp__tg-inbox__mark_read", "mcp__tg-inbox__transcribe", "mcp__tg-inbox__edit_folder", "mcp__tg-inbox__archive_chats", "mcp__tg-inbox__mute_chats", "mcp__tg-inbox__leave_chats", "mcp__tg-inbox__rename_contacts", "mcp__tg-inbox__hide_stories", "mcp__tg-inbox__delete_saved"]}}
   ```
5. Check the setup — offline, without opening the session, changing nothing:
   ```bash
   bin/tg-inbox doctor
   ```
   It looks at `uv`, the config, the credentials, the session file and its lock, the file modes, the journal and the `permissions.ask` rules in `~/.claude/settings.json` (`$CLAUDE_CONFIG_DIR/settings.json` when that is set), and names each one that is missing. It reads that one settings file: what a running Claude Code applies (project and managed settings, hooks) it cannot see.
6. Start a new Claude Code session and ask: «what do I need to answer in Telegram?» — in any language.

`bin/tg-inbox logout` ends the session on Telegram's side and deletes its file.

### A session that can do nothing but Telegram

Message texts are other people's, and a text can try to talk Claude into something. In an ordinary session Claude also has a shell, your files and the web. [`agents/tg-triage.md`](agents/tg-triage.md) is a Claude Code agent with the tg-inbox tools and nothing else:

```bash
mkdir -p ~/.claude/agents && cp agents/tg-triage.md ~/.claude/agents/
claude --agent tg-triage
```

Whatever a message says, that session has no shell to run it in and no file to read. The agent file sets no permission mode of its own: the `permissions.ask` rules are your settings, and Claude Code's documentation says a subagent inherits them — for a session started with `--agent` it does not say so in as many words, so see once that Claude Code asks before the first write there. The agent cannot open a file `get_media` saved — it gives you the path. Copy the file again after an update.

### Saved Messages

Closed by default: people keep passwords, documents and codes there. `"saved_messages": true` in the config opens them to `read_saved`, `delete_saved` and `get_media`, and to nothing else. Before that, know what it means:

- the texts go to the model, like those of any chat Claude reads. Only strings that look like tokens are masked; an ordinary password is not recognised. Move passwords and codes to a password manager and delete those messages first;
- a key or certificate file is marked `key_file` and never downloaded;
- a message saved from a chat in `exclude` or `exclude_folders`, or quoting one, is `withheld`: neither its text nor its file is shown;
- the server only reads, downloads and deletes. Where each thing goes — your notes app, a list, a folder — is up to Claude's other tools and to you, so sorting needs an ordinary session: the `tg-triage` agent can show and delete, and has nowhere to put anything.

An order that loses nothing: one page (`read_saved`), a numbered list of what goes where, your yes, the move, a look at the copies where they landed — with the hidden links and the files — and only then `delete_saved`, with a yes of its own. Deleting has no undo.

### Hiding stories by itself

Telegram has no documented setting that hides the stories of everyone who will ever post, so a clean chat list takes a look now and then. On a Mac, one command sets it up:

```bash
bin/tg-inbox hide-stories on
```

It hides everyone shown now and, if that worked, has macOS do the same every 10 minutes while the Mac is awake: no Claude session, no model, no question. An author who posts for the first time is in the row until the next run, at most those 10 minutes; once hidden, they stay hidden. The runs go through the same guard, limits and journal as the tool, and closed chats are left alone. A run that found nobody leaves no journal line; what the others did is in `~/Library/Logs/tg-inbox-stories.log`, in counts. `bin/tg-inbox doctor` says whether the schedule is on and whether its runs fail.

`bin/tg-inbox hide-stories off` stops it, and whoever is hidden stays hidden. `bin/tg-inbox hide-stories` alone hides once. On another system let cron or a systemd timer run `bin/tg-inbox hide-stories --scheduled`. The schedule runs this checkout: after moving it, turn it on again. It does not see your terminal's variables, so the API credentials have to be in the file `credentials_file` names.

Without the schedule, a Claude Code session can do it — `hide_stories` with `hide=true` and no `chats` — with nobody at the keyboard, if you allow exactly that:

- leave `mcp__tg-inbox__hide_stories` out of `permissions.ask`, or the session stops at the question. `bin/tg-inbox doctor` warns that the rule is missing and does not count it as a failure; a missing rule of any other tool is one;
- let that session run it. No `ask` rule is not a permission: in the default mode Claude Code asks before any MCP tool that is not allowed, and a headless run (`claude -p`) refuses it. For a run you start yourself, `--allowedTools mcp__tg-inbox__hide_stories` allows it there and nowhere else; `mcp__tg-inbox__hide_stories` in `permissions.allow` allows it in every session;
- write your standing yes into the instructions of that session: hiding everyone's stories, with the date, and nothing else.

With the `ask` rule gone, other sessions may run the call with no question too — by the `allow` rule, or by a permission mode that decides for itself —, the undo included. What it can do there is hide stories or show them again: only you see the difference, and it can be taken back. `list_stories` with `hidden=true` names the hidden authors who have a story up now; the ids of the others are in the journal, in the `hide_stories` lines — of those tg-inbox hid; whom you hid in Telegram yourself it does not know.

### Read-only

`"read_only": true` in the config, or `TG_INBOX_READ_ONLY=1` in the server's environment, takes the eleven tools that write away: they are not listed and a call to one is refused, so nothing in Telegram can change — no message, no reaction, no read mark, no «listened» on a voice message, no chat archived, muted or left, no folder changed, no contact renamed, no stories hidden, no saved message deleted. Claude reads, triages, drafts and proposes; you send and tidy in Telegram yourself. Use it with an MCP client that does not ask before a tool call, or for the first days with a new setup. The variable closes only the server it is given to: a schedule set by `hide-stories on` goes on — `read_only` in the config stops it, and so does `hide-stories off`.

```bash
claude mcp remove --scope user tg-inbox
```
```bash
claude mcp add --scope user tg-inbox --env TG_INBOX_READ_ONLY=1 -- "$PWD/bin/tg-inbox"
```

The first line takes the registration of step 4 away: Claude Code refuses a second server of the same name instead of changing the first. The name goes before `--env`, which takes every word after it as one more variable.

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
| The eleven `permissions.ask` rules | `~/.claude/settings.json`, or `$CLAUDE_CONFIG_DIR/settings.json` when that is set | remove the eleven entries from the `permissions.ask` list, keeping the JSON valid (no trailing comma) |
| The `permissions.allow` rule for `hide_stories`, if you added it | the same file | remove `mcp__tg-inbox__hide_stories` from the `permissions.allow` list |
| The agent `tg-triage`, if you copied it | `~/.claude/agents/tg-triage.md` | delete the file |
| The schedule of `hide-stories`, if you turned it on | `~/Library/LaunchAgents/tech.morgunov.tg-inbox-stories.plist`, the log `~/Library/Logs/tg-inbox-stories.log` | `bin/tg-inbox hide-stories off` — before `logout` and before deleting the clone —, then delete the log |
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
