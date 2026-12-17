# Changelog

## 1.2.0 — 2026-12-17

The first public release.

- Reading: `list_chats`, `waiting_for_reply` (chats where the last word is not yours, overdue promises, group mentions), `read_chat` without read receipts, `search_messages`, `lookup_person`, `get_media`, `list_folders`.
- Writing, each behind your confirmation: `send_replies` (replies, follow-ups, reactions, first messages to a person, Telegram's scheduled messages and reminders in Saved Messages), `mark_read`, `transcribe` (voice and video, Premium), `edit_folder`.
- Safety in code: an allowlist of Telegram requests, closed chats, untrusted text marked as data, `seen_up_to` before every answer, rate limits, a journal without texts, and one login — yours, in a terminal.
