# Changelog

## 1.5.0 — 2026-12-17

A send that cannot go wrong quietly, an answer that says what it did not cover, and a setup that can be checked.

**Before you update.** `send_replies` now takes a chat only after `read_chat` or `read_chats` showed it in the last 48 hours — a line of `waiting_for_reply` is no longer enough. A config with a value of the wrong kind, or one that is not JSON, now stops every call and names the key (before, it was read as empty). Nothing to migrate: the journal and the config keep their format, and going back to 1.4.0 needs no clean-up.

Writing:
- A receipt of every read is kept in the journal — which messages were shown, their newest edit, no text. A send re-reads them and refuses with `stale_context` when one was edited or deleted since: the reply was approved for another text.
- A send that got no answer from Telegram (a lost connection, a timeout) is «outcome unknown»: listed, journaled, counted in the hourly limit, never called «not sent». Before, such a send was dropped from the list of what went out.
- `reply_to` and a reaction's target must be messages of that chat, not newer than `seen_up_to`.
- A text that already waits in a chat's scheduled messages is not scheduled twice (one new read request, `messages.GetScheduledHistoryRequest`, on the allowlist). `read_chat` shows what waits there (`scheduled`), `waiting_for_reply` says `scheduled_reply`.
- A first message to a person whose dialog exists but is empty is a first message: `new_chat` in the answer, the limit of 5 new chats an hour.
- `mark_read` that fails half-way names the chats already marked.
- A reply stopped before any part of it left is no longer listed among what was sent; only Telegram's own refusal of the emoji is reported as a refused reaction (before, a flood wait read as one too).

Reading:
- A page larger than one answer is cut to whole messages and says `truncated`; the cursor continues where it stopped. The first chat of `read_chats` fits the answer too. A chat named in `not_read` leaves no receipt.
- `scan_limit_reached` when the list is the newest 500 chats; `hidden_by` (which noise `hide_closed` hid); `partial` on an `answered_elsewhere` found in part of the shared groups; `greeted_unchecked` when today's start was not reached.
- Promises: «через час», «через 30 минут», «in an hour» are due that long after the message, not a day later; «сегодня» and «завтра» end at midnight of your day (`timezone` in the config). Of several times in one message the latest counts («Сегодня не успею, пришлю завтра», «завтра вечером»), and a weekday («в пятницу», «on Friday») is due in eight days — a promise called overdue too early is the worse mistake. An overdue promise of yours is listed up to 60 days back, whatever `days` says. `they_promised` on a chat whose last word is their promise; `promises` in `read_chat`: the candidates of the page, with the time each is due.
- A tool that only reads gives up after 3 minutes (a download after 10) and says so. A write has no deadline: stopped half-way, its outcome would be unknown.

Setup and trust:
- `tg-inbox doctor`: the config, the credentials, the session file, the file modes and the five `permissions.ask` rules, checked offline without opening the session; it changes nothing.
- `read_only` in the config, or `TG_INBOX_READ_ONLY=1`: the five tools that write are not listed and not callable.
- `exclude_folders`: Telegram folders whose chats are never shown — the ones named and the ones a rule takes.
- `agents/tg-triage.md`: a Claude Code agent with the tg-inbox tools and nothing else — no shell, no files, no web for a message to reach.
- A Telegram error is its class and code, never its text. The config is written whole or not at all. A journal line cut short by a crash no longer swallows the line after it. Old downloads go when the server starts, and a download of unknown size stops at the limit.
- README and SECURITY.md say where the texts go and what the server cannot promise.

## 1.4.0 — 2026-12-17

What the first full day of triage showed was missing: context across chats, in the answer itself.

- `answered_elsewhere` in `waiting_for_reply` and in `read_chat` of a person: after their message you wrote in a group you share where they write too. It names that chat and your message there (`reply_to_them` when it answers theirs): read it before drafting, the answer may be there. Reads are budgeted per call; `elsewhere_unchecked` says how many people were not looked at.
- `greeted_today` in `read_chat` of a person: you already said hello today, or answered their hello. The draft opens without another one.
- `namesakes` in `waiting_for_reply` and `read_chats`: other people in the answer with the same first name. They are different people.
- An overdue promise of yours is listed even when it is your last word (why «your promise is overdue»), and `hide_closed` never hides an overdue promise. More promise words: «узнаю», «выясню», «проверю», «сделаю», «отправлю», «подготовлю», «подумаю».
- The instructions and `lookup_person` ask Claude to look the person up by id before drafting, and to mind the flags above.

## 1.3.0 — 2026-12-17

- `read_chats`: the latest messages of up to 20 chats in one call, over one connection. A chat that cannot be read is an error of that chat alone, and chats that did not fit the answer are named in `not_read`.
- `fix_sent`: corrects the text of a message tg-inbox sent in the last 48 hours, or deletes it for everyone. The journal decides which messages are its own; scheduled ones are left to you. **Add `mcp__tg-inbox__fix_sent` to `permissions.ask`** (README, Setup), so that Claude Code asks before it.
- Shorter instructions and tool descriptions for the model, without the words that assumed one particular owner.
- `transcribe`: an unexpected error in the server stops the call instead of being noted on one message.

## 1.2.0 — 2026-12-17

The first public release.

- Reading: `list_chats`, `waiting_for_reply` (chats where the last word is not yours, overdue promises, group mentions), `read_chat` without read receipts, `search_messages`, `lookup_person`, `get_media`, `list_folders`.
- Writing, each behind your confirmation: `send_replies` (replies, follow-ups, reactions, first messages to a person, Telegram's scheduled messages and reminders in Saved Messages), `mark_read`, `transcribe` (voice and video, Premium), `edit_folder`.
- Safety in code: an allowlist of Telegram requests, closed chats, untrusted text marked as data, `seen_up_to` before every answer, rate limits, a journal without texts, and one login — yours, in a terminal.
