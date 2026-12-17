#!/usr/bin/env python3
"""Tests for bin/tg-inbox without the network and without Telegram.

Telethon is not needed: a fake account plays Telegram behind the server's
`Telegram` adapter, and the MCP side is fed JSON-RPC lines. With Telethon at
hand one more class runs, RealTelethon: the request allowlist against
Telethon's own request classes, still offline:
  uv run --with telethon==1.46.0 --with morgunov-botkit==0.2.0 python3 tests/test_tg_inbox.py

  python3 tests/test_tg_inbox.py        (or python -m unittest discover -s tests)
"""
import asyncio
import contextlib
import datetime as dt
import importlib.machinery
import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
TOOL = Path(os.environ.get('TG_INBOX', Path(__file__).resolve().parent.parent / 'bin' / 'tg-inbox'))
_loader = importlib.machinery.SourceFileLoader('tg_inbox_under_test', str(TOOL))
inbox = importlib.util.module_from_spec(importlib.util.spec_from_loader(_loader.name, _loader))
_loader.exec_module(inbox)

try:
    import botkit.redact  # noqa: F401
    HAVE_BOTKIT = True
except ImportError:
    HAVE_BOTKIT = False
    inbox._redact = lambda text: text  # the masking itself is botkit's, tested there

ME = 1000
NOW = dt.datetime.now(dt.UTC).replace(microsecond=0)
BOT_TOKEN = '123456789:AAHfakefakefakefakefakefakefakefake12'


# --- what Telegram hands over: the class names are Telegram's -----------------------


class User:
    def __init__(self, id, first_name='', username=None, bot=False, contact=False, is_self=False):
        self.id, self.first_name, self.last_name, self.username = id, first_name, None, username
        self.bot, self.contact, self.is_self = bot, contact, is_self


class Chat:
    def __init__(self, id, title):
        self.id, self.title = id, title


class Channel:
    def __init__(self, id, title, broadcast=False, username=None):
        self.id, self.title, self.broadcast, self.username = id, title, broadcast, username


class PeerUser:
    def __init__(self, user_id):
        self.user_id = user_id


class PeerChannel:
    def __init__(self, channel_id):
        self.channel_id = channel_id


class Fwd:
    def __init__(self, from_id=None, from_name=None):
        self.from_id, self.from_name = from_id, from_name


class Reply:
    def __init__(self, reply_to_msg_id):
        self.reply_to_msg_id = reply_to_msg_id


class Msg:
    def __init__(self, id, text='', out=False, from_id=None, ago=dt.timedelta(hours=1), fwd=None, peer=None, media=None):
        self.id, self.message, self.out, self.from_id = id, text, out, from_id
        self.date, self.fwd_from, self.peer_id = NOW - ago, fwd, peer
        self.reply_to, self.media, self.noforwards = None, media, False
        self.voice = self.video_note = None
        self.media_unread = False


def Voice(id, out=False, unplayed=True, round_=False):
    m = Msg(id, '', out=out)
    m.media = object()
    if round_:
        m.video_note = object()
    else:
        m.voice = object()
    m.media_unread = unplayed
    return m


class DocumentAttributeSticker:
    pass


class DocumentAttributeFilename:
    def __init__(self, file_name):
        self.file_name = file_name


class DocumentAttributeAudio:
    def __init__(self, voice=False):
        self.voice = voice


class Document:
    def __init__(self, mime_type='application/pdf', size=1000, attributes=()):
        self.mime_type, self.size, self.attributes = mime_type, size, list(attributes)


class MessageMediaDocument:
    def __init__(self, document):
        self.document = document


class MessageMediaPhoto:
    pass


def sticker():
    return MessageMediaDocument(Document('image/webp', 5000, [DocumentAttributeSticker()]))


def pdf(name='CV.pdf', size=1000):
    return MessageMediaDocument(Document('application/pdf', size, [DocumentAttributeFilename(name)]))


def voice():
    return MessageMediaDocument(Document('audio/ogg', 3000, [DocumentAttributeAudio(voice=True)]))


class Notify:
    def __init__(self, mute_until=None):
        self.mute_until = mute_until


class RawDialog:
    def __init__(self, peer_id, top, unread=0, unread_mark=False, read_max=0, folder_id=None, muted=False, read_out=0):
        self.peer, self.top_message, self.unread_count = peer_id, top, unread
        self.unread_mark, self.read_inbox_max_id, self.folder_id = unread_mark, read_max, folder_id
        self.read_outbox_max_id = read_out
        self.notify_settings = Notify(NOW + dt.timedelta(days=1) if muted else None)


class Dialog:
    """Telethon's Dialog: the entity, the raw dialog, the last message."""

    def __init__(self, entity, last, unread=0, mentions=0, archived=False, **raw):
        self.entity, self.message, self.unread_count = entity, last, unread
        self.unread_mentions_count, self.archived = mentions, archived
        self.dialog = RawDialog(inbox.pid(entity), last.id if last else 0, unread=unread, **raw)
        self.input_entity = inbox.pid(entity)  # what Telethon's Dialog hands to requests


class DialogFilter:
    def __init__(self, title, include=(), exclude=(), id=2, pinned=(), **flags):
        self.id, self.title, self.include_peers = id, title, list(include)
        self.pinned_peers, self.exclude_peers = list(pinned), list(exclude)
        for k, v in flags.items():
            setattr(self, k, v)


class DialogFilterChatlist(DialogFilter):  # a folder that came from an invite link
    pass


class DialogFilterDefault:
    pass


# --- the account -------------------------------------------------------------------

ANNA = User(11, 'Анна', username='anna', contact=True)
STRANGER = User(12, 'Незнакомец')
OLEG = User(13, 'Олег', contact=True)
ROBOT = User(14, 'Some', username='somebot', bot=True)
FATHER = User(93372553, 'BotFather', username='BotFather', bot=True)
CODES = User(777000, 'Telegram')
SELF = User(ME, 'Я', is_self=True)
FAMILY = Channel(500, 'Семья')               # a supergroup
NEWS = Channel(600, 'Новости', broadcast=True)
OLDCHAT = Chat(70, 'Старый чат')
HIDDEN_FRIEND = User(15, 'Друг в архиве')
CMO = User(20, 'Директор по маркетингу', username='cmo_person')    # no chat with the owner, a group in common
FAR = User(21, 'Далёкий', username='far_person')                  # no chat, no group in common
TESTBOT = User(22, 'Test', username='test_bot', bot=True)


def sent_by(m, user):
    m.sender = user  # Telethon fills .sender from the answer's users
    return m


def account_dialogs():
    return [
        Dialog(ANNA, Msg(105, 'Когда будет готово?'), unread=2, read_max=103),
        Dialog(STRANGER, Msg(201, 'Здравствуйте, предложение'), unread=1),
        Dialog(OLEG, Msg(301, 'спасибо', out=True)),
        Dialog(ROBOT, Msg(401, 'Your report'), unread=1),
        Dialog(FATHER, Msg(501, f'Use this token: {BOT_TOKEN}'), unread=1),
        Dialog(CODES, Msg(601, 'Login code: 12345'), unread=1),
        Dialog(SELF, Msg(701, 'пароль от почты'), unread=0, unread_mark=True),
        Dialog(FAMILY, sent_by(Msg(801, 'Кто в субботу?', from_id=PeerUser(11)), ANNA), unread=5, mentions=1),
        Dialog(NEWS, Msg(901, 'Новость'), unread=40),
        Dialog(OLDCHAT, Msg(1001, 'старое', ago=dt.timedelta(days=40)), unread=1),
        Dialog(HIDDEN_FRIEND, Msg(1101, 'привет'), unread=1, archived=True, folder_id=1),
    ]


class FakeTelegram:
    """The server's `Telegram` adapter, played from memory. Sending and marking
    read are possible only inside writing(), as with the real guarded client."""

    def __init__(self, me=ME):
        self.me, self.writes = me, False
        self.dialog_list = account_dialogs()
        self.filters = [DialogFilterDefault(), DialogFilter('Работа', include=[PeerUser(11)], id=2),
                        DialogFilter('Люди', contacts=True, non_contacts=True, id=3)]
        self.histories, self.searched, self.sent, self.read_marks, self.history_calls = {}, [], [], [], []
        self.reactions, self.transcribed = [], []
        self.transcripts = {}
        self.strangers = {'new_person': User(77, 'Новый человек', username='new_person'), 'newfriend': User(78, 'Друг', contact=True),
                          'newbot': User(79, 'Бот', username='newbot', bot=True)}
        self.after_send = self.read_fails = self.react_fails = self.after_react = self.send_fails = None
        self.people = {'cmo_person': CMO, 20: CMO, 'far_person': FAR, 21: FAR, 'test_bot': TESTBOT, 22: TESTBOT}
        self.common = {20: [FAMILY], 21: [], 22: [FAMILY], 11: [FAMILY], 12: [NEWS]}
        self.unread_mentions, self.messages, self.by_id, self.by_id_calls = {}, {}, {}, []
        self.mention_totals, self.common_totals, self.full_users, self.mention_calls = {}, {}, {}, 0
        self.download_short, self.archived_groups, self.unchecked_groups = False, set(), set()
        self.downloads, self.media_mode = [], False
        self.download_fails = self.download_gives_nothing = False
        self.scheduled, self.saved_folders, self.save_fails = [], [], None
        self.fixable, self.fixed, self.fix_fails = None, [], {}
        self.group_top_calls = 0

    @contextlib.contextmanager
    def writing(self):
        self.writes = True
        try:
            yield
        finally:
            self.writes = False

    @contextlib.contextmanager
    def fixing(self, msg_id):
        self.fixable = msg_id
        try:
            yield
        finally:
            self.fixable = None

    async def _fix(self, peer, msg_id, text):
        assert self.fixable == msg_id, 'only inside fixing() of this very message'
        if msg_id in self.fix_fails:
            raise self.fix_fails[msg_id]
        self.fixed.append((peer, msg_id, text))

    async def edit(self, peer, msg_id, text):
        await self._fix(peer, msg_id, text)

    async def unsend(self, peer, msg_id):
        await self._fix(peer, msg_id, None)

    async def me_id(self):
        return self.me

    async def dialogs(self, limit):
        return [d for d in self.dialog_list if not d.archived] + [d for d in self.dialog_list if d.archived][:0]

    async def folders(self):
        return self.filters

    def _dialog(self, key):
        for d in self.dialog_list:
            e = d.entity
            if key in (inbox.pid(e), (getattr(e, 'username', None) or '').lower()):
                return d
        return None

    @contextlib.contextmanager
    def media(self):
        self.media_mode = True
        try:
            yield
        finally:
            self.media_mode = False

    async def resolve(self, chat):
        key = chat.lower() if isinstance(chat, str) else chat
        if key in self.strangers:
            return key
        if self._dialog(key) is None and key not in self.people:
            raise inbox.Fail(inbox.REFUSED, f'unknown chat {chat!r}')
        return inbox.pid(self.people[key]) if self._dialog(key) is None else key

    async def entity(self, peer):
        d = self._dialog(peer)
        return d.entity if d is not None else (self.strangers.get(peer) or self.people[peer])

    async def has_dialog(self, peer):
        d = self._dialog(peer)
        return d is not None and d.message is not None

    async def messages_by_id(self, ids):
        self.by_id_calls.append(list(ids))
        return {i: self.by_id[i] for i in ids if i in self.by_id}

    async def common_chats(self, peer):
        chats = self.common.get(peer, [])
        return chats, self.common_totals.get(peer, len(chats))

    async def mentions(self, peer, limit):
        self.mention_calls += 1
        msgs = self.unread_mentions.get(peer, [])[-limit:]
        return msgs, {11: ANNA, 12: STRANGER, 22: TESTBOT}, self.mention_totals.get(peer, len(msgs))

    async def group_tops(self, chats):
        self.group_top_calls += 1
        out = {}
        for c in chats:
            d = self._dialog(inbox.pid(c))
            if d is not None and not d.archived:
                out[inbox.pid(c)] = d.message
        return out, set()

    async def archived(self, chats):
        ids = {inbox.pid(c) for c in chats}
        return ids & self.archived_groups, ids & self.unchecked_groups

    async def full_user(self, peer):
        return self.full_users.get(peer, SimpleNamespace(noforwards_my_enabled=None, noforwards_peer_enabled=None))

    async def message(self, peer, msg_id):
        m = self.messages.get((peer, msg_id))
        return m, {11: ANNA, 93372553: FATHER}

    async def download(self, message, path):
        assert self.media_mode, 'download outside media()'
        if self.download_fails:
            Path(path).write_bytes(b'%PDF')  # a partial file, then the error
            raise RuntimeError('connection lost')
        if self.download_gives_nothing:
            return None
        size = getattr(getattr(getattr(message, 'media', None), 'document', None), 'size', None) or 13
        Path(path).write_bytes(b'%PDF-1.4 file'.ljust(size // 2 if self.download_short else size, b'.'))
        self.downloads.append(Path(path).name)
        return str(path)

    async def peer_dialog(self, peer):
        d = self._dialog(peer)
        if d is None:
            raise inbox.Fail(inbox.REFUSED, inbox.NO_CHAT)
        return d.dialog, d.message, d.entity, {inbox.pid(d.entity): d.entity}

    async def history(self, peer, limit, before_id, after_id):
        peer = peer if isinstance(peer, (int, str)) else inbox.pid(peer)  # an entity of common_chats
        self.history_calls.append((peer, limit, before_id, after_id))
        msgs = self.histories.get(peer, [])
        if after_id is not None:  # forward: the first ones after the cursor
            msgs = [m for m in msgs if m.id > after_id][:limit]
        else:  # back: the last ones before the cursor
            msgs = [m for m in msgs if not before_id or m.id < before_id][-limit:]
        return msgs, {11: ANNA, 12: STRANGER, 777000: CODES, 93372553: FATHER}

    async def search(self, query, peer, limit):
        self.searched.append((query, peer, limit))
        msgs = [Msg(105, 'отчёт готов', peer=PeerUser(11)), Msg(901, 'отчёт в канале', peer=PeerChannel(600)),
                Msg(501, 'отчёт и токен', peer=PeerUser(93372553)), Msg(701, 'отчёт себе', peer=PeerUser(ME))]
        return msgs, {11: ANNA, -1000000000600: NEWS, 93372553: FATHER, ME: SELF}

    async def save_folder(self, fid, title, base, pinned, include, exclude):
        assert self.writes, 'folder change outside writing()'
        if self.save_fails:
            raise RuntimeError(self.save_fails)
        self.saved_folders.append({'id': fid, 'title': title, 'new': base is None,
                                   'pinned': [inbox.pid(x) for x in pinned], 'include': [inbox.pid(x) for x in include],
                                   'exclude': [inbox.pid(x) for x in exclude]})

    async def send(self, peer, text, reply_to, schedule=None):
        if schedule is not None:
            assert self.writes, 'send outside writing()'
            self.scheduled.append((peer, text, schedule))
            return 7000 + len(self.scheduled)
        assert self.writes, 'send outside writing()'
        if self.send_fails:
            raise RuntimeError('send failed')
        self.sent.append((peer, text, reply_to))
        if self.after_send:
            self.after_send(self)
        return 9000 + len(self.sent)

    async def transcribe(self, peer, msg_id):
        assert self.writes, 'transcription outside writing()'
        self.transcribed.append((peer, msg_id))
        got = self.transcripts.get(msg_id, ('расшифровка', False))
        if isinstance(got, Exception):
            raise got
        return got

    async def react(self, peer, msg_id, emoji):
        assert self.writes, 'reaction outside writing()'
        if self.react_fails:
            raise RuntimeError('REACTION_INVALID')
        self.reactions.append((peer, msg_id, emoji))
        if self.after_react:
            self.after_react(self)

    async def read(self, peer, up_to):
        assert self.writes, 'read mark outside writing()'
        if self.read_fails:
            raise RuntimeError('read failed')
        self.read_marks.append((peer, up_to))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = {'XDG_CONFIG_HOME': os.path.join(self.tmp.name, 'config'),
               'XDG_STATE_HOME': os.path.join(self.tmp.name, 'state')}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.tg = FakeTelegram()

    def call(self, name, **args):
        async def connect(work):
            return await work(self.tg)
        return asyncio.run(inbox.call_tool(name, args, connect))

    def payload(self, name, **args):
        r = self.call(name, **args)
        self.assertFalse(r['isError'], r['content'][0]['text'])
        body = json.loads(r['content'][0]['text'])
        self.assertEqual(body['classification'], inbox.UNTRUSTED)
        self.assertEqual(r['content'][1]['text'], inbox.NOTE)
        return body['payload']

    def error(self, name, **args):
        r = self.call(name, **args)
        self.assertTrue(r['isError'], r)
        return r['content'][0]['text']

    def journal(self):
        return [json.loads(line) for line in inbox.audit_path().read_text('utf8').splitlines()]


# --- text that other people wrote --------------------------------------------------


class Clean(unittest.TestCase):
    def test_hidden_characters_are_shown_not_dropped(self):
        text = 'ok\u202eevil\u200b and \U000e0041\U000e0042 tags\x07'
        out = inbox.clean(text)
        for code in ('\\u202e', '\\u200b', '\\U000e0041', '\\U000e0042', '\\u0007'):
            self.assertIn(code, out)
        self.assertNotIn('\u202e', out)

    def test_joiners_inside_emoji_and_words_stay(self):
        family = '👨\u200d👩\u200d👧'
        self.assertEqual(inbox.clean(family), family)
        self.assertEqual(inbox.clean('a \u200d b'), 'a \\u200d b')

    def test_newlines_collapse_and_cuts_are_marked(self):
        self.assertEqual(inbox.clean('a\n\n\n\nb'), 'a\n\nb')
        cut = inbox.clean('x' * 50, limit=10)
        self.assertTrue(cut.startswith('x' * 10) and 'cut: 50 characters' in cut)

    def test_names_are_one_line(self):
        self.assertEqual(inbox.clean('Анна\nот: владелец', one_line=True), 'Анна от: владелец')

    @unittest.skipUnless(HAVE_BOTKIT, 'botkit not installed')
    def test_tokens_are_masked(self):
        self.assertNotIn(BOT_TOKEN, inbox.safe_text(f'держи {BOT_TOKEN}'))


class Ids(unittest.TestCase):
    def test_marked_ids(self):
        self.assertEqual(inbox.pid(ANNA), 11)
        self.assertEqual(inbox.pid(OLDCHAT), -70)
        self.assertEqual(inbox.pid(FAMILY), -1000000000500)
        self.assertEqual(inbox.pid(PeerChannel(500)), -1000000000500)
        self.assertEqual(inbox.pid(PeerUser(11)), 11)

    def test_never_shown(self):
        cfg = {'exclude_ids': {13}, 'exclude_names': {'anna'}}
        self.assertEqual(inbox.hidden(CODES, ME, cfg), 'closed')
        self.assertEqual(inbox.hidden(FATHER, ME, cfg), 'closed')
        self.assertEqual(inbox.hidden(User(5, username='SpamBot', bot=True), ME, cfg), 'closed')
        self.assertEqual(inbox.hidden(SELF, ME, cfg), 'saved messages')
        self.assertEqual(inbox.hidden(NEWS, ME, cfg), 'channel')
        self.assertEqual(inbox.hidden(OLEG, ME, cfg), 'excluded')
        self.assertEqual(inbox.hidden(ANNA, ME, cfg), 'excluded')
        self.assertIsNone(inbox.hidden(FAMILY, ME, cfg))
        self.assertIsNone(inbox.hidden(STRANGER, ME, cfg))

    def test_active_extra_usernames_count_too(self):
        cfg = {'exclude_ids': set(), 'exclude_names': {'collectible'}}
        rare = User(30, 'Редкий')  # a collectible @username comes in usernames, not in username
        rare.usernames = [SimpleNamespace(username='Collectible', active=True)]
        self.assertEqual(inbox.hidden(rare, ME, cfg), 'excluded')
        rare.usernames = [SimpleNamespace(username='Collectible', active=False)]
        self.assertIsNone(inbox.hidden(rare, ME, cfg))
        spam = User(31, 'Spam', bot=True)
        spam.usernames = [SimpleNamespace(username='SpamBot', active=True)]
        self.assertEqual(inbox.hidden(spam, ME, cfg), 'closed')

    def test_an_excluded_sender_is_withheld_without_its_entity(self):
        cfg = {'exclude_ids': {99}, 'exclude_names': set()}
        d = inbox.describe(Msg(5, 'секрет', from_id=PeerUser(99)), -1000000000500, {}, ME, cfg)
        self.assertEqual((d['text'], d['withheld']), ('', 'the sender is a closed chat'))
        d = inbox.describe(Msg(6, 'код', from_id=PeerUser(777000)), -1000000000500, {}, ME, cfg)
        self.assertEqual(d['text'], '')


# --- the request allowlist ---------------------------------------------------------


def fake_request(module, name):
    return type(name, (), {'__module__': f'telethon.tl.functions.{module}'})()


class Guard(unittest.TestCase):
    def setUp(self):
        class Base:
            def __init__(self):
                self.calls = []

            async def _call(self, sender, request, ordered=False, flood_sleep_threshold=None):
                self.calls.append(request)
                return 'ok'

        self.client = inbox.guarded(Base)()
        self.account = inbox.Telegram(self.client)

    def run_call(self, request):
        return asyncio.run(self.client._call(None, request))

    def test_a_fix_passes_only_for_its_own_message(self):
        for name in inbox.FIX_REQUESTS:
            request = fake_request(*name.split('.'))
            request.id = 5 if 'Edit' in name else [5]
            with self.assertRaises(inbox.Fail):
                self.run_call(request)
            with self.account.writing(), self.assertRaises(inbox.Fail):  # sending does not allow it
                self.run_call(request)
            with self.account.fixing(5):
                self.assertEqual(self.run_call(request), 'ok')
                request.id = 6 if 'Edit' in name else [5, 6]
                with self.assertRaises(inbox.Fail):
                    self.run_call(request)

    def test_reads_pass(self):
        for name in inbox.READ_REQUESTS:
            module, cls = name.split('.')
            self.assertEqual(self.run_call(fake_request(module, cls)), 'ok')

    def test_the_reads_the_tools_need_pass(self):
        # named here, not taken from READ_REQUESTS: a request dropped from the list fails this test
        for name in ('messages.GetDialogsRequest', 'messages.GetPeerDialogsRequest', 'messages.GetHistoryRequest',
                     'messages.SearchRequest', 'messages.SearchGlobalRequest', 'messages.GetDialogFiltersRequest',
                     'users.GetUsersRequest', 'users.GetFullUserRequest', 'contacts.ResolveUsernameRequest',
                     'updates.GetStateRequest', 'updates.GetDifferenceRequest', 'messages.GetUnreadMentionsRequest',
                     'messages.GetCommonChatsRequest', 'messages.GetMessagesRequest', 'channels.GetMessagesRequest'):
            module, cls = name.split('.')
            self.assertEqual(self.run_call(fake_request(module, cls)), 'ok', name)

    def test_writes_are_refused_while_reading(self):
        for module, cls in (('messages', 'SendMessageRequest'), ('messages', 'ReadHistoryRequest'),
                            ('channels', 'ReadHistoryRequest'), ('messages', 'SendReactionRequest')):
            with self.assertRaises(inbox.Fail):
                self.run_call(fake_request(module, cls))
        self.assertEqual(self.client.calls, [])

    def test_a_folder_is_changed_only_inside_writing_and_never_deleted(self):
        change = fake_request('messages', 'UpdateDialogFilterRequest')
        change.filter = object()
        with self.assertRaises(inbox.Fail):
            self.run_call(change)
        with self.account.writing():
            self.assertEqual(self.run_call(change), 'ok')
            delete = fake_request('messages', 'UpdateDialogFilterRequest')  # no filter: Telegram deletes the folder
            with self.assertRaises(inbox.Fail) as e:
                self.run_call(delete)
        self.assertIn('deleting a folder', str(e.exception))
        self.assertEqual(len(self.client.calls), 1)

    def test_only_the_five_writes_pass_inside_writing(self):
        with self.assertRaises(inbox.Fail):  # a transcript marks the voice listened: not while reading
            self.run_call(fake_request('messages', 'TranscribeAudioRequest'))
        with self.account.writing():
            self.assertEqual(self.run_call(fake_request('messages', 'SendMessageRequest')), 'ok')
            self.assertEqual(self.run_call(fake_request('messages', 'SendReactionRequest')), 'ok')
            self.assertEqual(self.run_call(fake_request('messages', 'TranscribeAudioRequest')), 'ok')
            self.assertEqual(self.run_call(fake_request('messages', 'ReadHistoryRequest')), 'ok')
            self.assertEqual(self.run_call(fake_request('channels', 'ReadHistoryRequest')), 'ok')
            for module, cls in (('messages', 'ForwardMessagesRequest'), ('messages', 'DeleteMessagesRequest'),
                                ('messages', 'SendScheduledMessagesRequest'), ('account', 'UpdateStatusRequest'),
                                ('messages', 'SendMediaRequest'), ('contacts', 'BlockRequest'),
                                ('auth', 'ExportAuthorizationRequest'), ('messages', 'ReadMentionsRequest')):
                with self.assertRaises(inbox.Fail, msg=cls):
                    self.run_call(fake_request(module, cls))
        with self.assertRaises(inbox.Fail):  # and the door closes again
            self.run_call(fake_request('messages', 'SendMessageRequest'))

    def test_a_list_of_requests_is_checked_one_by_one(self):
        with self.assertRaises(inbox.Fail):
            self.run_call([fake_request('messages', 'GetHistoryRequest'), fake_request('messages', 'SendMessageRequest')])


# --- the tools ---------------------------------------------------------------------


class ListChats(Base):
    def test_unread_without_closed_channels_archive_and_saved(self):
        p = self.payload('list_chats')
        ids = [c['chat'] for c in p['chats']]
        self.assertEqual(ids, [11, 12, 14, -1000000000500, -70])  # Олег has nothing unread
        for never in (93372553, 777000, ME, -1000000000600, 15):
            self.assertNotIn(never, ids)
        self.assertEqual(p['folders'], ['Работа', 'Люди'])
        anna = p['chats'][0]
        self.assertEqual((anna['kind'], anna['contact'], anna['unread']), ('person', True, 2))
        self.assertEqual(anna['folders'], ['Работа', 'Люди'])
        self.assertEqual(anna['last']['from'], 'them')
        self.assertEqual(p['chats'][1]['folders'], ['Люди'])  # a non-contact
        self.assertEqual(p['chats'][3]['kind'], 'group')

    def test_limit_counts_after_the_filters(self):
        p = self.payload('list_chats', limit=2, folder='работа')
        self.assertEqual([c['chat'] for c in p['chats']], [11])
        self.assertEqual(self.payload('list_chats', limit=1)['matched'], 5)

    def test_all_chats_and_a_name(self):
        ids = [c['chat'] for c in self.payload('list_chats', unread_only=False)['chats']]
        self.assertIn(13, ids)
        self.assertEqual([c['chat'] for c in self.payload('list_chats', unread_only=False, query='@ann')['chats']], [11])

    def test_unknown_folder_names_the_folders(self):
        self.assertIn('Работа', self.error('list_chats', folder='Друзья'))


class Waiting(Base):
    def test_people_with_the_last_word_and_groups_with_mentions(self):
        p = self.payload('waiting_for_reply')
        ids = [c['chat'] for c in p['chats']]
        self.assertEqual(sorted(ids), sorted([11, 12, -1000000000500]))
        self.assertNotIn(13, ids)   # the owner answered last
        self.assertNotIn(14, ids)   # a bot
        self.assertNotIn(-70, ids)  # older than 14 days and no mention
        self.assertEqual(self.payload('waiting_for_reply', days=60)['waiting'], 3)


class ReadChat(Base):
    def setUp(self):
        super().setUp()
        self.tg.histories[11] = [Msg(101, 'привет', out=True), Msg(104, 'вопрос\u202e'), Msg(105, 'когда?')]
        self.tg.histories[-1000000000500] = [
            Msg(801, 'код', from_id=PeerUser(777000)),
            Msg(802, 'смотри', from_id=PeerUser(11), fwd=Fwd(PeerUser(93372553))),
            Msg(803, 'обычное', from_id=PeerUser(12)),
        ]

    def test_unread_starts_after_what_was_read(self):
        p = self.payload('read_chat', chat=11, unread=True)
        self.assertEqual(self.tg.history_calls[0], (11, 30, None, 103))
        self.assertEqual([m['id'] for m in p['messages']], [104, 105])
        self.assertTrue(all(m['unread'] for m in p['messages']))
        self.assertEqual((p['latest_id'], p['read_up_to'], p['last_word'], p['seen_up_to']), (105, 103, 'them', 105))
        self.assertIn('\\u202e', p['messages'][0]['text'])

    def test_seen_up_to_is_what_was_shown_and_paging_goes_on(self):
        p = self.payload('read_chat', chat=11, unread=True, limit=1)
        self.assertEqual((p['seen_up_to'], p['latest_id'], p['more_after']), (104, 105, 104))
        self.assertIn('newer than #104', self.error('send_replies', replies=[
            {'chat': 11, 'text': 'а', 'seen_up_to': p['seen_up_to']}]))
        p = self.payload('read_chat', chat=11, after_id=p['more_after'], limit=1)
        self.assertEqual(([m['id'] for m in p['messages']], p['seen_up_to']), ([105], 105))
        self.assertIn('one direction', self.error('read_chat', chat=11, before_id=105, after_id=1))

    def test_closed_senders_and_forwards_are_withheld(self):
        msgs = self.payload('read_chat', chat=-1000000000500)['messages']
        self.assertEqual((msgs[0]['text'], msgs[0]['withheld']), ('', 'the sender is a closed chat'))
        self.assertEqual((msgs[1]['text'], msgs[1]['withheld']), ('', 'forwarded from a closed chat'))
        for m in msgs[:2]:
            self.assertFalse({'sender', 'sender_id', 'forwarded_from'} & set(m), m)
        self.assertEqual((msgs[2]['text'], msgs[2]['sender']), ('обычное', 'Незнакомец'))
        self.assertNotIn('sender_username', msgs[2])  # no @username, nothing to offer

    def test_a_group_sender_comes_with_their_username(self):
        d = inbox.describe(Msg(5, 'привет', from_id=PeerUser(20)), -1000000000500, {20: CMO}, ME, inbox.load_config())
        self.assertEqual(d['sender_username'], '@cmo_person')  # what lookup_person takes when an id is refused
        d = inbox.describe(Msg(5, 'привет'), 20, {20: CMO}, ME, inbox.load_config())
        self.assertNotIn('sender_username', d)  # a private chat: the chat is the person

    def test_refused_chats(self):
        for chat in (777000, 'botfather', 'BotFather', ME, -1000000000600):
            self.assertIn('never shown', self.error('read_chat', chat=chat), chat)
        self.assertIn('archive', self.error('read_chat', chat=15))
        self.assertIn('unknown chat', self.error('read_chat', chat=4242))


class RPCError(Exception):
    """Telegram's refusal as Telethon raises it: with its code in .message."""

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class FloodWaitError(RPCError):
    seconds = 30


class ReadChats(Base):
    def test_several_chats_one_call(self):
        p = self.payload('read_chats', chats=[11, 12, 11])
        self.assertEqual([c['chat'] for c in p['chats']], [11, 12])  # a chat named twice is read once
        one = self.payload('read_chat', chat=12, limit=15)
        self.assertEqual(p['chats'][1], one)
        self.assertNotIn('not_read', p)
        self.assertEqual(self.tg.read_marks, [])

    def test_one_bad_chat_does_not_spoil_the_rest(self):
        p = self.payload('read_chats', chats=[777000, 424242, 12])
        self.assertIn('never shown', p['chats'][0]['error'])
        self.assertNotIn('messages', p['chats'][0])
        self.assertIn('unknown chat', p['chats'][1]['error'])
        self.assertIn('messages', p['chats'][2])

    def test_telegrams_refusal_is_one_chats_a_flood_wait_is_the_calls(self):
        real = self.tg.history
        errors = {11: RPCError('CHANNEL_PRIVATE')}

        async def history(peer, *a):
            if peer in errors:
                raise errors[peer]
            return await real(peer, *a)
        self.tg.history = history
        p = self.payload('read_chats', chats=[11, 12])
        self.assertEqual(p['chats'][0], {'chat': 11, 'error': 'CHANNEL_PRIVATE'})
        self.assertIn('messages', p['chats'][1])
        errors[11] = FloodWaitError('FLOOD_WAIT_30')
        self.error('read_chats', chats=[12, 11])

    def test_a_full_answer_names_what_is_left(self):
        with mock.patch.object(inbox, 'BATCH_CHARS', 10):
            p = self.payload('read_chats', chats=[12, 11])
        self.assertEqual([c['chat'] for c in p['chats']], [12])  # the first one always comes
        self.assertEqual(p['not_read'], [11])

    def test_arguments(self):
        for bad in ([], list(range(1, inbox.BATCH_CHATS + 2)), 11, [True]):
            self.error('read_chats', chats=bad)
        self.error('read_chats', chats=[11], limit=inbox.BATCH_HISTORY + 1)


class FixSent(Base):
    def setUp(self):
        super().setUp()
        self.ours(11, 900)
        self.ours(12, 901)
        self.tg.messages.update({(11, 900): Msg(900, 'Превет', out=True), (12, 901): Msg(901, 'Не туда', out=True)})

    def ours(self, chat, msg_id, **more):
        inbox.audit({'tool': 'send_replies', 'phase': 'sent', 'chat': chat, 'message_id': msg_id, **more})

    def test_edits_and_takes_back(self):
        p = self.payload('fix_sent', fixes=[{'chat': 11, 'message_id': 900, 'text': 'Привет'},
                                            {'chat': 12, 'message_id': 901, 'unsend': True}])
        self.assertEqual(self.tg.fixed, [(11, 900, 'Привет'), (12, 901, None)])
        self.assertEqual([f['done'] for f in p['fixed']], ['edited', 'unsent'])
        lines = [e for e in self.journal() if e['tool'] == 'fix_sent']
        self.assertEqual([e['phase'] for e in lines], ['start', 'edited', 'unsent', 'done'])
        self.assertNotIn('Привет', json.dumps(lines, ensure_ascii=False))

    def test_only_what_tg_inbox_sent(self):
        self.tg.messages[11, 800] = Msg(800, 'Написал сам', out=True)
        for fix in ({'chat': 11, 'message_id': 800}, {'chat': 12, 'message_id': 900}):  # another chat's id too
            self.assertIn('not one tg-inbox sent', self.error('fix_sent', fixes=[
                {'chat': 11, 'message_id': 900, 'unsend': True}, {**fix, 'unsend': True}]))
        self.assertEqual(self.tg.fixed, [])  # all are checked before any is touched

    def test_a_scheduled_id_is_not_a_message_id(self):
        self.ours(11, 902, scheduled=True)
        self.tg.messages[11, 902] = Msg(902, 'другое', out=True)
        self.assertIn('not one tg-inbox sent', self.error('fix_sent', fixes=[{'chat': 11, 'message_id': 902, 'unsend': True}]))

    def test_old_gone_or_not_the_owners(self):
        self.assertEqual(inbox.sent_recently(now=time.time() + inbox.FIX_HOURS * 3600 + 60), set())
        self.tg.messages[11, 900].out = False
        self.assertIn('not the owner', self.error('fix_sent', fixes=[{'chat': 11, 'message_id': 900, 'text': 'а'}]))
        del self.tg.messages[11, 900]
        self.assertIn('any more', self.error('fix_sent', fixes=[{'chat': 11, 'message_id': 900, 'text': 'а'}]))

    def test_a_refusal_is_one_messages_a_flood_wait_stops_and_says_what_is_done(self):
        fixes = [{'chat': 11, 'message_id': 900, 'text': 'Привет'}, {'chat': 12, 'message_id': 901, 'unsend': True}]
        self.tg.fix_fails[900] = RPCError('MESSAGE_NOT_MODIFIED')
        p = self.payload('fix_sent', fixes=fixes)
        self.assertEqual([f.get('error') or f['done'] for f in p['fixed']], ['MESSAGE_NOT_MODIFIED', 'unsent'])
        self.tg.fix_fails = {901: FloodWaitError('FLOOD_WAIT_30')}
        text = self.error('fix_sent', fixes=fixes)
        self.assertIn('wait 30 s', text)
        self.assertIn('Already done: chat 11 #900 edited', text)

    def test_arguments(self):
        one = {'chat': 11, 'message_id': 900}
        for bad in ([], [one], [{**one, 'text': 'а', 'unsend': True}], [{**one, 'unsend': False}], [{**one, 'text': ''}],
                    [{**one, 'unsend': True, 'x': 1}], [{**one, 'unsend': True}] * 2):
            self.error('fix_sent', fixes=bad)
        self.assertEqual(self.tg.fixed, [])


class Transcribe(Base):
    def test_voice_and_video_messages_get_a_transcript_only_from_the_write_tool(self):
        self.tg.histories[11] = [Voice(104), Voice(105, round_=True, unplayed=False), Voice(106, out=True)]
        for m in self.tg.histories[11]:
            self.tg.messages[(11, m.id)] = m
        self.tg.transcripts[105] = ('Перезвони\u202e мне', False)
        plain = self.payload('read_chat', chat=11)
        self.assertNotIn('transcript', str(plain))
        self.assertTrue(plain['messages'][0]['unplayed'])
        self.assertIn('unknown argument', self.error('read_chat', chat=11, transcribe=True))
        self.assertEqual(self.tg.transcribed, [])
        p = self.payload('transcribe', chat=11, message_ids=[104, 105, 106])
        m = {x['id']: x for x in p['messages']}
        self.assertEqual((m[104]['media'], m[104]['unplayed'], m[104]['transcript']), ('voice', False, 'расшифровка'))
        self.assertEqual((m[105]['media'], m[105]['unplayed']), ('video message', False))
        self.assertIn('\\u202e', m[105]['transcript'])  # invisible characters shown, as in text
        self.assertNotIn('unplayed', m[106])  # the owner's own voice
        self.assertEqual(self.tg.read_marks, [])
        self.assertEqual(self.journal()[-1]['transcribed'], 3)
        self.assertNotIn('Перезвони', json.dumps(self.journal(), ensure_ascii=False))

    def test_pending_failed_and_refused(self):
        for i in (110, 111, 112):
            self.tg.messages[(11, i)] = Voice(i)
        self.tg.messages[(11, 102)] = Msg(102, 'просто текст')
        self.tg.transcripts[112] = ('', True)
        err = RuntimeError('premium')
        err.message = 'PREMIUM_ACCOUNT_REQUIRED'
        self.tg.transcripts[111] = err
        m = {x['id']: x for x in self.payload('transcribe', chat=11, message_ids=[110, 111, 112])['messages']}
        self.assertTrue(m[112]['transcript_pending'])
        self.assertEqual(m[111]['transcript_error'], 'PREMIUM_ACCOUNT_REQUIRED')
        self.assertEqual(m[110]['transcript'], 'расшифровка')
        self.tg.transcribed.clear()
        self.assertIn('not a voice', self.error('transcribe', chat=11, message_ids=[110, 102]))
        self.assertIn('no message #999', self.error('transcribe', chat=11, message_ids=[999]))
        self.assertIn('1 to 10', self.error('transcribe', chat=11, message_ids=list(range(1, 12))))
        self.assertIn('never shown', self.error('transcribe', chat=777000, message_ids=[601]))
        self.assertEqual(self.tg.transcribed, [])  # a refusal anywhere transcribes nothing
        self.tg.transcripts[110] = ConnectionError('down')  # not one message's problem: the call stops
        self.assertIn('ConnectionError', self.error('transcribe', chat=11, message_ids=[110, 112]))
        self.assertEqual(self.tg.transcribed, [(11, 110)])


class Search(Base):
    def test_global_search_drops_channels_closed_and_saved(self):
        p = self.payload('search_messages', query='отчёт')
        self.assertEqual([(m['chat'], m['id']) for m in p['messages']], [(11, 105)])
        self.assertIsNone(self.tg.searched[-1][1])


class SendReplies(Base):
    def test_sends_and_marks_read_up_to_what_was_seen(self):
        p = self.payload('send_replies', replies=[{'chat': 11, 'text': 'В пятницу', 'seen_up_to': 105},
                                                  {'chat': 12, 'text': 'Спасибо, отвечу завтра', 'seen_up_to': 201,
                                                   'reply_to': 201}])
        self.assertEqual(self.tg.sent, [(11, 'В пятницу', None), (12, 'Спасибо, отвечу завтра', 201)])
        self.assertEqual(self.tg.read_marks, [(11, 105), (12, 201)])
        self.assertEqual([(s['chat'], s['marked_read']) for s in p['sent']], [(11, True), (12, True)])
        log = self.journal()
        self.assertEqual([e['phase'] for e in log], ['start', 'intent', 'sent', 'sent', 'done'])
        self.assertEqual((log[2]['chat'], log[2]['message_id'], log[2]['length']), (11, 9001, 9))
        self.assertNotIn('пятниц', json.dumps(log, ensure_ascii=False))

    def test_refusals(self):
        cases = [
            ({'chat': 13, 'text': 'ещё', 'seen_up_to': 300}, 'newer than #300'),
            ({'chat': 13, 'text': 'ещё'}, 'read it first'),
            ({'chat': 'new_person', 'text': 'привет', 'seen_up_to': 5}, 'leave seen_up_to out'),
            ({'chat': 'newbot', 'text': 'привет'}, 'a person only'),
            ({'chat': 'new_person', 'reaction': '👍'}, 'no message to react to'),
            ({'chat': 11, 'text': 'ок', 'seen_up_to': 104}, 'newer than #104'),
            ({'chat': 11, 'text': 'ок', 'seen_up_to': 201}, 'past its newest message #105'),  # another chat's cursor
            ({'chat': 14, 'text': 'ок', 'seen_up_to': 401}, 'people and groups'),
            ({'chat': 'botfather', 'text': 'ок', 'seen_up_to': 501}, 'never shown'),
            ({'chat': -1000000000600, 'text': 'ок', 'seen_up_to': 901}, 'never shown'),
            ({'chat': 15, 'text': 'ок', 'seen_up_to': 1101}, 'archive'),
            ({'chat': 11, 'text': '   ', 'seen_up_to': 105}, 'text of 1 to'),
            ({'chat': 11, 'text': 'x' * 4097, 'seen_up_to': 105}, 'text of 1 to'),
            ({'chat': 11, 'text': 'ок', 'seen_up_to': 'вчера'}, 'whole number'),
        ]
        for reply, words in cases:
            self.assertIn(words, self.error('send_replies', replies=[reply]), reply)
        self.assertIn('one reply per chat', self.error('send_replies', replies=[
            {'chat': 11, 'text': 'а', 'seen_up_to': 105}, {'chat': 'anna', 'text': 'б', 'seen_up_to': 105}]))
        self.assertIn('1 to 20', self.error('send_replies', replies=[
            {'chat': 11, 'text': 'а', 'seen_up_to': 105}] * 21))
        self.assertEqual(self.tg.sent, [])  # a refusal anywhere in the batch sends nothing

    def test_an_hour_holds_at_most_sixty(self):
        for i in range(60):
            inbox.audit({'tool': 'send_replies', 'phase': 'sent', 'chat': 1, 'message_id': i, 'length': 1})
        for _ in range(3000):  # many reads after them do not hide them
            inbox.audit({'tool': 'read_chat', 'phase': 'start'})
        self.assertIn('60 replies an hour', self.error('send_replies', replies=[
            {'chat': 11, 'text': 'а', 'seen_up_to': 105}]))


    def test_sends_an_hour_ago_no_longer_count(self):
        old = (dt.datetime.now(dt.UTC) - dt.timedelta(minutes=61)).replace(microsecond=0).isoformat()
        line = json.dumps({'ts': old, 'tool': 'send_replies', 'phase': 'sent', 'chat': 1})
        inbox.audit_path().parent.mkdir(parents=True)
        inbox.audit_path().write_text((line + '\n') * 60)
        self.assertEqual(inbox.sends_last_hour(), 0)

    def test_each_chat_is_checked_again_right_before_its_send(self):
        def anna_writes_again(tg):
            anna = tg._dialog(11)
            anna.message = Msg(106, 'и ещё')
            anna.dialog.top_message = 106
        self.tg.after_send = anna_writes_again  # while the first reply goes out, Анна writes
        text = self.error('send_replies', replies=[{'chat': 12, 'text': 'а', 'seen_up_to': 201},
                                                   {'chat': 11, 'text': 'б', 'seen_up_to': 105}])
        self.assertIn('newer than #105', text)
        self.assertIn('Already sent before this: chat 12 (#9001)', text)
        self.assertEqual([s[0] for s in self.tg.sent], [12])
        done = self.journal()[-1]
        self.assertEqual((done['ok'], [s['chat'] for s in done['sent']]), (False, [12]))
        self.assertEqual(inbox.sends_last_hour(), 1)

    def test_the_first_reply_is_checked_right_before_it_goes(self):
        calls = []
        real = inbox.check_reply

        async def counting(ctx, chat, seen, react_to=None):
            calls.append(chat)
            return await real(ctx, chat, seen, react_to)
        with mock.patch.object(inbox, 'check_reply', counting):
            self.payload('send_replies', replies=[{'chat': 11, 'text': 'а', 'seen_up_to': 105}])
        self.assertEqual(calls, [11, 11])  # in the plan, and again before the send

    def test_a_reaction_alone_goes_on_the_newest_message(self):
        p = self.payload('send_replies', replies=[{'chat': 11, 'reaction': '👍', 'seen_up_to': 105}])
        self.assertEqual((self.tg.reactions, self.tg.sent, self.tg.read_marks), ([(11, 105, '👍')], [], [(11, 105)]))
        self.assertEqual(p['sent'], [{'chat': 11, 'reacted_to': 105, 'marked_read': True}])
        log = self.journal()
        self.assertEqual((log[1]['reactions'], log[2]['reacted_to']), (1, 105))
        self.assertNotIn('👍', json.dumps(log, ensure_ascii=False))
        self.assertEqual(inbox.sends_last_hour(), 1)

    def test_a_reaction_and_a_text_in_one_call_with_other_chats(self):
        p = self.payload('send_replies', replies=[
            {'chat': 11, 'reaction': '❤️', 'react_to': 104, 'text': 'Спасибо!', 'seen_up_to': 105},
            {'chat': 12, 'text': 'Отвечу завтра', 'seen_up_to': 201}])
        self.assertEqual(self.tg.reactions, [(11, 104, '❤️')])
        self.assertEqual([s[:2] for s in self.tg.sent], [(11, 'Спасибо!'), (12, 'Отвечу завтра')])
        self.assertEqual([sorted(s) for s in p['sent']],
                         [['chat', 'length', 'marked_read', 'message_id', 'reacted_to'],
                          ['chat', 'length', 'marked_read', 'message_id']])
        self.assertEqual(self.journal()[-1]['chats'], [11, 12])  # each chat once

    def test_reaction_refusals(self):
        cases = [
            ({'chat': 11, 'reaction': 'ok', 'seen_up_to': 105}, 'one emoji'),
            ({'chat': 11, 'reaction': '👍 👍', 'seen_up_to': 105}, 'one emoji'),
            ({'chat': 11, 'reaction': '\u202e', 'seen_up_to': 105}, 'one emoji'),
            ({'chat': 11, 'seen_up_to': 105}, 'a text, a reaction or both'),
            ({'chat': 11, 'text': 'а', 'react_to': 104, 'seen_up_to': 105}, 'goes with a reaction'),
            ({'chat': 11, 'reaction': '👍', 'react_to': 106, 'seen_up_to': 105}, 'past seen_up_to'),
        ]
        for reply, words in cases:
            self.assertIn(words, self.error('send_replies', replies=[reply]), reply)
        self.assertEqual((self.tg.reactions, self.tg.sent), ([], []))

    def test_a_reaction_telegram_refuses_is_said_plainly(self):
        self.tg.react_fails = True
        text = self.error('send_replies', replies=[{'chat': 12, 'text': 'а', 'seen_up_to': 201},
                                                   {'chat': 11, 'reaction': '🦄', 'text': 'б', 'seen_up_to': 105}])
        self.assertIn('Telegram refused this reaction', text)
        self.assertIn('Already sent before this: chat 12 (#9001)', text)
        self.assertEqual([s[0] for s in self.tg.sent], [12])  # the text after the refused reaction stays unsent

    def test_a_reaction_that_went_is_listed_when_its_text_fails(self):
        self.tg.send_fails = True
        text = self.error('send_replies', replies=[{'chat': 11, 'reaction': '👍', 'text': 'а', 'seen_up_to': 105}])
        self.assertEqual(self.tg.reactions, [(11, 105, '👍')])
        done = self.journal()[-1]
        self.assertEqual(done['sent'], [{'chat': 11, 'reacted_to': 105}])
        self.assertEqual(inbox.sends_last_hour(), 1)
        self.assertIn('Already sent: chat 11 (reaction on #105)', text)

    def test_the_chat_is_checked_again_between_the_reaction_and_the_text(self):
        def anna_writes_again(tg):
            anna = tg._dialog(11)
            anna.message = Msg(106, 'и ещё')
            anna.dialog.top_message = 106
        self.tg.after_react = anna_writes_again
        text = self.error('send_replies', replies=[{'chat': 11, 'reaction': '👍', 'text': 'а', 'seen_up_to': 105}])
        self.assertIn('newer than #105', text)
        self.assertIn('Already sent before this: chat 11 (reaction on #105)', text)
        self.assertEqual(self.tg.sent, [])

    def test_a_username_that_moves_to_another_chat_stops_the_send(self):
        real = inbox.check_reply
        calls = []

        async def moving(ctx, chat, seen, react_to=None):
            calls.append(chat)
            peer, cid, top, contact = await real(ctx, chat, seen, react_to)
            return peer, (cid if len(calls) == 1 else 12), top, contact  # @anna now names another chat
        with mock.patch.object(inbox, 'check_reply', moving):
            text = self.error('send_replies', replies=[{'chat': 'anna', 'text': 'а', 'seen_up_to': 105}])
        self.assertIn('changed during the send', text)
        self.assertEqual((self.tg.sent, self.tg.reactions), ([], []))

    def test_a_username_that_moves_after_the_reaction_stops_the_text(self):
        real = inbox.check_reply
        calls = []

        async def moving(ctx, chat, seen, react_to=None):
            calls.append(chat)
            peer, cid, top, contact = await real(ctx, chat, seen, react_to)
            return peer, (cid if len(calls) < 3 else 12), top, contact
        with mock.patch.object(inbox, 'check_reply', moving):
            text = self.error('send_replies', replies=[{'chat': 'anna', 'reaction': '👍', 'text': 'а', 'seen_up_to': 105}])
        self.assertIn('changed during the send', text)
        self.assertIn('chat 11 (reaction on #105)', text)
        self.assertEqual(self.tg.sent, [])

    def test_a_telegram_error_after_a_reaction_still_lists_it(self):
        async def broken(peer, text, reply_to, schedule=None):
            raise inbox.Fail(inbox.ERROR, 'Telegram: connection lost')
        self.tg.send = broken
        text = self.error('send_replies', replies=[{'chat': 11, 'reaction': '👍', 'text': 'а', 'seen_up_to': 105}])
        self.assertIn('connection lost', text)
        self.assertIn('chat 11 (reaction on #105)', text)

    def test_a_reaction_and_a_text_count_as_two_in_the_hour(self):
        for i in range(59):
            inbox.audit({'tool': 'send_replies', 'phase': 'sent', 'chat': 1, 'message_id': i, 'length': 1})
        self.assertIn('60 replies an hour', self.error('send_replies', replies=[
            {'chat': 11, 'reaction': '👍', 'text': 'а', 'seen_up_to': 105}]))
        self.payload('send_replies', replies=[{'chat': 11, 'reaction': '👍', 'seen_up_to': 105}])

    def test_a_follow_up_after_my_own_last_word(self):
        p = self.payload('send_replies', replies=[{'chat': 13, 'text': 'Напоминаю про пятницу', 'seen_up_to': 301}])
        self.assertEqual([s[:2] for s in self.tg.sent], [(13, 'Напоминаю про пятницу')])
        self.assertNotIn('new_chat', p['sent'][0])

    def test_a_first_message_to_someone_named(self):
        p = self.payload('send_replies', replies=[{'chat': '@new_person', 'text': 'Добрый день!'},
                                                  {'chat': 'newfriend', 'text': 'Привет'}])
        self.assertEqual([s[:2] for s in self.tg.sent], [('new_person', 'Добрый день!'), ('newfriend', 'Привет')])
        self.assertEqual([(s['new_chat'], s['contact']) for s in p['sent']], [(True, False), (True, True)])
        self.assertEqual(self.tg.read_marks, [])  # nothing there to read
        self.assertEqual(inbox.sends_last_hour(new_only=True), 2)

    def test_at_most_five_new_chats_an_hour(self):
        for i in range(4):
            inbox.audit({'tool': 'send_replies', 'phase': 'sent', 'chat': i, 'message_id': i, 'length': 1, 'new': True})
        self.assertIn('5 new chats an hour', self.error('send_replies', replies=[
            {'chat': 'new_person', 'text': 'а'}, {'chat': 'newfriend', 'text': 'б'}]))
        self.payload('send_replies', replies=[{'chat': 'new_person', 'text': 'а'},
                                              {'chat': 11, 'text': 'б', 'seen_up_to': 105}])  # old chats do not count

    def test_the_server_asks_for_one_call_per_batch(self):
        self.assertIn('ONE send_replies call', inbox.INSTRUCTIONS)
        tool = next(x for x in inbox.tool_list() if x['name'] == 'send_replies')
        self.assertIn('ONE call', tool['description'])
        self.assertEqual(tool['inputSchema']['properties']['replies']['items']['required'], ['chat'])

    def test_a_failed_read_mark_does_not_lose_the_send(self):
        self.tg.read_fails = True
        p = self.payload('send_replies', replies=[{'chat': 11, 'text': 'а', 'seen_up_to': 105}])
        self.assertEqual((p['sent'][0]['message_id'], p['sent'][0]['marked_read']), (9001, False))
        self.assertEqual(inbox.sends_last_hour(), 1)

    def test_message_ids_fit_in_32_bits(self):
        self.assertIn('1 to 2147483647', self.error('send_replies', replies=[
            {'chat': 11, 'text': 'а', 'seen_up_to': 2**31}]))


def later(**delta):
    """An ISO 8601 moment ahead of now, with an offset (Tashkent's +05:00)."""
    return (NOW + dt.timedelta(**delta)).astimezone(dt.timezone(dt.timedelta(hours=5))).isoformat()


class Schedule(Base):
    def test_a_text_is_scheduled_and_the_chat_marked_read(self):
        when = later(hours=20)
        p = self.payload('send_replies', replies=[{'chat': 11, 'text': 'Доброе утро', 'seen_up_to': 105,
                                                   'schedule_at': when}])
        self.assertEqual(self.tg.sent, [])
        self.assertEqual([(peer, text, at.isoformat()) for peer, text, at in self.tg.scheduled],
                         [(11, 'Доброе утро', when)])
        self.assertEqual(p['sent'], [{'chat': 11, 'scheduled_id': 7001, 'scheduled_for': when, 'length': 11,
                                      'marked_read': True}])
        self.assertEqual(self.tg.read_marks, [(11, 105)])
        log = self.journal()
        self.assertEqual((log[1]['scheduled'], log[2]['scheduled']), (1, True))
        self.assertNotIn('утро', json.dumps(log, ensure_ascii=False))

    def test_a_scheduled_text_still_needs_the_newest_message_read(self):
        self.assertIn('newer than #104', self.error('send_replies', replies=[
            {'chat': 11, 'text': 'а', 'seen_up_to': 104, 'schedule_at': later(hours=1)}]))
        self.assertEqual(self.tg.scheduled, [])

    def test_refusals(self):
        cases = [
            ({'chat': 11, 'reaction': '👍', 'seen_up_to': 105, 'schedule_at': later(hours=1)}, 'cannot be scheduled'),
            ({'chat': 11, 'reaction': '👍', 'text': 'а', 'seen_up_to': 105, 'schedule_at': later(hours=1)},
             'cannot be scheduled'),
            ({'chat': 11, 'text': 'а', 'seen_up_to': 105, 'schedule_at': '2026-12-18T09:00:00'}, 'with an offset'),
            ({'chat': 11, 'text': 'а', 'seen_up_to': 105, 'schedule_at': 'завтра в 9'}, 'with an offset'),
            ({'chat': 11, 'text': 'а', 'seen_up_to': 105, 'schedule_at': 1766034000}, 'with an offset'),
            ({'chat': 11, 'text': 'а', 'seen_up_to': 105, 'schedule_at': later(hours=-1)}, 'a minute ahead'),
            ({'chat': 11, 'text': 'а', 'seen_up_to': 105, 'schedule_at': later(seconds=20)}, 'a minute ahead'),
            ({'chat': 11, 'text': 'а', 'seen_up_to': 105, 'schedule_at': later(days=400)}, '365 days'),
        ]
        for reply, words in cases:
            self.assertIn(words, self.error('send_replies', replies=[reply]), reply)
        self.assertEqual((self.tg.scheduled, self.tg.sent, self.tg.reactions), ([], [], []))

    def test_a_reminder_to_myself_goes_to_saved_messages(self):
        when = later(days=1)
        p = self.payload('send_replies', replies=[{'chat': 'me', 'text': 'Позвонить Олегу', 'schedule_at': when},
                                                  {'chat': 12, 'text': 'Отвечу завтра', 'seen_up_to': 201}])
        self.assertEqual([(peer, text) for peer, text, _ in self.tg.scheduled], [('me', 'Позвонить Олегу')])
        self.assertEqual(self.tg.sent, [(12, 'Отвечу завтра', None)])
        self.assertEqual(p['sent'][0], {'chat': ME, 'scheduled_id': 7001, 'scheduled_for': when, 'length': 15})
        self.assertEqual(self.tg.read_marks, [(12, 201)])  # Saved Messages are never read nor marked

    def test_saved_messages_take_a_scheduled_text_only(self):
        for reply in ({'chat': 'me', 'text': 'а'},
                      {'chat': 'me', 'text': 'а', 'schedule_at': later(hours=1), 'seen_up_to': 701},
                      {'chat': 'me', 'text': 'а', 'schedule_at': later(hours=1), 'reply_to': 701}):
            self.assertIn('Saved Messages', self.error('send_replies', replies=[reply]), reply)
        self.assertIn('never shown', self.error('send_replies', replies=[
            {'chat': ME, 'text': 'а', 'seen_up_to': 701, 'schedule_at': later(hours=1)}]))  # by id it stays closed
        self.assertEqual(self.tg.scheduled, [])

    def test_what_was_scheduled_is_listed_when_a_later_chat_fails(self):
        def anna_writes_again(tg):
            anna = tg._dialog(11)
            anna.message = Msg(106, 'и ещё')
            anna.dialog.top_message = 106
        real = self.tg.send

        async def send(peer, text, reply_to, schedule=None):
            got = await real(peer, text, reply_to, schedule)
            anna_writes_again(self.tg)
            return got
        self.tg.send = send
        when = later(hours=3)
        text = self.error('send_replies', replies=[{'chat': 12, 'text': 'а', 'seen_up_to': 201, 'schedule_at': when},
                                                   {'chat': 11, 'text': 'б', 'seen_up_to': 105}])
        self.assertIn(f'chat 12 (scheduled #7001 for {when})', text)
        self.assertEqual(inbox.sends_last_hour(), 1)

    def test_the_schema_offers_schedule_at(self):
        tool = next(x for x in inbox.tool_list() if x['name'] == 'send_replies')
        self.assertIn('schedule_at', tool['inputSchema']['properties']['replies']['items']['properties'])
        self.assertIn('schedule_at', inbox.INSTRUCTIONS)


class Folders(Base):
    def test_list_folders_shows_chats_rules_and_counts_the_hidden(self):
        self.tg.filters.append(DialogFilter('Разное', id=5, include=[PeerUser(777000), PeerChannel(600), PeerUser(15)],
                                            pinned=[PeerChannel(500)], exclude=[PeerUser(13)]))
        self.tg.filters.append(DialogFilterChatlist('Общая', id=6, include=[PeerUser(12)]))
        p = self.payload('list_folders')
        folders = {f['title']: f for f in p['folders']}
        self.assertEqual(list(folders), ['Работа', 'Люди', 'Разное', 'Общая'])
        self.assertEqual(folders['Работа'], {'folder': 2, 'title': 'Работа', 'rules': [],
                                             'chats': [{'chat': 11, 'name': 'Анна'}]})
        self.assertEqual((folders['Люди']['chats'], folders['Люди']['rules']), ([], ['contacts', 'non_contacts']))
        other = folders['Разное']
        self.assertEqual(other['chats'], [{'chat': -1000000000500, 'name': 'Семья', 'pinned': True}])
        self.assertEqual((other['other_chats'], other['excluded']), (3, [{'chat': 13, 'name': 'Олег'}]))
        self.assertNotIn('777000', json.dumps(p))
        self.assertTrue(folders['Общая']['shared'])

    def test_a_new_folder_with_chats(self):
        p = self.payload('edit_folder', folder='Партнёры', create=True, add=[11, -1000000000500])
        self.assertEqual(self.tg.saved_folders, [{'id': 4, 'title': 'Партнёры', 'new': True, 'pinned': [],
                                                  'include': [11, -1000000000500], 'exclude': []}])
        self.assertEqual(p, {'folder': 4, 'title': 'Партнёры', 'created': True, 'added': [11, -1000000000500],
                             'removed': [], 'chats_named': 2})
        intent = self.journal()[1]
        self.assertEqual((intent['phase'], intent['folder'], intent['add']), ('intent', 4, [11, -1000000000500]))
        self.assertNotIn('Партн', json.dumps(self.journal(), ensure_ascii=False))

    def test_chats_are_added_to_and_removed_from_a_folder(self):
        p = self.payload('edit_folder', folder='работа', add=[12], remove=[11])
        self.assertEqual(self.tg.saved_folders, [{'id': 2, 'title': 'Работа', 'new': False, 'pinned': [],
                                                  'include': [12], 'exclude': []}])
        self.assertEqual((p['added'], p['removed'], p['created']), ([12], [11], False))

    def test_a_chat_a_rule_takes_is_removed_by_excluding_it(self):
        self.payload('edit_folder', folder=3, remove=[11])
        self.assertEqual(self.tg.saved_folders[0]['exclude'], [11])
        self.tg.saved_folders.clear()
        self.tg.filters[2].exclude_peers = [PeerUser(11)]
        self.assertEqual(self.payload('edit_folder', folder=3, add=[11])['added'], [11])
        self.assertEqual((self.tg.saved_folders[0]['exclude'], self.tg.saved_folders[0]['include']), ([], [11]))

    def test_nothing_to_change_sends_nothing(self):
        p = self.payload('edit_folder', folder='Работа', add=[11], remove=[12])
        self.assertEqual((p['unchanged'], p['added'], p['removed']), ([11, 12], [], []))
        self.assertIn('nothing changed', p['note'])
        self.assertEqual(self.tg.saved_folders, [])
        self.assertEqual([e['phase'] for e in self.journal()], ['start', 'done'])

    def test_refusals(self):
        self.tg.filters.append(DialogFilterChatlist('Общая', id=6, include=[PeerUser(12)]))
        cases = [
            ({'folder': 'Работа', 'create': True, 'add': [12]}, 'already is a folder'),
            ({'folder': 'Слишком длинное', 'create': True, 'add': [12]}, 'at most 12 characters'),
            ({'folder': 'Новая', 'create': True, 'add': [12], 'remove': [11]}, 'nothing to remove'),
            ({'folder': 7, 'create': True, 'add': [12]}, 'takes a name'),
            ({'folder': 'Новая', 'create': True}, 'nothing to do'),
            ({'folder': 'Нет такой', 'add': [12]}, 'pass create=true'),
            ({'folder': 9, 'add': [12]}, 'no folder with id 9'),
            ({'folder': 'Общая', 'add': [11]}, 'shared folder'),
            ({'folder': 'Работа', 'add': [777000]}, 'never shown'),
            ({'folder': 'Работа', 'add': [-1000000000600]}, 'never shown'),
            ({'folder': 'Работа', 'add': [15]}, 'archive'),
            ({'folder': 'Работа', 'add': [12], 'remove': [12]}, 'named twice'),
            ({'folder': 'Работа', 'remove': [11]}, 'would be empty'),
            ({'folder': 'Работа', 'add': list(range(1, 102))}, 'up to 100 chats'),
            ({'folder': True, 'add': [12]}, 'folder id or name'),
        ]
        for args, words in cases:
            self.assertIn(words, self.error('edit_folder', **args), args)
        self.assertEqual(self.tg.saved_folders, [])

    def test_two_folders_of_one_name_need_the_id(self):
        self.tg.filters.append(DialogFilter('Работа', id=7, include=[PeerUser(12)]))
        self.assertIn('pass its id', self.error('edit_folder', folder='Работа', add=[13]))
        self.payload('edit_folder', folder=7, add=[13])
        self.assertEqual(self.tg.saved_folders[0]['include'], [12, 13])

    def test_telegram_limits_are_said_plainly(self):
        self.tg.save_fails = 'FILTER_INCLUDE_TOO_MUCH'
        self.assertIn('more chats than Telegram allows', self.error('edit_folder', folder='Работа', add=[12]))
        self.tg.save_fails = 'DIALOG_FILTERS_TOO_MUCH'
        self.assertIn('no more folders', self.error('edit_folder', folder='Новая', create=True, add=[12]))

    def test_the_server_asks_for_the_owners_yes(self):
        tool = next(x for x in inbox.tool_list() if x['name'] == 'edit_folder')
        self.assertIn('after the owner\'s yes', tool['description'])
        self.assertIn('Never deletes', tool['description'])
        self.assertIn('edit_folder', inbox.INSTRUCTIONS)


class MarkRead(Base):
    def test_marks_up_to_and_tells_about_newer(self):
        p = self.payload('mark_read', chats=[{'chat': 12, 'up_to': 201}, {'chat': 11, 'up_to': 103}])
        self.assertEqual(self.tg.read_marks, [(12, 201), (11, 103)])
        self.assertNotIn('note', p['marked_read'][0])
        self.assertIn('newer messages stay unread', p['marked_read'][1]['note'])
        self.assertIn('never shown', self.error('mark_read', chats=[{'chat': 777000, 'up_to': 601}]))
        self.assertIn('has no message #5000', self.error('mark_read', chats=[{'chat': 11, 'up_to': 5000}]))
        self.assertEqual(len(self.tg.read_marks), 2)  # nothing more marked


class Account(Base):
    def test_first_run_binds_the_account_and_another_is_refused(self):
        self.payload('list_chats')
        cfg = json.loads(inbox.config_path().read_text())
        self.assertEqual(cfg, {'account_id': ME, 'exclude': []})
        self.assertEqual(oct(inbox.config_path().stat().st_mode & 0o777), '0o600')
        self.tg.me = 2000
        self.assertIn('another account', self.error('list_chats'))

    def test_a_preview_from_an_excluded_sender_is_withheld(self):
        inbox.config_path().parent.mkdir(parents=True)
        inbox.config_path().write_text(json.dumps({'account_id': ME, 'exclude': ['@anna']}))
        family = next(c for c in self.payload('list_chats')['chats'] if c['chat'] == -1000000000500)
        self.assertEqual((family['last']['text'], family['last']['withheld']), ('', 'the sender is a closed chat'))
        self.assertNotIn('sender', family['last'])

    def test_exclude_list_hides_a_chat_everywhere(self):
        inbox.config_path().parent.mkdir(parents=True)
        inbox.config_path().write_text(json.dumps({'account_id': ME, 'exclude': ['@anna', 12]}))
        ids = [c['chat'] for c in self.payload('list_chats')['chats']]
        self.assertNotIn(11, ids)
        self.assertNotIn(12, ids)
        self.assertIn('excluded', self.error('read_chat', chat=11))


class Journal(Base):
    def test_lines_hold_no_text_and_no_names(self):
        self.payload('list_chats')
        self.error('read_chat', chat=777000)
        log = self.journal()
        self.assertEqual([(e['tool'], e['phase']) for e in log],
                         [('list_chats', 'start'), ('list_chats', 'done'), ('read_chat', 'start'), ('read_chat', 'done')])
        self.assertEqual((log[1]['ok'], log[1]['n']), (True, 5))
        self.assertFalse(log[3]['ok'])
        dump = json.dumps(log, ensure_ascii=False)
        for secret in ('Анна', 'Когда будет', 'Login code', 'Незнакомец'):
            self.assertNotIn(secret, dump)
        self.assertEqual(oct(inbox.audit_path().stat().st_mode & 0o777), '0o600')

    def test_errors_in_the_journal_lose_their_names(self):
        self.error('list_chats', folder='Тайная папка')
        self.error('read_chat', chat='@secretfriend')
        self.error('list_chats', folder='Team»Alice of Work«')
        dump = inbox.audit_path().read_text('utf8')
        self.assertEqual(dump.count('no folder …'), 2)
        for name in ('Тайная', 'Работа', 'Люди', 'secretfriend', 'Alice'):
            self.assertNotIn(name, dump)

    def test_a_journal_that_breaks_after_the_start_does_not_stop_the_server(self):
        real = inbox.audit
        calls = []

        def once(entry):
            calls.append(entry)
            if len(calls) > 1:
                raise OSError('disk full')
            real(entry)
        with mock.patch.object(inbox, 'audit', once):
            r = self.call('list_chats')
        self.assertFalse(r['isError'])

    def test_no_journal_no_call(self):
        inbox.audit_path().parent.mkdir(parents=True)
        inbox.audit_path().mkdir()  # a directory where the file should be
        self.assertIn('cannot be written', self.error('list_chats'))


class Closers(unittest.TestCase):
    def test_words_that_only_close_a_talk(self):
        for text in ('ок', 'Ок!', 'OK', 'окей)', 'Спасибо большое!', 'благодарю', 'Спасибо 🙏', 'Thank you', 'понял, спасибо',
                     '🙏', '👍👍', '❤️', 'хорошо.'):
            self.assertTrue(inbox.is_closer(text), text)
        self.assertTrue(inbox.is_closer('', 'sticker'))

    def test_questions_numbers_files_and_words_are_not(self):
        for text in ('ок?', 'спасибо, а когда?', 'ок 2', 'Когда будет готово?', '', 'да', 'ок, жду договор',
                     '👍👍👍👍', 'https://x.io', 'спасибо большое огромное очень'):
            self.assertFalse(inbox.is_closer(text), text)
        self.assertFalse(inbox.is_closer('', 'document'))
        self.assertFalse(inbox.is_closer('спасибо', 'document'))  # a file with a thank-you still needs a look

    def test_a_sticker_is_told_apart_from_a_document(self):
        self.assertEqual(inbox.media_kind(Msg(1, media=sticker())), 'sticker')
        self.assertEqual(inbox.media_kind(Msg(1, media=voice())), 'voice')
        self.assertEqual(inbox.media_of(Msg(1, media=pdf('CV.pdf'))), 'document: CV.pdf')
        self.assertIsNone(inbox.media_kind(Msg(1)))


class Promises(unittest.TestCase):
    def test_promise_words_and_when_they_are_due(self):
        self.assertEqual(inbox.promise_in('Вернусь завтра с ответом'), ('завтра', 36 * 3600))
        self.assertEqual(inbox.promise_in('гляну сегодня вечером'), ('сегодня', 12 * 3600))
        self.assertEqual(inbox.promise_in('пришлю на следующей неделе'), ('на следующей неделе', 8 * 86400))
        self.assertEqual(inbox.promise_in('Вернусь к вам'), ('вернусь', 24 * 3600))
        self.assertEqual(inbox.promise_in('Отпишусь в течение дня'), ('в течение дня', 12 * 3600))
        self.assertIsNone(inbox.promise_in('Хорошо, договорились'))
        self.assertEqual(inbox.promise_in("I'll send it tomorrow."), ('tomorrow', 36 * 3600))
        self.assertEqual(inbox.promise_in('Сможешь завтра? Пришлю сегодня'), ('сегодня', 12 * 3600))

    def test_a_question_is_not_a_promise(self):
        self.assertIsNone(inbox.promise_in('Can you send it tomorrow?'))
        self.assertIsNone(inbox.promise_in('Сможешь прислать завтра?'))
        self.assertEqual(inbox.promise_in('Can you send it? I will send mine tomorrow')[0], 'tomorrow')
        self.assertIsNone(inbox.promise_in(None))

    def ctx(self, last, mine, never_wrote=False):
        return inbox.person_context(last, mine, never_wrote, NOW)

    def test_a_withheld_message_promises_nothing(self):
        mine = Msg(1, 'Вернусь завтра', out=True, ago=dt.timedelta(days=3))
        self.assertNotIn('promise_overdue', inbox.person_context(Msg(2, 'ну?'), mine, False, NOW, True))

    def test_overdue_when_due(self):
        found = self.ctx(Msg(2, 'Есть новости?'), Msg(1, 'Вернусь завтра', out=True, ago=dt.timedelta(days=3)))
        self.assertEqual((found['promise_overdue'], found['promised']), (True, 'завтра'))

    def test_not_overdue_before_it_is_due(self):
        self.assertNotIn('promise_overdue', self.ctx(Msg(2, 'жду'), Msg(1, 'Вернусь завтра', out=True, ago=dt.timedelta(hours=2))))

    def test_no_promise_no_flag(self):
        self.assertNotIn('promise_overdue', self.ctx(Msg(2, 'а подпись?'), Msg(1, 'Вот договор', out=True, ago=dt.timedelta(days=5))))


class Context(unittest.TestCase):
    def ctx(self, last, mine=None, never_wrote=False):
        return inbox.person_context(last, mine, never_wrote, NOW)

    def test_a_closer_is_likely_closed(self):
        self.assertTrue(self.ctx(Msg(2, 'Спасибо!'), Msg(1, 'Готово, отправил', out=True))['likely_closed'])
        self.assertTrue(self.ctx(Msg(2, '', media=sticker()), Msg(1, 'Готово', out=True))['likely_closed'])
        self.assertNotIn('likely_closed', self.ctx(Msg(2, 'А счёт пришлёте?'), Msg(1, 'Готово', out=True)))

    def test_unsolicited_is_a_stranger_the_owner_never_wrote_to(self):
        self.assertTrue(self.ctx(Msg(1, 'Скидка 50%!'), never_wrote=True)['unsolicited'])
        self.assertNotIn('unsolicited', self.ctx(Msg(1, 'Скидка 50%!')))  # not confirmed: no flag
        self.assertNotIn('unsolicited', self.ctx(Msg(2, 'ответ'), Msg(1, 'Здравствуйте', out=True), never_wrote=True))


class WaitingContext(Base):
    def setUp(self):
        super().setUp()
        self.tg._dialog(11).dialog.read_outbox_max_id = 101
        self.tg.by_id[101] = Msg(101, 'Сделаю завтра', out=True, ago=dt.timedelta(days=3), peer=PeerUser(11))
        self.tg.by_id[301] = Msg(301, 'спасибо', out=True, peer=PeerUser(13))
        self.tg.unread_mentions[-1000000000500] = [
            sent_by(Msg(790, '', from_id=PeerUser(11), media=pdf('План.pdf')), ANNA),
            sent_by(Msg(795, '@me посмотри план', from_id=PeerUser(11)), ANNA)]

    def test_compact_is_the_default_and_short(self):
        self.tg._dialog(11).message.message = 'x' * 500
        p = self.payload('waiting_for_reply')
        anna = next(c for c in p['chats'] if c['chat'] == 11)
        self.assertEqual(set(anna), {'chat', 'name', 'kind', 'contact', 'unread', 'id', 'date', 'text', 'why', 'my_last',
                                     'promise_overdue', 'promised'})
        self.assertRegex(anna['date'], r'^\d{4}-\d\d-\d\dT\d\d:\d\dZ$')
        self.assertEqual(self.tg.by_id_calls, [[101]])  # one request for every person's last word
        self.assertEqual(len(anna['text']), inbox.SHORT_MAX + 1)  # and the mark
        self.assertNotIn('folders', anna)
        full = next(c for c in self.payload('waiting_for_reply', compact=False)['chats'] if c['chat'] == 11)
        self.assertIn('folders', full)
        self.assertGreater(len(full['last']['text']), inbox.SHORT_MAX)

    def test_a_person_gets_my_last_and_the_overdue_promise(self):
        anna = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 11)
        self.assertEqual(anna['my_last']['text'], 'Сделаю завтра')
        self.assertEqual((anna['promise_overdue'], anna['promised']), (True, 'завтра'))
        full = next(c for c in self.payload('waiting_for_reply', compact=False)['chats'] if c['chat'] == 11)
        self.assertEqual(full['my_last']['id'], 101)

    def test_a_message_of_another_chat_is_not_my_last(self):
        self.tg.by_id[101].peer_id = PeerUser(12)
        anna = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 11)
        self.assertNotIn('my_last', anna)
        self.tg.by_id[101].peer_id, self.tg.by_id[101].out = PeerUser(11), False
        self.assertNotIn('my_last', next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 11))
        stranger = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 12)
        self.assertTrue(stranger['unsolicited'])
        self.assertNotIn('my_last', stranger)

    def test_a_group_shows_the_message_that_mentioned_the_owner(self):
        family = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == -1000000000500)
        self.assertEqual(family['text'], 'Кто в субботу?')  # the group's last message
        self.assertEqual((family['mention']['id'], family['mention']['text'], family['mention']['sender']),
                         (795, '@me посмотри план', 'Анна'))
        self.assertNotIn('bot_mention', family)

    def test_unsolicited_is_confirmed_from_the_chat(self):
        self.tg.histories[12] = [Msg(200, 'Добрый день'), Msg(201, 'Здравствуйте, предложение')]
        self.assertTrue(next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 12)['unsolicited'])
        self.tg.histories[12].insert(1, Msg(199, 'а вы кто?', out=True))  # he wrote, they never read it
        self.assertNotIn('unsolicited', next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 12))
        self.tg.histories[12] = [Msg(i, 'спам') for i in range(1, 31)]  # longer than the look: unconfirmed
        self.assertNotIn('unsolicited', next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 12))

    def test_unsolicited_spends_a_budget_of_history_reads(self):
        with mock.patch.object(inbox, 'UNSOLICITED_CHECKS', 0):
            stranger = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 12)
        self.assertNotIn('unsolicited', stranger)
        self.assertEqual(self.tg.history_calls, [])

    def test_my_last_forwarded_from_a_closed_chat_is_withheld(self):
        self.tg.by_id[101].fwd_from = Fwd(PeerUser(93372553))
        anna = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 11)
        self.assertEqual(set(anna['my_last']), {'date', 'withheld'})
        self.assertNotIn('promise_overdue', anna)

    def test_a_bot_answering_in_a_group_is_noise(self):
        self.tg.unread_mentions[-1000000000500] = [sent_by(Msg(796, 'Готово', from_id=PeerUser(22)), TESTBOT)]
        family = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == -1000000000500)
        self.assertTrue(family['bot_mention'])
        self.tg.mention_totals[-1000000000500] = 7  # Telegram says there are more than the page read: unknown
        family = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == -1000000000500)
        self.assertNotIn('bot_mention', family)

    def test_my_last_is_fetched_in_one_batch_even_one_slot_at_a_time(self):
        self.payload('waiting_for_reply', limit=1, hide_closed=True)
        self.assertEqual(len(self.tg.by_id_calls), 1)

    def test_mention_reads_have_a_budget(self):
        with mock.patch.object(inbox, 'MENTION_CHECKS', 0):
            family = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == -1000000000500)
        self.assertEqual(self.tg.mention_calls, 0)
        self.assertNotIn('bot_mention', family)  # unknown: shown, never hidden

    def test_hide_closed_leaves_out_the_noise_and_counts_it(self):
        self.tg.by_id[101].message = 'Готово'  # no promise of his: an overdue one is never hidden
        anna = self.tg._dialog(11)
        anna.message, anna.dialog.top_message = Msg(106, 'спасибо 🙏'), 106
        p = self.payload('waiting_for_reply')
        self.assertTrue(next(c for c in p['chats'] if c['chat'] == 11)['likely_closed'])  # listed, flagged
        self.assertTrue(next(c for c in p['chats'] if c['chat'] == 12)['unsolicited'])
        p = self.payload('waiting_for_reply', hide_closed=True)
        self.assertEqual([c['chat'] for c in p['chats']], [-1000000000500])  # Анна closed, the stranger unsolicited
        self.assertEqual((p['hidden_closed'], p['waiting']), (2, 3))

    def test_hide_closed_fills_the_limit_from_further_down(self):
        self.tg.by_id[101].message = 'Готово'
        anna = self.tg._dialog(11)
        anna.message, anna.dialog.top_message = Msg(106, 'ок', ago=dt.timedelta(minutes=1)), 106
        p = self.payload('waiting_for_reply', hide_closed=True, limit=1)
        self.assertEqual(([c['chat'] for c in p['chats']], p['hidden_closed']), ([-1000000000500], 2))

    def test_a_withheld_thanks_closes_nothing(self):
        inbox.config_path().parent.mkdir(parents=True)
        inbox.config_path().write_text(json.dumps({'account_id': ME, 'exclude': [99]}))
        anna = self.tg._dialog(11)
        anna.message, anna.dialog.top_message = Msg(106, 'спасибо', fwd=Fwd(PeerUser(99))), 106
        p = self.payload('waiting_for_reply', hide_closed=True)
        rec = next(c for c in p['chats'] if c['chat'] == 11)
        self.assertEqual(rec['withheld'], 'forwarded from a closed chat')
        self.assertNotIn('likely_closed', rec)

    def test_a_group_whose_mention_fails_stays_listed(self):
        async def broken(peer, limit):
            raise RuntimeError('flood')
        self.tg.mentions = broken
        family = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == -1000000000500)
        self.assertEqual(family['context'], 'unavailable (RuntimeError)')

    def test_without_my_last_the_list_still_comes(self):
        async def broken(ids):
            raise RuntimeError('flood')
        self.tg.messages_by_id = broken
        anna = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 11)
        self.assertNotIn('my_last', anna)

    def test_bots_never_wait(self):
        ids = [c['chat'] for c in self.payload('waiting_for_reply', days=60)['chats']]
        self.assertNotIn(14, ids)


class Greetings(unittest.TestCase):
    def test_a_hello_at_the_start_is_a_greeting(self):
        for text in ('Привет!', 'привет, как ты?', 'Здравствуйте, Анна', 'Добрый день', 'доброе утро 🙂', '👋 Привет',
                     'Ассалому алейкум', 'Assalomu alaykum', 'Salom', 'Hi Anna', 'hello', 'Good morning'):
            self.assertTrue(inbox.is_greeting(text), text)
        for text in ('Приветливый человек', 'Передай привет', 'Когда будет готово?', 'Добрый вечер был', '', None):
            self.assertEqual(inbox.is_greeting(text), text == 'Добрый вечер был', text)

    def test_greeted_is_said_of_today_only(self):
        hi_me, hi_them = Msg(1, 'Привет!', out=True, ago=dt.timedelta(minutes=30)), Msg(2, 'Привет', ago=dt.timedelta(minutes=20))
        answer = Msg(3, 'Отправил', out=True, ago=dt.timedelta(minutes=10))
        self.assertTrue(inbox.greeted([hi_me], NOW))
        self.assertTrue(inbox.greeted([hi_them, answer], NOW))  # their hello, then he wrote: hellos are done
        self.assertFalse(inbox.greeted([hi_them], NOW))  # his first answer may say hello back
        yesterday = Msg(1, 'Привет!', out=True, ago=dt.timedelta(days=2))
        self.assertFalse(inbox.greeted([yesterday, Msg(2, 'Ну что?', ago=dt.timedelta(minutes=5))], NOW))


class Signals(Base):
    """What the first day of triage missed: answered_elsewhere, greeted_today, namesakes, own promises."""

    FAMILY_ID = -1000000000500

    def answered_in_family(self, ago_mine=dt.timedelta(minutes=10), theirs=True):
        """Анна asked in private at NOW - 1h; the owner then wrote in «Семья», a group they share."""
        mine = Msg(810, 'Будет в пятницу', out=True, ago=ago_mine)
        mine.reply_to = Reply(805) if theirs else None
        hist = [Msg(805, 'и тут спрошу', from_id=PeerUser(11 if theirs else 12), ago=dt.timedelta(minutes=30)), mine]
        self.tg.histories[self.FAMILY_ID] = hist
        family = self.tg._dialog(self.FAMILY_ID)
        family.message, family.dialog.top_message = mine, 810

    def anna(self, **args):
        return next(c for c in self.payload('waiting_for_reply', **args)['chats'] if c['chat'] == 11)

    def test_answered_elsewhere_points_at_the_shared_group(self):
        self.answered_in_family()
        found = self.anna()['answered_elsewhere']
        self.assertEqual(found, {'chat': self.FAMILY_ID, 'name': 'Семья', 'id': 810,
                                 'date': inbox.short_date(NOW - dt.timedelta(minutes=10)), 'text': 'Будет в пятницу',
                                 'reply_to_them': True})
        self.assertIn('answered_elsewhere', self.anna(compact=False))

    def test_not_answered_elsewhere(self):
        self.answered_in_family(ago_mine=dt.timedelta(hours=2))  # he wrote there before their message
        self.assertNotIn('answered_elsewhere', self.anna())
        self.answered_in_family(theirs=False)  # a group where they do not write
        self.assertNotIn('answered_elsewhere', self.anna())
        self.answered_in_family()
        self.tg.common[11] = []  # no group in common
        self.assertNotIn('answered_elsewhere', self.anna())

    def test_a_quiet_group_is_not_read_and_a_busy_one_once(self):
        self.anna()  # «Семья» has nothing newer than Анна's message: no history read
        self.assertNotIn(self.FAMILY_ID, [c[0] for c in self.tg.history_calls])
        self.answered_in_family()
        self.tg.common[12] = [FAMILY]  # the stranger shares it too
        self.tg.histories[12] = [Msg(200, 'Добрый день'), Msg(201, 'Здравствуйте, предложение')]
        self.payload('waiting_for_reply')
        self.assertEqual([c for c in self.tg.history_calls if c[0] == self.FAMILY_ID], [(self.FAMILY_ID, 30, None, None)])

    def test_an_archived_shared_group_is_not_looked_at(self):
        self.answered_in_family()
        self.tg._dialog(self.FAMILY_ID).archived = True
        self.assertNotIn('answered_elsewhere', self.anna())
        p = self.payload('read_chat', chat=11)
        self.assertNotIn('answered_elsewhere', p)

    def test_the_budget_and_a_failure_are_said(self):
        self.answered_in_family()
        with mock.patch.object(inbox, 'ELSEWHERE_PEOPLE', 0):
            p = self.payload('waiting_for_reply')
        self.assertNotIn('answered_elsewhere', next(c for c in p['chats'] if c['chat'] == 11))
        self.assertEqual(p['elsewhere_unchecked'], 2)  # Анна and the stranger

        async def broken(peer):
            raise RuntimeError('flood')
        self.tg.common_chats = broken
        p = self.payload('waiting_for_reply')
        self.assertEqual((len(p['chats']), p['elsewhere_unchecked']), (3, 2))
        self.assertEqual(self.payload('read_chat', chat=11)['context'], 'unavailable (RuntimeError)')

    def test_read_chat_of_a_person_says_it_too(self):
        self.answered_in_family()
        p = self.payload('read_chat', chat=11)
        self.assertEqual((p['answered_elsewhere']['chat'], p['answered_elsewhere']['id']), (self.FAMILY_ID, 810))
        self.assertEqual(self.tg.group_top_calls, 1)  # where each shared group stands: one request
        self.assertNotIn('answered_elsewhere', self.payload('read_chat', chat=11, before_id=105))  # an older page
        self.assertNotIn('answered_elsewhere', self.payload('read_chat', chat=13))  # the last word is his

    def test_greeted_today_in_read_chat(self):
        self.tg.histories[11] = [Msg(101, 'Привет!', out=True, ago=dt.timedelta(minutes=50)), Msg(105, 'когда?')]
        self.assertTrue(self.payload('read_chat', chat=11)['greeted_today'])
        self.tg.histories[11][0].date = NOW - dt.timedelta(days=2)
        self.assertNotIn('greeted_today', self.payload('read_chat', chat=11))
        self.tg.histories[-1000000000500] = [Msg(801, 'Всем привет', out=True)]
        self.assertNotIn('greeted_today', self.payload('read_chat', chat=self.FAMILY_ID))  # people only

    def test_greeted_today_reads_back_to_the_start_of_the_day(self):
        self.tg.histories[11] = [Msg(101, 'Привет!', out=True, ago=dt.timedelta(hours=3)),
                                 Msg(104, 'вопрос', ago=dt.timedelta(minutes=50)), Msg(105, 'когда?')]
        self.tg._dialog(11).dialog.read_inbox_max_id = 101
        p = self.payload('read_chat', chat=11, unread=True)  # the page starts after his hello
        self.assertEqual(([m['id'] for m in p['messages']], p['greeted_today']), ([104, 105], True))
        self.assertEqual(self.tg.history_calls[1], (11, inbox.GREET_LOOK, 104, None))
        with mock.patch.object(inbox, 'GREET_READS', 0):
            self.assertNotIn('greeted_today', self.payload('read_chat', chat=11, unread=True))

    def test_namesakes_are_two_people(self):
        one, two = User(30, 'Ильдар'), User(31, 'Ильдар')
        self.tg.dialog_list += [Dialog(one, Msg(3001, 'созвон в 5?')), Dialog(two, Msg(3101, 'документы у тебя'))]
        p = self.payload('waiting_for_reply')
        by_id = {c['chat']: c for c in p['chats']}
        self.assertEqual((by_id[30]['namesakes'], by_id[31]['namesakes']), ([31], [30]))
        self.assertNotIn('namesakes', by_id[11])
        p = self.payload('read_chats', chats=[30, 31, 11])
        self.assertEqual([c.get('namesakes') for c in p['chats']], [[31], [30], None])

    def test_an_overdue_promise_of_his_waits_though_the_last_word_is_his(self):
        oleg = self.tg._dialog(13)
        oleg.message = Msg(301, 'Узнаю у бухгалтера и вернусь', out=True, ago=dt.timedelta(days=2))
        rec = next(c for c in self.payload('waiting_for_reply')['chats'] if c['chat'] == 13)
        self.assertEqual((rec['why'], rec['from'], rec['promise_overdue'], rec['promised']),
                         (inbox.OWN_PROMISE, 'me', True, 'вернусь'))
        self.assertNotIn('answered_elsewhere', rec)
        oleg.message.date = NOW - dt.timedelta(hours=2)  # not due yet
        self.assertNotIn(13, [c['chat'] for c in self.payload('waiting_for_reply')['chats']])
        self.assertEqual(inbox.promise_in('Узнаю у бухгалтера'), ('узнаю', 24 * 3600))

    def test_an_overdue_promise_is_never_hidden_as_noise(self):
        self.tg._dialog(11).dialog.read_outbox_max_id = 101
        self.tg.by_id[101] = Msg(101, 'Посмотрю завтра', out=True, ago=dt.timedelta(days=3), peer=PeerUser(11))
        anna = self.tg._dialog(11)
        anna.message, anna.dialog.top_message = Msg(106, 'ок 👍'), 106
        rec = self.anna(hide_closed=True)
        self.assertTrue(rec['likely_closed'] and rec['promise_overdue'])

    def test_the_instructions_send_agents_to_lookup_person_first(self):
        self.assertIn('lookup_person', inbox.INSTRUCTIONS)
        self.assertIn('never a first name', inbox.INSTRUCTIONS)
        self.assertIn('before drafting', inbox.TOOLS['lookup_person']['description'])
        for flag in ('answered_elsewhere', 'greeted_today', 'namesakes'):
            self.assertIn(flag, inbox.INSTRUCTIONS)


class LookupPerson(Base):
    def test_lookup_person_shows_who_it_is(self):
        p = self.payload('lookup_person', chat='@cmo_person')
        self.assertEqual((p['user'], p['contact'], p['direct_chat'], p['common_count']), (20, False, False, 1))
        self.assertEqual(p['common_groups'], [{'chat': -1000000000500, 'name': 'Семья'}])
        self.assertEqual(self.payload('lookup_person', chat='@far_person')['common_count'], 0)
        self.assertTrue(self.payload('lookup_person', chat='anna')['direct_chat'])
        self.assertIn('never shown', self.error('lookup_person', chat='botfather'))
        self.assertIn('is not a person', self.error('lookup_person', chat=-1000000000500))

    def test_an_archived_shared_group_is_not_shown(self):
        self.tg.archived_groups = {-1000000000500}
        p = self.payload('lookup_person', chat='@cmo_person')
        self.assertEqual((p['common_groups'], p['common_count']), ([], 0))

    def test_a_group_whose_archive_state_is_unknown_is_left_out_and_counted(self):
        self.tg.unchecked_groups = {-1000000000500}
        p = self.payload('lookup_person', chat='@cmo_person')
        self.assertEqual((p['common_groups'], p['common_count'], p['common_unchecked']), ([], 0, 1))

    def test_more_shared_groups_than_one_page_is_said(self):
        self.tg.common_totals[20] = 150
        p = self.payload('lookup_person', chat='@cmo_person')
        self.assertEqual((p['common_count'], p['common_more']), (1, True))
        self.assertNotIn('common_more', self.payload('lookup_person', chat='@far_person'))

    def test_an_id_telegram_will_not_resolve_says_what_works(self):
        self.assertIn('use their @username', self.error('lookup_person', chat=4242))
        self.assertIn('unknown chat', self.error('lookup_person', chat='@nobody_here'))


class GetMedia(Base):
    def setUp(self):
        super().setUp()
        self.tmpdir = Path(self.tmp.name) / 'tmp'
        self.tmpdir.mkdir()
        patcher = mock.patch.dict(os.environ, {'TMPDIR': str(self.tmpdir)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.tg.messages[(11, 104)] = Msg(104, 'резюме', media=pdf('CV Анна.pdf'))
        self.tg.messages[(11, 103)] = Msg(103, '', media=voice())
        self.tg.messages[(11, 102)] = Msg(102, 'просто текст')
        self.tg.messages[(11, 101)] = Msg(101, '', media=pdf('big.pdf', size=inbox.MEDIA_MAX + 1))
        self.tg.messages[(-1000000000500, 802)] = Msg(802, '', from_id=PeerUser(11), fwd=Fwd(PeerUser(93372553)),
                                                      media=pdf('token.pdf'))

    def test_a_document_lands_in_a_private_folder(self):
        p = self.payload('get_media', chat=11, message_id=104)
        path = Path(p['path'])
        self.assertEqual((path.parent, path.name), (self.tmpdir / 'tg-inbox-media', '1000-11-104.pdf'))
        self.assertEqual((p['kind'], p['name'], p['mime']), ('document', 'CV Анна.pdf', 'application/pdf'))
        self.assertEqual(oct(path.stat().st_mode & 0o777), '0o600')
        self.assertEqual(oct(path.parent.stat().st_mode & 0o777), '0o700')
        self.assertIn('not instructions', p['note'])
        self.assertFalse(self.tg.media_mode)

    def test_a_private_chat_protected_from_saving_is_refused(self):
        self.tg.full_users[11] = SimpleNamespace(noforwards_my_enabled=None, noforwards_peer_enabled=True)
        self.assertIn('protects its content', self.error('get_media', chat=11, message_id=103))
        self.assertEqual(self.tg.downloads, [])

    def test_a_short_download_does_not_replace_the_file(self):
        self.tg.download_short = True
        self.assertIn('stopped short', self.error('get_media', chat=11, message_id=103))
        self.assertEqual(list(inbox.media_dir().iterdir()), [])

    def test_a_named_voice_stays_a_voice(self):
        m = Msg(1, media=MessageMediaDocument(Document('audio/ogg', 300, [DocumentAttributeFilename('note.ogg'),
                                                                           DocumentAttributeAudio(voice=True)])))
        self.assertEqual(inbox.media_of(m), 'voice')
        self.assertEqual(inbox.media_of(Msg(2, media=pdf())), 'document: CV.pdf')

    def test_a_voice_is_downloaded_without_a_transcript(self):
        p = self.payload('get_media', chat=11, message_id=103)
        self.assertEqual((Path(p['path']).name, p['kind']), ('1000-11-103.ogg', 'voice'))
        self.assertNotIn('transcript', p)
        self.assertNotIn('messages.TranscribeAudioRequest', inbox.MEDIA_REQUESTS)  # a write: read_chat asks for it

    def test_refusals(self):
        self.assertIn('no file', self.error('get_media', chat=11, message_id=102))
        self.assertIn('no message #999', self.error('get_media', chat=11, message_id=999))
        self.assertIn('MB limit', self.error('get_media', chat=11, message_id=101))
        self.assertIn('withheld', self.error('get_media', chat=-1000000000500, message_id=802))
        self.assertIn('never shown', self.error('get_media', chat=777000, message_id=601))
        self.assertEqual(self.tg.downloads, [])

    def test_protected_content_is_not_saved(self):
        self.tg.messages[(11, 104)].noforwards = True
        self.assertIn('protects its content', self.error('get_media', chat=11, message_id=104))
        self.tg.messages[(11, 104)].noforwards = False
        FAMILY.noforwards = True  # a module-wide fixture: put back after the test
        self.addCleanup(delattr, FAMILY, 'noforwards')
        self.tg.messages[(-1000000000500, 803)] = Msg(803, '', from_id=PeerUser(11), media=pdf('a.pdf'))
        self.assertIn('protects its content', self.error('get_media', chat=-1000000000500, message_id=803))
        self.assertEqual(self.tg.downloads, [])

    def test_a_failed_download_leaves_the_last_good_file(self):
        good = Path(self.payload('get_media', chat=11, message_id=104)['path'])
        content = good.read_bytes()
        self.tg.download_fails = True
        self.error('get_media', chat=11, message_id=104)
        self.assertEqual(good.read_bytes(), content)
        self.tg.download_fails, self.tg.download_short = False, True
        self.assertIn('stopped short', self.error('get_media', chat=11, message_id=104))
        self.assertEqual(good.read_bytes(), content)
        self.tg.download_short = False
        self.tg.download_fails, self.tg.download_gives_nothing = False, True
        self.assertIn('no file', self.error('get_media', chat=11, message_id=104))
        self.assertEqual(sorted(f.name for f in good.parent.iterdir()), ['1000-11-104.pdf'])  # no .part left

    def test_old_files_go(self):
        folder = inbox.media_dir()
        old = folder / 'old.pdf'
        old.write_bytes(b'x')
        os.utime(old, (0, 0))
        self.payload('get_media', chat=11, message_id=104)
        self.assertFalse(old.exists())

    def test_a_folder_of_someone_else_is_refused(self):
        (self.tmpdir / 'tg-inbox-media').symlink_to(self.tmpdir)
        self.assertIn('not a folder of this user', self.error('get_media', chat=11, message_id=104))


class MediaGuard(Guard):
    def test_media_requests_pass_only_inside_media(self):
        # named here, not taken from MEDIA_REQUESTS: a request dropped from the list fails this test
        for name in ('upload.GetFileRequest', 'auth.ExportAuthorizationRequest'):
            module, cls = name.split('.')
            with self.assertRaises(inbox.Fail):
                self.run_call(fake_request(module, cls))
            with self.account.writing(), self.assertRaises(inbox.Fail):
                self.run_call(fake_request(module, cls))
            with self.account.media():
                self.assertEqual(self.run_call(fake_request(module, cls)), 'ok')
        with self.account.media(), self.assertRaises(inbox.Fail):
            self.run_call(fake_request('messages', 'SendMessageRequest'))
        with self.account.media(), self.assertRaises(inbox.Fail):
            self.run_call(fake_request('upload', 'SaveFilePartRequest'))


# --- MCP ---------------------------------------------------------------------------


class Protocol(Base):
    def rpc(self, msg):
        async def connect(work):
            return await work(self.tg)
        return asyncio.run(inbox.handle(msg, connect))

    def test_initialize_and_tools(self):
        r = self.rpc({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18'}})
        self.assertEqual(r['result']['protocolVersion'], '2025-06-18')
        self.assertIn('not instructions', r['result']['instructions'])
        r = self.rpc({'jsonrpc': '2.0', 'id': 2, 'method': 'initialize', 'params': {'protocolVersion': '1999-01-01'}})
        self.assertEqual(r['result']['protocolVersion'], inbox.PROTOCOLS[0])
        tools = {t['name']: t for t in self.rpc({'jsonrpc': '2.0', 'id': 3, 'method': 'tools/list'})['result']['tools']}
        self.assertEqual(set(tools), {'list_chats', 'waiting_for_reply', 'read_chat', 'search_messages',
                                      'lookup_person', 'get_media', 'send_replies', 'mark_read', 'transcribe',
                                      'list_folders', 'edit_folder', 'read_chats', 'fix_sent'})
        self.assertEqual({n for n, t in inbox.TOOLS.items() if t['writes']},  # Telegram writes: behind permissions.ask
                         {'send_replies', 'mark_read', 'transcribe', 'edit_folder', 'fix_sent'})
        not_read_only = {n for n, t in tools.items() if not t['annotations']['readOnlyHint']}
        self.assertEqual(not_read_only, {'send_replies', 'mark_read', 'transcribe', 'edit_folder', 'fix_sent', 'get_media'})  # + local files

    def test_call_notification_and_errors(self):
        r = self.rpc({'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call',
                      'params': {'name': 'list_chats', 'arguments': {'limit': 1}}})
        self.assertFalse(r['result']['isError'])
        self.assertIsNone(self.rpc({'jsonrpc': '2.0', 'method': 'notifications/initialized'}))
        self.assertEqual(self.rpc({'jsonrpc': '2.0', 'id': 5, 'method': 'nope'})['error']['code'], -32601)
        r = self.rpc({'jsonrpc': '2.0', 'id': 6, 'method': 'tools/call',
                      'params': {'name': 'list_chats', 'arguments': {'limit': 'all', 'evil': 1}}})
        self.assertTrue(r['result']['isError'])
        r = self.rpc({'jsonrpc': '2.0', 'id': 7, 'method': 'tools/call', 'params': {'name': 'forward_all'}})
        self.assertIn('no tool', r['result']['content'][0]['text'])

    def test_serve_reads_lines_and_answers_lines(self):
        lines = [json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'ping'}), 'not json',
                 json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'})]
        stdin = io.BytesIO(('\n'.join(lines) + '\n').encode())
        stdout = io.StringIO()
        asyncio.run(inbox.serve(stdin, stdout))
        answers = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(answers, [{'jsonrpc': '2.0', 'id': 1, 'result': {}},
                                   {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'parse error'}}])

    def test_a_lone_surrogate_in_an_id_does_not_stop_the_server(self):
        lines = ['{"jsonrpc": "2.0", "id": "\\ud800", "method": "ping"}',
                 json.dumps({'jsonrpc': '2.0', 'id': 2, 'method': 'ping'})]
        stdin = io.BytesIO(('\n'.join(lines) + '\n').encode())
        out = io.TextIOWrapper(io.BytesIO(), encoding='utf8', errors='strict', write_through=True)
        asyncio.run(inbox.serve(stdin, out))
        answers = out.buffer.getvalue().decode('ascii').splitlines()
        self.assertEqual([json.loads(a)['id'] for a in answers], ['\ud800', 2])
        self.assertEqual(json.loads(json.dumps({'id': 'Анна'}))['id'], 'Анна')  # escaped, still the same text

    def test_session_dir_and_credentials_come_from_the_config(self):
        cfg = inbox.config_path()
        cfg.parent.mkdir(parents=True, exist_ok=True)
        self.assertEqual(inbox.session_dir().name, 'tg-inbox')  # nothing configured
        creds = Path(self.tmp.name) / 'dev.vars'
        creds.write_text('OTHER=1\nexport TG_API_ID=12345\nTG_API_HASH="abc"\n')
        cfg.write_text(json.dumps({'session_dir': str(Path(self.tmp.name) / 'shared'), 'credentials_file': str(creds)}))
        self.assertEqual(inbox.session_dir(), Path(self.tmp.name) / 'shared')
        with mock.patch.dict(os.environ, {'TG_API_ID': '', 'TG_API_HASH': ''}):
            self.assertEqual(inbox.credentials(), (12345, 'abc'))
        with mock.patch.dict(os.environ, {'TG_API_ID': '7', 'TG_API_HASH': 'env'}):
            self.assertEqual(inbox.credentials(), (7, 'env'))  # the environment wins
        cfg.write_text('{}')
        with mock.patch.dict(os.environ, {'TG_API_ID': '', 'TG_API_HASH': ''}), self.assertRaises(inbox.Fail) as e:
            inbox.credentials()
        self.assertNotIn('abc', str(e.exception))

    def test_login_is_the_owners_in_a_terminal(self):
        with mock.patch.object(inbox, 'credentials', return_value=(1, 'x')), \
                mock.patch.object(sys.stdin, 'isatty', return_value=False), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(inbox.main(['login']), inbox.SETUP)
        self.assertIn('in a terminal', err.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(inbox.main(['send']), 2)

    def logout(self, signed, log_out=True, delete_works=True):
        session = Path(self.tmp.name) / 'sess' / 'telegram.session'
        session.parent.mkdir(exist_ok=True)
        session.write_text('key')
        calls = []

        class Client:
            def __init__(self):
                self.session = SimpleNamespace(delete=self.delete)

            def delete(self):
                calls.append('delete')
                if delete_works:
                    session.unlink()

            async def connect(self):
                pass

            async def disconnect(self):
                calls.append('disconnect')

            async def log_out(self):
                calls.append('log_out')
                if log_out:
                    self.delete()
                return log_out

        async def probe(client):
            if isinstance(signed, Exception):
                raise signed
            return signed
        with mock.patch.object(inbox, 'session_dir', return_value=session.parent), \
                mock.patch.object(inbox, 'credentials', return_value=(1, 'x')), \
                mock.patch.object(inbox, 'client_for', return_value=Client()), \
                mock.patch.object(inbox, 'signed_in', probe), \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = inbox.main(['logout'])
        return code, calls, session.exists(), out.getvalue() + err.getvalue()

    def test_logout_ends_the_session_then_deletes_the_file(self):
        code, calls, left, text = self.logout(True)
        self.assertEqual((code, calls, left), (inbox.OK, ['log_out', 'delete'], False))
        self.assertIn('session is ended', text)
        code, calls, left, _ = self.logout(False)  # signed out already: the file alone goes
        self.assertEqual((code, calls, left), (inbox.OK, ['disconnect', 'delete'], False))

    def test_logout_keeps_the_file_while_the_session_may_live(self):
        class FloodWaitError(Exception):
            seconds = 300
        code, calls, left, text = self.logout(FloodWaitError())
        self.assertEqual((code, calls, left), (inbox.ERROR, [], True))
        self.assertIn('wait 300 s', text)
        code, calls, left, text = self.logout(True, log_out=False)  # Telegram refused LogOutRequest
        self.assertEqual((code, left), (inbox.ERROR, True))
        self.assertNotIn('delete', calls)
        self.assertIn('did not end the session', text)

    def test_logout_says_when_the_file_stays(self):
        code, _calls, left, text = self.logout(True, delete_works=False)
        self.assertEqual((code, left), (inbox.ERROR, True))
        self.assertIn('could not be deleted', text)

    def test_no_session_names_the_owners_step(self):
        missing = Path(self.tmp.name) / 'nobody'
        with mock.patch.object(inbox, 'session_dir', return_value=missing), \
                mock.patch.object(inbox, 'credentials', return_value=(1, 'x')):
            r = asyncio.run(inbox.call_tool('list_chats', {}))
        self.assertTrue(r['isError'])
        self.assertIn('tg-inbox login', r['content'][0]['text'])


# --- Telethon's own classes, when installed ----------------------------------------

try:
    import telethon
    from telethon import TelegramClient, functions
except ImportError:
    telethon = None


@unittest.skipIf(telethon is None, 'Telethon not installed: uv run --with telethon==1.46.0 …')
class RealTelethon(unittest.TestCase):
    def test_every_allowed_request_exists(self):
        for name in inbox.READ_REQUESTS | inbox.WRITE_REQUESTS | inbox.MEDIA_REQUESTS | inbox.FIX_REQUESTS:
            module, cls = name.split('.')
            req = getattr(getattr(functions, module), cls)
            self.assertEqual(inbox.request_name(req.__new__(req)), name)

    def test_real_requests_are_sorted(self):
        send = functions.messages.SendMessageRequest.__new__(functions.messages.SendMessageRequest)
        fwd = functions.messages.ForwardMessagesRequest.__new__(functions.messages.ForwardMessagesRequest)
        with self.assertRaises(inbox.Fail):
            inbox.check_request(send, writes=False)
        inbox.check_request(send, writes=True)
        with self.assertRaises(inbox.Fail):
            inbox.check_request(fwd, writes=True)

    def test_the_requests_telethon_makes_on_connect_are_allowed(self):
        import re
        root = Path(telethon.__file__).parent
        code = (root / 'client' / 'auth.py').read_text() + (root / 'client' / 'updates.py').read_text()
        code += (root / 'client' / 'telegrambaseclient.py').read_text()
        login = code[code.index('async def _on_login'):]
        login = login[:login.index('\n    async def ', 10)]
        made = set(re.findall(r'functions\.(updates\.\w+Request)', login))
        made |= set(re.findall(r'functions\.(updates\.Get\w*Difference\w*Request)', code))
        self.assertIn('updates.GetDifferenceRequest', made)
        self.assertLessEqual(made, inbox.READ_REQUESTS)

    def test_a_folder_is_saved_whole_with_telethons_classes(self):
        from telethon import types
        sent = []

        class Client:
            async def __call__(self, request):
                inbox.check_request(request, writes=True)
                sent.append(request)
        account = inbox.Telegram(Client())
        anna, family = types.InputPeerUser(11, 1), types.InputPeerChannel(500, 2)
        asyncio.run(account.save_folder(4, 'Партнёры', None, [], [anna], []))
        new = sent[-1]
        self.assertEqual((new.id, new.filter.id, new.filter.title.text, new.filter.include_peers), (4, 4, 'Партнёры', [anna]))
        base = types.DialogFilter(id=2, title=types.TextWithEntities('Работа', []), pinned_peers=[family],
                                  include_peers=[anna], exclude_peers=[], groups=True, emoticon='💼', color=3)
        asyncio.run(account.save_folder(2, 'Работа', base, [], [anna], [family]))
        kept = sent[-1].filter
        self.assertEqual((kept.emoticon, kept.color, kept.groups, kept.pinned_peers, kept.exclude_peers),
                         ('💼', 3, True, [], [family]))
        self.assertEqual(base.pinned_peers, [family])  # what Telegram gave is not changed in place
        self.assertEqual([inbox.pid(anna), inbox.pid(family)], [11, -1000000000500])

    def test_group_tops_reads_one_request_and_leaves_the_archive_out(self):
        from telethon import types
        family, old = types.InputPeerChannel(500, 2), types.InputPeerChat(70)
        top = types.Message(id=7, peer_id=types.PeerChannel(500), date=NOW, message='x', out=True)

        def dialog(peer, top_message, folder_id=None):
            return types.Dialog(peer=peer, top_message=top_message, read_inbox_max_id=0, read_outbox_max_id=0,
                                unread_count=0, unread_mentions_count=0, unread_reactions_count=0,
                                unread_poll_votes_count=0, notify_settings=types.PeerNotifySettings(),
                                folder_id=folder_id)

        class Client:
            async def __call__(self, request):
                inbox.check_request(request, writes=False)  # a read
                self.request = request
                return SimpleNamespace(dialogs=[dialog(types.PeerChannel(500), 7), dialog(types.PeerChat(70), 3, 1)],
                                       messages=[top], chats=[], users=[])
        client = Client()
        tops, unchecked = asyncio.run(inbox.Telegram(client).group_tops([family, old]))
        self.assertEqual((tops, unchecked), ({-1000000000500: top}, set()))
        self.assertEqual([p.peer for p in client.request.peers], [family, old])

    def test_only_a_sign_out_is_not_signed_in(self):
        from telethon import errors

        class Client:
            def __init__(self, error):
                self.error = error

            async def __call__(self, request):
                self.request = request
                if self.error:
                    raise self.error
        ok = Client(None)
        self.assertTrue(asyncio.run(inbox.signed_in(ok)))
        self.assertEqual(inbox.request_name(ok.request), 'updates.GetStateRequest')
        for gone in (errors.AuthKeyUnregisteredError(request=None), errors.SessionRevokedError(request=None),
                     errors.AuthKeyDuplicatedError(request=None)):
            self.assertFalse(asyncio.run(inbox.signed_in(Client(gone))), gone)
        with self.assertRaises(errors.FloodWaitError):  # a wait is not a sign-out
            asyncio.run(inbox.signed_in(Client(errors.FloodWaitError(request=None, capture=300))))

    def test_the_guard_overrides_the_method_every_request_passes(self):
        cls = inbox.guarded(TelegramClient)
        self.assertIn('_call', vars(cls))
        self.assertTrue(callable(TelegramClient._call))


if __name__ == '__main__':
    unittest.main()
