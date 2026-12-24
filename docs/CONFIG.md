# Configuration

The config is `~/.config/tg-inbox/config.json`, or `$XDG_CONFIG_HOME/tg-inbox/config.json` when that variable is set. With `CLAUDE_CONFIG_DIR` set, Claude Code's settings and agents are in that folder, not in `~/.claude`. The [setup](../README.md#setup) shows the shortest one that works; `credentials_file` is the only key you need, unless the server's environment holds the credentials.

- [Keys](#keys)
- [A session that can do nothing but Telegram](#a-session-that-can-do-nothing-but-telegram)
- [Saved Messages](#saved-messages)
- [Hiding stories by itself](#hiding-stories-by-itself)
- [Read-only](#read-only)
- [What `doctor` checks](#what-doctor-checks)
- [Another MCP client](#another-mcp-client)

## Keys

`credentials_file` names the `KEY=value` file with `TG_API_ID` and `TG_API_HASH`. The same two names set in the server's environment take the place of the file's.

| Key | What it does |
|---|---|
| `exclude` | chat ids or @usernames never to show. Prefer the id: a chat that changes its @username opens again. Claude can find the id with `overview_chats` and a `query`; the model then sees the chat's name, not its messages. To hide a chat before Claude is connected, use `exclude_folders` |
| `exclude_folders` | names of your Telegram folders whose chats are never shown, such as `["Личное"]` — the chats named in the folder and the ones it takes by a rule (contacts, groups…). A name no folder has stops every call: a renamed folder must not open its chats without a word |
| `timezone` | your IANA time zone, such as `"Asia/Tashkent"`: «today», «tomorrow», «already said hello today» and a birthday are counted by your day, not by the machine's |
| `saved_messages` | `true` opens your Saved Messages to `read_saved`, `delete_saved` and `get_media`: [Saved Messages](#saved-messages). Default `false` |
| `media_max_mb` | the largest file `get_media` downloads, in megabytes, 1 to 250. Default 50. While a file downloads, other sessions that use the same Telegram login wait and give up after a minute: 74 MB took two and a half minutes here, and a download is stopped after ten |
| `read_only` | `true` takes the thirteen tools that write away: [read-only](#read-only) |
| `session_dir` | default `~/.local/state/tg-inbox`; another tool that keeps a Telethon session may share it, the lock file is shared too |

The first run adds `account_id`, and later runs refuse a session of another account. A config that is not valid JSON, or holds a value of the wrong kind — a `null` too: leave the key out instead — stops every call with the key named: a half-understood list of closed chats closes nothing for sure.

## A session that can do nothing but Telegram

Message texts are other people's, and a text can try to talk Claude into something. In an ordinary session Claude also has a shell, your files and the web. [`agents/tg-triage.md`](../agents/tg-triage.md) is a Claude Code agent with the tg-inbox tools and nothing else:

```bash
mkdir -p ~/.claude/agents && cp agents/tg-triage.md ~/.claude/agents/
claude --agent tg-triage
```

Whatever a message says, that session has no shell to run it in and no file to read. The agent file sets no permission mode of its own: the `permissions.ask` rules are your settings, and Claude Code's documentation says a subagent inherits them — for a session started with `--agent` it does not say so in as many words, so see once that Claude Code asks before the first write there. The agent cannot open a file `get_media` saved — it gives you the path. Copy the file again after an update.

## Saved Messages

Closed by default: people keep passwords, documents and codes there. `"saved_messages": true` in the config opens them to `read_saved`, `delete_saved` and `get_media`, and to nothing else. Before that, know what it means:

- the texts go to the model, like those of any chat Claude reads. Only strings that look like tokens are masked; an ordinary password is not recognised. Move passwords and codes to a password manager and delete those messages first;
- a key or certificate file is marked `key_file` and never downloaded;
- a message saved from a chat in `exclude` or `exclude_folders`, or quoting one, is `withheld`: neither its text nor its file is shown;
- the server only reads, downloads and deletes. Where each thing goes — your notes app, a list, a folder — is up to Claude's other tools and to you, so sorting needs an ordinary session: the `tg-triage` agent can show and delete, and has nowhere to put anything.

An order that loses nothing: one page (`read_saved`), a numbered list of what goes where, your yes, the move, a look at the copies where they landed — with the hidden links and the files — and only then `delete_saved`, with a yes of its own. Deleting has no undo.

## Hiding stories by itself

Telegram has no documented setting that hides the stories of everyone who will ever post, so a clean chat list takes a look now and then. On a Mac, one command sets it up:

```bash
bin/tg-inbox hide-stories on
```

It hides everyone shown now and, if that worked, has macOS do the same every 10 minutes while the Mac is awake: no Claude session, no model, no question. An author who posts for the first time is in the row until the next run, at most those 10 minutes; once hidden, they stay hidden. The runs go through the same guard, limits and journal as the tool, and closed chats are left alone. A run that found nobody leaves no journal line; what the others did is in `~/Library/Logs/tg-inbox-stories.log`, in counts. `bin/tg-inbox doctor` says whether the schedule is on and whether its runs fail.

`bin/tg-inbox hide-stories off` stops it, and whoever is hidden stays hidden. `bin/tg-inbox hide-stories` alone hides once. On another system let cron or a systemd timer run `bin/tg-inbox hide-stories --scheduled`, with a `PATH` that includes the folder of `uv` (cron's own does not) and any `XDG_…` variable you use; `hide-stories off` does not know that timer, remove it where you set it. The schedule runs this checkout: after moving it, turn it on again. It does not see your terminal's variables, so the API credentials have to be in the file `credentials_file` names.

Without the schedule, a Claude Code session can do it — `hide_stories` with `hide=true` and no `chats` — with nobody at the keyboard, if you allow exactly that:

- leave `mcp__tg-inbox__hide_stories` out of `permissions.ask`, or the session stops at the question. `bin/tg-inbox doctor` warns that the rule is missing and does not count it as a failure; a missing rule of any other tool is one;
- let that session run it. No `ask` rule is not a permission: in the default mode Claude Code asks before any MCP tool that is not allowed, and a headless run (`claude -p`) refuses it. For a run you start yourself, `--allowedTools mcp__tg-inbox__hide_stories` allows it there and nowhere else; `mcp__tg-inbox__hide_stories` in `permissions.allow` allows it in every session;
- write your standing yes into the instructions of that session: hiding everyone's stories, with the date, and nothing else.

With the `ask` rule gone, other sessions may run the call with no question too — by the `allow` rule, or by a permission mode that decides for itself —, the undo included. What it can do there is hide stories or show them again: only you see the difference, and it can be taken back. `list_stories` with `hidden=true` names the hidden authors who have a story up now; the ids of the others are in the journal, in the `hide_stories` lines — of those tg-inbox hid; whom you hid in Telegram yourself it does not know.

## Long lists by themselves

Telegram limits how fast an account may change its chats, and tg-inbox keeps below that: 300 chats an hour into the archive or out of it, 10 groups or channels left. A longer list you approved can be worked through without a Claude session:

```bash
bin/tg-inbox queue on
```

After that Claude may pass `queue: true` to `archive_chats` and `leave_chats`, behind the same confirmation. Every chat is checked at once; the ids, never names, wait in `~/.local/state/tg-inbox/queue.json` (`$XDG_STATE_HOME/tg-inbox/queue.json` if that variable is set); every 10 minutes, while the Mac is awake, macOS runs the next part by the same two tools, with the same guard, limits and journal. A chat that was closed, handed to you or made private in the meantime is left alone and named in `queued_changes`. What is not done in 48 hours is dropped, because your yes was to the chats as they were then. A later decision takes a chat out of the list, also one a run has taken but not come to: archiving it, taking it out of the archive or leaving it — out of both lists; muting it by name, marking it unread (also with a reply that keeps it unread) or putting it into a folder — out of the list of chats to leave. The answer counts those in `taken_out_of_queue`.

`queued_changes` shows how far a list is and cancels the rest, at once, even while a run is at work; the runs, in counts, are in `~/Library/Logs/tg-inbox-queue.log`. `bin/tg-inbox queue off` stops the schedule only: a list that waits stays, and goes on if you turn the schedule on again within its 48 hours. To drop it, have it cancelled. On another system let cron or a systemd timer run `bin/tg-inbox queue --scheduled`, with the same `PATH` and variables as above; `queue off` does not know that timer: to stop it, remove it where you set it, and have the lists that wait cancelled if you do not want them.

## Read-only

`"read_only": true` in the config, or `TG_INBOX_READ_ONLY=1` in the server's environment, takes the thirteen tools that write away: they are not listed and a call to one is refused, so nothing in Telegram can change — no message, no reaction, no read or unread mark, no «listened» on a voice message, no chat archived, muted or left, no folder changed, no contact renamed, no stories hidden, no draft put into a chat, no saved message deleted. Claude reads, triages, drafts and proposes; you send and tidy in Telegram yourself. Use it with an MCP client that does not ask before a tool call, or for the first days with a new setup. The variable closes only the server it is given to: a schedule set by `hide-stories on` or `queue on` goes on, and a queued list goes on leaving chats — `read_only` in the config stops both, and so do `hide-stories off` and `queue off`. A schedule keeps the `XDG_…` variables it was turned on with, so it reads that config. To change them, turn it off first; for `XDG_STATE_HOME` also move the whole `tg-inbox` state folder (the queue, the journal, `mark.key`, the session), or the new place starts empty; then turn it on again.

```bash
claude mcp remove --scope user tg-inbox
```
```bash
claude mcp add --scope user tg-inbox --env TG_INBOX_READ_ONLY=1 -- "$PWD/bin/tg-inbox"
```

The first line takes the registration of step 4 of the [setup](../README.md#setup) away: Claude Code refuses a second server of the same name instead of changing the first. The name goes before `--env`, which takes every word after it as one more variable.

## What `doctor` checks

`bin/tg-inbox doctor` works offline, without opening the session, and changes nothing. It looks at `uv`, the config, the credentials, the session file and its lock, the file modes (of the file `credentials_file` names too), the journal and the `permissions.ask` rules in `~/.claude/settings.json` (`$CLAUDE_CONFIG_DIR/settings.json` when that is set), and names each one that is missing. It reads that one settings file: what a running Claude Code applies (project and managed settings, hooks) it cannot see.

## Another MCP client

Any MCP client over stdio works. The confirmation before a write is Claude Code's, not the server's, so run it [read-only](#read-only) with another client.
