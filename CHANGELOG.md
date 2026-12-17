# Changelog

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
