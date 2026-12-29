# Changelog

## 1.19.5 — 2026-12-29

- Two more kinds of «еду» after «думал, что…» are read as going, not as food. A noun that ends like a verb no longer counts as one when an adjective stands before it: «жакет», «пакет», «карета», «газета», «буфет», «самолёт», «вертолёт» («Думал, что я еду к вам в новом жакете, пришлю завтра, но приехать не смогу»). And one of these words may stand before the destination: «быстро», «медленно», «срочно», «спокойно», «прямо», «сразу», «напрямую» («еду быстро к вам»). Neither is a promise any more. «Съем», «съест», «съедим» after «еду» mean food.

## 1.19.4 — 2026-12-28

- Three more kinds of sentences after «думал, что…» are read right. «Еду» is told apart as food and as going: «Думал, что еду уже заказали, пришлю завтра, но приехать не смогу» is due tomorrow, «Думал, что я тоже еду к вам, пришлю завтра, но приехать не смогу» is no promise. And what is being done right now is no plan with more verbs and with «я» in between: «Думал, что уже везу документы, пришлю завтра, но приехать не смогу» is due tomorrow.

## 1.19.3 — 2026-12-27

- More sentences with a promise and a refusal are read right. «Передам документы завтра, но продать дом не смогу», «Пришлю сегодня, а привезу, к сожалению, завтра, но остаться не смогу» and «Обсудим договор завтра, но приехать не смогу» are due tomorrow. What follows «думал, что…» was only meant and is no promise with any verb: «Думал, что пришлю завтра, но приехать не смогу», «Я как раз думал, что привезу завтра, но собраться не смогу».

## 1.19.2 — 2026-12-27

- More secrets are masked in the texts tg-inbox returns: a key or a password under such a name in a dict or JSON, an `Authorization` header, a token in a URL, a bot token with letters right before it. The masking comes from botkit, now 0.4.0 instead of 0.2.0.

## 1.19.1 — 2026-12-26

- Two kinds of sentences with a promise, two times and a refusal get the right day. A time refused right after it is not the time of the promise: «Сегодня не смогу, но пришлю договор, завтра, а созвониться не смогу» is due tomorrow. And a promise made with a common verb («привезу», «заеду», «заберу») that ends in «но» or «а» and another matter keeps its time: «Пришлю договор сегодня, а оригинал привезу завтра, но остаться не смогу» is due tomorrow, not today. «Заберу маму завтра, но забрать её не смогу» stays no promise: the same thing is refused.

## 1.19.0 — 2026-12-24

What was scheduled can be changed, and a reply can wait in the chat's input field for you to finish. On update: add `mcp__tg-inbox__save_drafts` to `permissions.ask` (`tg-inbox doctor` names it while it is missing), and copy `agents/tg-triage.md` again if you use it.

- `fix_sent` changes a text or a reminder tg-inbox scheduled while it still waits: a new text, a new time, or cancelled (`scheduled_id`). One you moved, rewrote or wrote yourself stays yours: the journal keeps a keyed hash of a scheduled text to tell.
- New tool `save_drafts`: a text into the input field of up to 20 chats; you finish and send it. A draft that stands there is never replaced.
- `read_chat` shows `my_draft`, what you began to write; `read_saved` shows the reminders still to come.
- A reply with `keep_unread` that breaks off half-way says that the mark was not confirmed.
- A forward you scheduled yourself is shown without its text: it could come from a closed chat.
- Keys of GitHub, GitLab, Anthropic, OpenAI, Slack, AWS and Google and signed web tokens are masked, not only bot tokens, and before a long text is cut, so no half of a key is left. More invisible characters are made visible.
- «Спасибо за сегодня», «завтра не смогу» and «не отвечу» are no longer called promises, and of several times in a message the latest counts.
- `greeted_today` is right when `read_chat` is asked for unread messages and there are none.
- A folder named in digits («2026») can be created and named.
- The queue looks at a whole list again after a pause Telegram asked for, and marking a chat unread, with a reply too, takes it out of the list of chats to leave.
- Docs: where the config is with `XDG_CONFIG_HOME`, the `PATH` a cron job needs, and that `TG_INBOX_READ_ONLY` does not stop the schedule of `queue`.

## 1.18.0 — 2026-12-23

Answer now, come back later: a chat can stay unread as a reminder to yourself. On update: add `mcp__tg-inbox__mark_unread` to `permissions.ask` (`tg-inbox doctor` names it while it is missing), and copy `agents/tg-triage.md` again if you use it.

- `send_replies` takes `keep_unread: true` for a reply: the chat is marked read as before, then marked unread again. The answer says `marked_unread`; `false` means the reply went and the mark is not confirmed.
- New tool `mark_unread`: up to 50 chats, 300 an hour, without a reply. A chat that is unread already is `unchanged`.
- The mark is Telegram's own «Mark as unread»: only you see it, and what was read stays read for the sender. The allowlist lets it be set on one chat at a time, never taken off.

## 1.17.0 — 2026-12-23

Somebody new writes, and there is no history to go by: now you see what Telegram itself says of the account. On update: copy `agents/tg-triage.md` again if you use it. No new rule for `permissions.ask`, no new request to Telegram, nothing leaves for another service.

- `lookup_person` and `brief_people`: of a person who is not a contact, `stranger` — the month the account was registered, the country of its phone number, when the name and the photo last changed. Telegram gives these only for some people, it seems while the chat still has its «not a contact» bar: look before you answer.
- `stranger_not_said` when Telegram gave none of it, `stranger_unchecked` when the profile could not be read. Neither means the person is safe, and tg-inbox gives no verdict.
- `telegram_warns` when Telegram marks an account, a bot too, as scam or fake.

## 1.16.0 — 2026-12-22

A draft starts from the whole story, not from the last ten messages. On update: copy `agents/tg-triage.md` again if you use it. No new rule for `permissions.ask`: the new tool only reads.

- New tool `brief_people`: in one call, for up to 5 people, who they are, how the last 12 months of the chat went (pauses over 30 days and who was silent), promises of both sides with dates, their questions that seem to be left open, your own apologies, documents sent in the whole chat, scheduled texts, the newest messages and how the matter began. Marks nothing read.
- Promises, questions and apologies are found by wording: they are candidates with message ids, not verdicts. What was not covered is flagged: `older_unchecked`, `left_out`, `spoken_unchecked`, `files_unchecked`, `scheduled_unchecked`, `start_unchecked`, `namesakes_unchecked`.
- A brief opens a reply only when it showed every message that is new to you. Otherwise it says `new_not_shown`, and `send_replies` refuses until `read_chat` has shown the chat.
- When Telegram asks for a pause half-way, the people already done are given, the rest are named in `not_read`, and `wait_seconds` says how long to wait.

## 1.15.2 — 2026-12-22

The queue no longer stops at every short pause. Nothing to do on update.

- A run of the queue waits out the short pauses Telegram asks for between changes, those that end within 40 seconds of its start, and goes on: leaving groups one after another brings a pause of a few seconds after almost each one, and every run used to end there. After a pause the chat and the config are checked again: a cancel, a chat added to `exclude` or `read_only` set meanwhile is in time. A longer pause ends the run and is remembered, as before. A call Claude makes itself does not wait.
- `archive_chats`: when Telegram refuses the list and the chats go one by one, each is looked at again first, and one that was closed to tg-inbox meanwhile, in Telegram or in the config, is left alone. So is a queued chat to leave.
- A queued list whose 48 hours end during a run counts what is left as `expired` at once, not at the next look.
- CONFIG and both READMEs say how to stop a cron job or a systemd timer that works the queue or hides stories: `queue off` and `hide-stories off` know only the schedule of macOS.

## 1.15.1 — 2026-12-22

Answers say what they did not cover in three places where they were silent. On update: copy `agents/tg-triage.md` again if you use it.

- `search_messages` answers `truncated: true` when Telegram holds more matches than were looked through, or more were found than `limit` shows. Before, hits in closed chats could use up the page and the answer was a bare `found: 0`.
- `waiting_for_reply` counts in `my_last_unchecked` the chats where Telegram did not give your own last message — a flood wait, or a message you deleted. `hide_closed` no longer hides them: an overdue promise of yours may be there.
- `doctor` checks the mode of the file `credentials_file` names, and warns when other users of the machine can read it.
- `list_stories` and `hide_stories`: a flood wait, a lost connection or a dead session met while one author is looked up stops the call. Before, the call went on to the next request.
- `tg-inbox hide-stories` says `scan_limit_reached` when the list of authors was cut. A run where Telegram refused to hide several authors and hid nobody is a failed run; a single refused author is only counted.
- A scheduled run that cannot keep its count of failures reports a failure at once. Before, on a full disk, every run counted as the first and none was ever reported.

## 1.15.0 — 2026-12-22

Long lists take care of themselves. Hundreds of chats to archive go in a few requests, and a list longer than an hour's limit can be left to macOS after your yes. On update: run `bin/tg-inbox queue on` once if you want the queue, and copy `agents/tg-triage.md` again if you use it. No new rule for `permissions.ask`.

- `archive_chats` moves its chats in one request to Telegram instead of one request per chat: a hundred single requests were enough for Telegram to ask for a pause. When Telegram refuses the list because of one chat, the chats go one by one as before. When no answer comes, every chat of the request is `unknown`.
- `archive_chats` and `leave_chats` take `queue: true`: up to 500 chats, each checked at once, then worked through every 10 minutes within the same hourly limits, with no Claude session open. `tg-inbox queue on` sets the schedule, `queue off` stops it, `doctor` says whether it runs. Each chat is checked again before it is changed, a run that was cut off is reported as unknown and never repeated, and what is not done in 48 hours is dropped.
- New tool `queued_changes`: how far each list is, what was refused and why, and `cancel` for what is left.
- The hourly limits no longer count chats a call never came to (`not_done`). Before, a call stopped by Telegram at its first chat used up the limit for all of them.
- A pause Telegram asks for is remembered: the answer has `wait_until`, and a call of the same tool before that time is refused without asking Telegram.
- `overview_chats` takes `compact: true`: short lines, up to 300 chats a page, for going through a long list.

## 1.14.0 — 2026-12-22

Stories hide by themselves. `bin/tg-inbox hide-stories on`, once, and macOS hides everyone's stories every 10 minutes, with no Claude session and no question. And one author no longer keeps everyone's stories in the row. Nothing to do on update unless you want the schedule.

- `tg-inbox hide-stories` hides everyone shown now, through the same guard, limits and journal as the tool `hide_stories`, and prints counts only. `hide-stories on` does it once and, if that worked, sets up a LaunchAgent for it; `hide-stories off` removes it, and whoever is hidden stays hidden. On another system a cron job or a systemd timer can run `tg-inbox hide-stories --scheduled`.
- A scheduled run that found nobody to hide leaves no journal line. It reports failure to launchd only after six in a row, so a Mac that has just woken with no network is not an error; `doctor` asks launchd whether the schedule is on and runs, and says what is wrong with it.
- `list_stories` and `hide_stories`: when Telegram refuses or fails to say how to address one author — a channel gone private, for example — only that author is left alone, and `hide_stories` counts it in `stories_unchecked`. Before, the whole call failed and nobody was hidden, on every run while that story was up. A flood wait, a lost connection or a dead session still stops the call.
- The wait Telegram asks only of accounts without Premium (`FLOOD_PREMIUM_WAIT`) stops a call like any other flood wait, in every tool. Before, it counted as a refusal of one chat and the call went on.
- An expired session and a banned account stop a call too, in every tool, and the answer says that the session is no longer valid. Before, only a revoked or unregistered one did.
- The descriptions of the two tools say what `stories_unchecked` counts in each: `list_stories` lists an author it has no way to address, `hide_stories` cannot change one and counts it.

## 1.13.0 — 2026-12-22

File names some apps send percent-encoded are readable, and the size limit of a download is yours to set. Nothing to do on update.

- A name that came as `%D0%9F%D0%BE…` is shown in its own letters in every tool that shows a file. Telegram may hand such a name over already cut in the middle of a letter: the broken end is shown as `…`.
- Only escapes that spell letters outside ASCII are decoded, so a `%` somebody typed stays. An encoded slash is shown as a look-alike (`∕`), never as a real one; the path of a downloaded file does not use the name, as before.
- Secrets are masked, and keys and certificates in Saved Messages refused, by the decoded name: `.pem` hidden behind escapes in such a name is no longer missed.
- New config key `media_max_mb`: the largest file `get_media` downloads, 1 to 250 MB, 50 as before when the key is left out. The limit guards time, not memory: the file goes straight to disk, but until it is there other sessions that use the same login wait and give up after a minute.
- A refusal names the size of a document to the byte (Telegram names none for a photo), so that a copy of it can be looked for on the disk.

## 1.12.0 — 2026-12-21

Saved Messages can be sorted. They were closed to every tool; now you can open them, so that Claude goes through them with you, puts what is worth keeping into your notes, lists and files, and deletes what was moved. They stay closed unless you set `"saved_messages": true` in the config (README, «Saved Messages», says what that means). On update: add `mcp__tg-inbox__delete_saved` to `permissions.ask` in `~/.claude/settings.json` (`bin/tg-inbox doctor` says whether it is there), and copy `agents/tg-triage.md` again if you use it.

- New tool `read_saved`: Saved Messages page by page, with what sorting needs — addresses hidden behind words and on buttons (`links`), the page behind a link (`preview`), the channel post a message came from (`source`), a quote from another chat (`quote`), a location (`place`), the size of a file, the files of one post (`album`). `masked`, `cut` and `withheld` mark a message that is not shown whole.
- New tool `delete_saved`: up to 50 messages a call, 300 an hour, no undo. Only messages `read_saved` showed whole in the last 48 hours, only in Saved Messages, and none that was edited since; after the request it looks which are gone.
- `get_media` takes `chat: "me"` for a file in Saved Messages. A key or a certificate (`.pfx`, `.p12`, `.pem`, `.kdbx`…) is refused.
- A message saved from a closed chat, or quoting one, is withheld, whoever its author is: not only the author is checked but the chat it was saved from.
- `list_chats`, `overview_chats`, `search_messages` and `read_chat` leave Saved Messages out as before, open or not.
- The allowlist gained no request: reading uses the ones the other tools use, and `messages.DeleteMessagesRequest`, until now only for `fix_sent`, passes inside `delete_saved` only for the ids it has checked.

## 1.11.0 — 2026-12-21

Stories off the top of the chat list. Claude can hide the stories of the authors you name, or of everyone shown there now, and put them back. On update: add `mcp__tg-inbox__hide_stories` to `permissions.ask` in `~/.claude/settings.json` (`bin/tg-inbox doctor` says whether it is there), and copy `agents/tg-triage.md` again if you use it.

- New tool `list_stories`: whose stories stand above the chat list now, or, with `hidden=true`, whose are hidden. No story is marked viewed.
- New tool `hide_stories`: up to 100 authors a call, 300 an hour, one by one, with a result for each (`hidden` / `unhidden`, `unchanged`, `failed`, `unknown`, `not_done`). Without `chats` it takes everyone shown now. No chat is archived, muted or left, and the author is not told.
- It hides who is there when it runs. An author who posts for the first time later is shown until the next call: Telegram's documentation does not say whether its own switch for everyone covers them, so that switch is not on the allowlist.
- Closed chats are left as they are and counted in `closed_skipped`; `stories_unchecked` counts authors Telegram did not name, or named too briefly to tell whether they are closed or to change anything for them.
- For a scheduled session with nobody at the keyboard the `permissions.ask` rule of this one tool may be left out, and the tool allowed for that session: `doctor` warns about it and does not fail (README, «Hiding stories by itself»).
- The allowlist gained two requests: `stories.GetAllStoriesRequest`, a reading one, and `stories.TogglePeerStoriesHiddenRequest`, which passes only inside a tool that writes.

## 1.10.0 — 2026-12-21

Your own reactions. A triage proposed reactions that were on the messages already, and the first of them stopped the whole call: the approved replies after it did not go. Nothing to do on update; copy `agents/tg-triage.md` again if you use it.

- `send_replies`: a reaction you have already put on that message is no longer a failure. The answer says `reaction_unchanged` for that chat, its text goes if it has one, the chat is marked read up to `seen_up_to`, and the rest of the call goes on. The hourly limit does not count it, since nothing left; the journal notes it as `unchanged`.
- `read_chat`, `read_chats`, `waiting_for_reply`, `list_chats` and `search_messages` show `my_reaction` on a message you have reacted to: the emoji, several of them in your order, or `custom emoji`. Other people's reactions are not shown. `my_reaction_unchecked` says that Telegram's answer did not tell which reaction is yours.
- The agent: a reaction that is there is not proposed again.

## 1.9.0 — 2026-12-21

Contacts can be renamed. «Alex» among five others becomes «Alex Marsh, Company, Position» — in your account only: the person is not told and their profile does not change. On update: add `mcp__tg-inbox__rename_contacts` to `permissions.ask` in `~/.claude/settings.json` (`bin/tg-inbox doctor` says whether it is there), and copy `agents/tg-triage.md` again if you use it.

- New tool `rename_contacts`: up to 30 contacts a call, 100 an hour. Each line names the person by id with the name they have now (`current_name`), the new first name and the new last name. When Telegram shows another name for one of them, nothing is changed.
- It changes contacts and adds none: a person who is not your contact, a bot, a group and a closed chat are refused, and each contact is checked again right before its own change. A person is named by id only, not by @username.
- The contact's phone number and your private note on it are sent back with the new name. `phone_changed` says when Telegram's reply shows another number, `note_changed` when the note read after the change is another one, `note_unchecked` when it could not be read again, `unconfirmed` when the reply does not show the new name. The number and the note themselves are never in the answer.
- The answer holds the name before (`was`): the same call with it undoes the change. `was_inexact` marks an old name that cannot be given back exactly: hidden characters, or no first name.
- The allowlist gained one request, `contacts.AddContactRequest`, which passes only inside this tool, only for the contact it has just checked, and never with the permission to see your phone number.
- A phone that syncs its address book with Telegram may put its own name back: the server cannot see or stop that.

## 1.8.0 — 2026-12-21

Birthdays. Telegram shows that a contact has a birthday today; the triage now sees it too, so a draft to that person can open with a greeting. Nothing to do on update; copy `agents/tg-triage.md` again if you use it.

- `waiting_for_reply` answers with `birthdays_today`: the contacts whose birthday is today by your day (`timezone`), whether they wait for you or not. It is one request for all contacts, and one more on a day when somebody has a birthday, to see whose chat is in the archive. Only birthdays people show you are in it. Closed chats and folders stay out; someone whose chat is in the archive is named only with `archived=true`, like everything else there.
- `lookup_person` shows the `birthday` of a person who lets you see it — day, month, and the year if they gave it — and `birthday_today`.
- When Telegram asks to wait or refuses, the rest of the answer comes as usual and says `birthdays_unchecked` or `birthday_unchecked`.
- 29 February is kept on 1 March in a year without one.
- The read-only allowlist gained one request, `contacts.GetBirthdaysRequest`. It changes nothing in Telegram.
- The agent: a greeting opens the draft to someone who has a birthday, unless the chat already holds one; a contact who does not wait for you gets a proposed greeting, as a numbered line.

## 1.7.0 — 2026-12-21

Less to read twice. A real morning of triage showed that half of what Claude read was chats it had been shown minutes before: of 125,000 characters read again, 25,000 were new. Nothing to do on update; copy `agents/tg-triage.md` again if you use it.

- `read_chats` takes `new_only=true`, for a second look in one session: of a chat shown before it returns only what came after (`shown_up_to`), and an empty list when nothing did. The guard of a reply is as strict as before: the earlier messages are fetched again and compared with the receipt of the first look, and the new receipt covers both, so `send_replies` still refuses with `stale_context` when one of them is edited or deleted. If that happened before the second look, all of them come again and `shown_again` names the `edited` ones and counts the `deleted`. When more is new than a page, `shown_again` says `not_reached`: the latest messages come as in a first read, and a reply answers for them alone. What was shown is kept in the server's memory only — one session of Claude runs one server — for 48 hours at most; a chat this server has not shown is read as usual.
- `search_messages` takes `days`: only messages of the last so many days.
- A message in `read_chat` and `read_chats` no longer repeats what the chat already says: in a private chat a message from them carries no `sender` and `sender_id` (it is the chat's own person), and `unread` stands only on unread messages. About an eighth less for the same page. In a group every message still names its sender.
- The agent: a second look goes with `new_only`; after your yes the chats are not read again, because `send_replies` checks them itself; someone who waits on a silent third person gets a short honest line beside the repeat question to that person; a meeting whose day has passed is asked about, not taken for missed; an old promise comes with two sentences of what it was about.

## 1.6.5 — 2026-12-20

The agent's text only — `agents/tg-triage.md`; no tool behaves differently. On update: copy `agents/tg-triage.md` again if you use it.

- The search for the chat of a third person a reply depends on is stricter: only chats with people count as matches, not a group or a bot that carries the name; a chat found in both the main list and the archive is one person, not two namesakes; the archive is searched first, so that a chat a new message brings back from it meanwhile is not missed; and when a list was cut short, a single match is not taken for the person — the agent asks you. Chats you closed to the server are in no search, so the agent always names whose chat it read.

## 1.6.4 — 2026-12-19

Two holes in what is shown as other people's words, found by a review. Nothing to do on update.

- `waiting_for_reply` listed the owner's last message as «your promise is overdue» when it was forwarded from a closed chat: the text was withheld, but its wording still made the promise, and `promised` quoted a word of it. A withheld message promises nothing now, as it already did for `my_last`.
- `get_media` returned the file's type (`mime`) as the sender's client named it, uncleaned. It is cleaned like a name now, and the note that comes with every answer names all the fields other people wrote: `chat_name`, `sender_username`, `media` (a file's name) and `mime` joined it.

## 1.6.3 — 2026-12-18

Texts for the agent again — `agents/tg-triage.md` and one sentence of the server's instructions; no tool behaves differently. On update: copy `agents/tg-triage.md` again if you use it. This version also holds the three corrections to the agent's text that were merged after the 1.6.2 tag: the repeat question to a silent third person is the one draft into a chat that waits on them, a reminder for a promise whose day has passed is set for the next working day, and the third person's chat is searched among all chats, not the unread.

- One action — one number: every line of a briefing you may want to answer has a running number — a question, a draft, a proposed fix, «keep as it is», a reminder, a proposed archive, mute or leave — and the numbers neither restart inside a message nor mix with those of an earlier briefing. You answer by number.
- Corrections: the agent has the tg-inbox tools only and cannot change its own text. When you correct how it works, it applies that at once and ends the briefing with the rule in general words — no names, no message texts — for the session that called it to put into the agent's text through a pull request; a fact about one person is handed over the same way. It never says it saved anything.
- The archive, for one search: the agent looks for your chat with the third person a reply depends on in the archive by itself — always in both lists, so that a namesake in the main list does not hide an archived chat. The lists of a triage stay the main list, and the archive is otherwise read when you ask; the instructions and the agent now say the same.

## 1.6.2 — 2026-12-18

Texts for the agent only — the server's instructions, the `send_replies` description and `agents/tg-triage.md`; no tool behaves differently. On update: copy `agents/tg-triage.md` again if you use it.

- `send_replies` takes one reply per chat in a call, as it has from the first release — but only its refusal said so. The instructions, the tool's description and the agent now say it before the call, with what follows for reminders: each is the chat `"me"`, so a call carries one. The agent merges the reminders of one day into one message and sends each further day's in a call of its own.
- The agent reads the third person first: when a chat's move depends on someone else, it reads the owner's chat with that person before any draft — an answer there is what the draft is made of, silence makes the move a repeat question to them — and calls no such promise overdue before that.
- «Waiting on them» is no longer a list to forget: for each chat the agent proposes a reminder to the owner, scheduled for the working day after their promise is due.
- A time or a place of a meeting is never invented or left as a gap: the agent has no calendar and asks the owner.
- The register is each person's own: the greeting, the address, the length and the emoji come from the owner's last 5–10 messages in that chat; a redirect or a refusal stays a suggestion; what the owner says about a reply is material, not wording; a person he helps as a favour gets no progress or deadline line; a tone the chat does not show is said, not guessed.
- One pass: what only the owner knows is asked as at most five direct questions before the drafts, not as holes inside them; an approved text is not redrafted unless the chat changed; an item he passed over is not raised again in the session.

## 1.6.1 — 2026-12-18

Two errors of the overview's kept look, found by a review of the last commit of 1.6.0 after it was merged. Nothing to do on update.

- Default mutes that could not be read were kept with the look for its 10 minutes, and every page told `muted` from the chats' own settings without a word. They are no longer kept as an answer — the next call asks again — and while they are unread the answer says `muted_unchecked`, in `overview_chats`, `list_chats` and `waiting_for_reply`.
- `overview_chats` with `folder` did not find a folder created or renamed in Telegram after the look, while `list_folders` showed it. A name the look does not know is now asked for again, and the look goes on with the folders as they are; `list_folders` brings them up to date too. The default mutes, once read, stay those of the look.
- The look is kept as soon as the two long lists are read: a pause Telegram asks for in the small requests after them no longer costs a second read of the account.

## 1.6.0 — 2026-12-18

From triage to the whole flow: Claude looks at every chat of the account — the main list, the archive, the channels — proposes what to archive, take back, mute, unmute, leave, keep or gather in a folder, and does it after your yes.

**Before you update.** Three more tools write: add `mcp__tg-inbox__archive_chats`, `mcp__tg-inbox__mute_chats` and `mcp__tg-inbox__leave_chats` to `permissions.ask` in `~/.claude/settings.json` — `tg-inbox doctor` names the ones that are missing — and copy `agents/tg-triage.md` again if you use it. **The archive no longer hides a chat**: `read_chat` opens an archived chat or a channel, `overview_chats` lists them, and the lists and the search take `archived=true`. A chat that must stay out of Claude's sight belongs in `exclude` or in a folder of `exclude_folders`. A journal line now counts only for the account it names, and the lines written before this version name none: a chat read before the update is read again before a reply, `fix_sent` does not take a message sent before it, and `scheduled_reply` does not name a text scheduled before it. An explicit `null` in the config stops every call like any other wrong value — leave the key out. The config and the journal keep their format, and going back to 1.5.0 needs no clean-up — unless the config was bound to another account in between: 1.5.0 does not look at the account a journal line names, so move `audit.log` aside before 1.5.0 writes again.

Seeing the whole account:
- `overview_chats`: every chat in one list, without a message text — kind (person, bot, group, supergroup, channel), `archived`, `muted` with `muted_until` or `muted_by_default`, folders, unread, the date of the last message, your own part (`my_last`, or `never_wrote`), and for a group or a channel `public`, `creator`, `admin`, `members`. Filters (`archived`, `kinds`, `muted`, `folder`, `query`, `quiet_days`), three orders (`recent`, `quiet`, `unread`), pages (`next_offset`). `totals` counts the whole account whatever the filters; `closed_chats` says how many chats are never shown. It looks through 3000 chats of the main list and 3000 of the archive (`scan_limit_reached`, `scan_limit_in`), once: the look is kept in the server's memory for 10 minutes, so the pages are one list and a long account is not read again for each of them — Telegram answers a burst of such reads with a pause, and a pause of up to 30 seconds in the middle of the look is waited out. The folders and the default mutes are kept with it and `muted` is told as of the look, so a filter gives the same chats on every page. `as_of` says when it was read, `refresh=true` reads it again, and any change tg-inbox makes drops it. Nothing is kept when a folder of `exclude_folders` takes people by «contacts» or «non-contacts»: who is a contact may change, and a closed chat is never shown from memory. Your own part is looked up for at most 60 chats a call (`my_last_unchecked`) and not asked twice within one look; `own_activity=false` skips it.
- The archive, when asked: `archived=true` in `list_chats`, `waiting_for_reply` and `search_messages`; `read_chat` and `read_chats` open an archived chat by its id and say `archived`. A reply to an archived person goes through like any other, after a read.
- Channels: `read_chat` shows a channel's posts — enough to judge a subscription; triage still leaves channels out, and `send_replies` still writes to people and groups only. `mark_read`, `get_media`, `transcribe` and a search in one chat take a channel or an archived chat too.
- `list_folders` shows what a folder really holds: people, bots, groups and channels, archived ones marked; when Telegram asks to wait before its chat lists can be read, the folders are still named, without their chats (`chats_unchecked`). Which folders a chat is in now follows Telegram's own rule: a chat a folder names stays in it whatever its mute or read state, and an unread mention keeps a muted or read chat in a folder that leaves those out.
- `muted` counts the account's setting for chats of that kind, not only the chat's own (`muted_by_default` in the overview).

Changing it, after your yes:
- `archive_chats`: up to 100 chats into the archive or back.
- `mute_chats`: up to 100 chats, or every chat Telegram shows in one folder now; `until` ends the mute at a moment, and an unmute says so in the chat's own settings, so it holds against a muted default. The chat's other notification settings are sent back as they were. Telegram has no mute for a folder itself: the answer says how many chats the folder holds (`folder_chats`), how many are closed and were left alone (`closed_skipped`), how many could not be reached (`folder_unchecked`) and how many are left for another call (`left_for_next_call`; the next hundred of them are named, `not_done`), and that a chat joining the folder later is not covered. A folder that leaves muted chats out is not guessed at when the account's default mutes cannot be read: the call is refused.
- `leave_chats`: you leave up to 10 groups or unsubscribe from channels. Refused: a chat with a person or a bot (tg-inbox deletes no private chat and no history), a chat you created, a chat `overview_chats` has not shown in the last 48 hours, and a private one that is not named in `invite_only` too — it can be joined again only by an invite. The answer says per chat how to come back (`rejoin`) and whether you were an admin there.
- `edit_folder` takes any chat that is not closed: a channel or an archived one too.
- Every chat of a call is checked before the first is touched; the ids go to the journal before any request; the answer is per chat — done, `unchanged`, `failed` (Telegram refused that chat; the others go on), `unknown` (the request left and no answer came: the call stops and repeats nothing), `not_done` — with `partial` and `stopped_by`. Limits: 300 chats moved and 300 muted an hour, 10 left.
- The allowlist grows by three requests for writes (`folders.EditPeerFolders`, `account.UpdateNotifySettings`, and for leaving `channels.LeaveChannel` / `messages.DeleteChatUser`) and one for reading (`account.GetNotifySettings`). The guard lets a move go only into the archive or out of it, a mute only to one chat — never to the account's defaults — and a leave only for the chat `leave_chats` has just checked, only for you, with no history deleted.
- Closed chats stay closed on every new path: not listed (only their number, `closed_chats`), refused by every change, skipped by a folder mute.

From a review of 1.3–1.5:
- A write asks about read-only again on the config it works with: switching writes off stops a call that was waiting for its turn.
- A read receipt, a sent message and a chat shown by the overview count only for the account the journal line names.
- `send_replies` checks the receipt again right before each chat's first write, and before a text that follows a reaction: an edit made while the replies before it went out stops that chat, and the answer names what was already sent.
- An explicit `null` in the config is a wrong value, not a missing key.
- README: the read-only registration removes the first one before adding (`claude mcp add` refuses a second server of the same name), and the server's name goes before `--env`.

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
