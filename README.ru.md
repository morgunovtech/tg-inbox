# tg-inbox

**Zero Inbox в Telegram: Claude проходит по вашим чатам, показывает, кто ждёт ответа и какие обещания, похоже, просрочены, готовит ответы и подсказывает, что убрать в архив, заглушить или покинуть.** Работает на вашем компьютере через [Claude Code](https://claude.com/claude-code). Каждое сообщение и изменение ждёт вашего согласия; единственное исключение, выключенное по умолчанию, — скрытие новых историй по расписанию.

[![CI](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml/badge.svg)](https://github.com/morgunovtech/tg-inbox/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Это для руководителей, у которых работа идёт в Telegram и которым нельзя пропустить важное сообщение. In English: [README.md](README.md).

<img src="docs/images/triage.ru.png" width="720" alt="Нарисованный пример с выдуманными людьми: пронумерованный список от Claude (где нужно решение, где ответ, что обещано, что похоже на шум), ответ «2 да, 3 да, 5 да» и подтверждение перед отправкой.">

*Нарисованный пример: люди, чаты и сообщения выдуманы, а настоящее окно Claude Code выглядит иначе.*

## Как выглядит утро

Вы спрашиваете: «Кому мне нужно ответить в Telegram?» Claude возвращает один пронумерованный список, срочное сверху: что можете решить только вы, где нужен ответ, что обещали вы, что должны вам и что похоже на шум. Вы отвечаете по номерам: «2 да, 3 да». Claude Code просит подтвердить, и ответы уходят.

## Что вы получаете

- **Видно, кто ждёт.** Чаты, где последнее слово не за вами, в том числе открытые и забытые, и группы с упоминанием, которое вы ещё не открыли.
- **Обещания на виду.** Ваши просроченные и то, что обещали вам. Если хотите, напоминание придёт в «Избранное».
- **Ответы готовятся по самой переписке.** Claude заметит, что вы уже ответили этому человеку в общей группе, что сегодня уже здоровались или что у вас два знакомых с одним именем. Перед черновиком он просмотрит переписку за последние 12 месяцев: что обещала каждая сторона, какие файлы присылали, какие вопросы, похоже, остались без ответа.
- **Последнее слово за вами.** Ответ может ждать в поле ввода чата, чтобы вы закончили его сами, а отложенный можно изменить или отменить.
- **Меньше шума.** Claude пройдёт по всем чатам, включая архив и каналы, и предложит, что убрать в архив, заглушить, покинуть или собрать в папку.
- **Чтение незаметно.** Чтение ничего не отмечает прочитанным, поэтому отправитель не видит, что сообщение прочитали. Одобренный ответ или реакция отмечает чат прочитанным сразу, даже если текст отложен на потом; если хотите к нему вернуться, попросите оставить чат непрочитанным.

## Что остаётся под вашим контролем

**Каждое изменение подтверждаете вы.** Claude показывает точный текст или список чатов, а потом Claude Code спрашивает ещё раз. Второй вопрос появляется благодаря правилам из шага 4 установки, поэтому не пропускайте их: сам tg-inbox не отличит ваше «да» от решения Claude. Чтобы отправка была невозможна совсем, начните с [режима чтения](docs/CONFIG.md#read-only). Есть одно исключение, выключенное, пока вы сами его не включите: [скрытие новых историй по расписанию](docs/CONFIG.md#hiding-stories-by-itself), без вопроса каждый раз.

**Кое-что он не может вообще.** Пересылать сообщения, загружать файлы, удалять чаты и менять настройки аккаунта. Выход из чата отменить нельзя, поэтому каждый такой чат вам сначала назовут.

**Всё, что Claude читает, уходит модели**, на которой работает ваш Claude Code, на условиях вашего провайдера: названия чатов, последние сообщения и текст открытых чатов. Сам tg-inbox связывается только с Telegram. Коды входа в Telegram не показываются никогда. Чтобы закрыть чат или папку от Claude, укажите их в [настройках](docs/CONFIG.md#keys); архив чат не прячет.

**Что можно упустить.** Разбор охватывает 500 самых новых чатов и последние 14 дней, если вы не попросите больше дней. Ваше просроченное обещание найдётся за 60 дней только в личном чате, где оно осталось последним сообщением. В архив Claude смотрит, когда вы попросите. Обещания узнаются по обычным русским и английским фразам, поэтому необычная может проскочить; вопрос без ответа — тоже. Сказанное в голосовых сообщениях в этот просмотр не входит. Поиск возвращает не больше 50 сообщений. Если список чатов или результат поиска неполный, tg-inbox об этом говорит.

Подробнее (на английском): [как устроены ограничения](docs/SAFETY.md), [модель угроз и как сообщить об уязвимости](SECURITY.md).

## Что понадобится

- Компьютер с macOS или Linux и терминалом, Python 3.12 или новее и [uv](https://docs.astral.sh/uv/).
- [Claude Code](https://claude.com/claude-code).
- Аккаунт Telegram и своё API-приложение (шаг 1).

tg-inbox бесплатный. Claude Code — отдельный продукт, и эта работа расходует ваш лимит или баланс в нём. Telegram Premium нужен только для расшифровки голосовых.

## Установка

Скачайте код. Claude Code будет запускать его из этой папки, поэтому потом её не переносите:

```bash
git clone https://github.com/morgunovtech/tg-inbox.git ~/tg-inbox
cd ~/tg-inbox
mkdir -p ~/.config/tg-inbox
```

1. Создайте приложение на <https://my.telegram.org/apps>. Впишите два его значения в файл `~/.config/tg-inbox/telegram.env` и никогда не отправляйте их в чат с Claude:
   ```
   TG_API_ID=…
   TG_API_HASH=…
   ```
   Закройте файл от других пользователей: `chmod 600 ~/.config/tg-inbox/telegram.env`.
2. Создайте `~/.config/tg-inbox/config.json` (если задана `XDG_CONFIG_HOME` — `$XDG_CONFIG_HOME/tg-inbox/config.json`: тогда tg-inbox читает только его). Чтобы закрыть чаты от Claude, сложите их в одну папку Telegram и впишите её название в `exclude_folders` точно как в Telegram; если скрывать нечего, оставьте список пустым:
   ```json
   {"credentials_file": "~/.config/tg-inbox/telegram.env", "exclude_folders": []}
   ```
3. Войдите в аккаунт. Вы сами вводите номер телефона, код входа и облачный пароль, если он есть:
   ```bash
   bin/tg-inbox login
   ```
4. Подключите tg-inbox к Claude Code:
   ```bash
   claude mcp add --scope user tg-inbox -- "$PWD/bin/tg-inbox"
   ```
   Затем сделайте так, чтобы Claude Code спрашивал перед каждым изменением. Добавьте это в `~/.claude/settings.json`, сохранив то, что там уже есть:
   ```json
   {"permissions": {"ask": ["mcp__tg-inbox__send_replies", "mcp__tg-inbox__fix_sent", "mcp__tg-inbox__mark_read", "mcp__tg-inbox__mark_unread", "mcp__tg-inbox__transcribe", "mcp__tg-inbox__edit_folder", "mcp__tg-inbox__archive_chats", "mcp__tg-inbox__mute_chats", "mcp__tg-inbox__leave_chats", "mcp__tg-inbox__rename_contacts", "mcp__tg-inbox__hide_stories", "mcp__tg-inbox__delete_saved", "mcp__tg-inbox__save_drafts"]}}
   ```
5. Проверьте установку. Команда работает без сети и называет, чего не хватает. Не проверяет она только подключение к Claude Code, его показывает `claude mcp list`.
   ```bash
   bin/tg-inbox doctor
   ```
6. Установите помощника для разбора и запустите его. У него есть только инструменты Telegram: ни терминала, ни файлов, ни интернета.
   ```bash
   mkdir -p ~/.claude/agents && cp agents/tg-triage.md ~/.claude/agents/
   claude --agent tg-triage
   ```
   Спросите: «Кому мне нужно ответить в Telegram?» Язык может быть любым. Перед первым изменением убедитесь, что Claude Code действительно спрашивает ([почему](docs/CONFIG.md#a-session-that-can-do-nothing-but-telegram)).

## Как это устроено

tg-inbox — это MCP-сервер: один файл на Python, работает на [Telethon](https://github.com/LonamiWebs/Telethon). Документы ниже на английском.

- [Инструменты](docs/TOOLS.md) и что каждый меняет в Telegram.
- [Настройки](docs/CONFIG.md): все ключи, режим чтения, [«Избранное»](docs/CONFIG.md#saved-messages) (закрыто, пока вы его не откроете), [автоматическое скрытие историй](docs/CONFIG.md#hiding-stories-by-itself), другие MCP-клиенты.
- [История изменений](CHANGELOG.md).

### Проверки

Те же, что в CI; тесты не обращаются к сети:

```bash
uvx ruff check bin/tg-inbox tests
uv run --isolated --no-project --python 3.12 python3 -I -B tests/test_tg_inbox.py   # без Telethon: только заглушки
uv run --no-project --python 3.12 --with telethon==1.46.0 --with morgunov-botkit==0.4.0 python3 -B tests/test_tg_inbox.py
```

## Что появляется вне репозитория

| Что | Где | Как убрать |
|---|---|---|
| Сессия Telegram «tg-inbox» | Telegram → Настройки → Устройства; файл `telegram.session` в `session_dir` | `bin/tg-inbox logout` |
| API-приложение | my.telegram.org/apps | удалить приложение там |
| Подключение MCP | `~/.claude.json` | `claude mcp remove --scope user tg-inbox` |
| Тринадцать правил `permissions.ask` | `~/.claude/settings.json` или `$CLAUDE_CONFIG_DIR/settings.json`, если переменная задана | убрать тринадцать строк из списка `permissions.ask`, сохранив правильный JSON (без запятой в конце) |
| Правило `permissions.allow` для `hide_stories`, если вы его добавили | тот же файл | убрать `mcp__tg-inbox__hide_stories` из списка `permissions.allow` |
| Агент `tg-triage`, если вы его скопировали | `~/.claude/agents/tg-triage.md` | удалить файл |
| Расписание `hide-stories`, если вы его включали | `~/Library/LaunchAgents/tech.morgunov.tg-inbox-stories.plist`, журнал `~/Library/Logs/tg-inbox-stories.log` | `bin/tg-inbox hide-stories off` (до `logout` и до удаления папки проекта), затем удалите журнал |
| Расписание `queue`, если вы его включали | `~/Library/LaunchAgents/tech.morgunov.tg-inbox-queue.plist`, журнал `~/Library/Logs/tg-inbox-queue.log`, списки `~/.local/state/tg-inbox/queue.json` | `bin/tg-inbox queue off` (до `logout` и до удаления папки с кодом), затем удалите журнал |
| Ключи API | файл, указанный в `credentials_file` | посмотреть путь до удаления настроек; удалить файл, если им не пользуется другая программа |
| Настройки | `$XDG_CONFIG_HOME/tg-inbox/` (по умолчанию `~/.config/tg-inbox/`) | удалить папку |
| Журнал и сессия | `$XDG_STATE_HOME/tg-inbox/` (по умолчанию `~/.local/state/tg-inbox/`) и `session_dir`, если он задан в настройках | удалить папку; в общем `session_dir` — только `telegram.session` |
| Скачанные файлы | `tg-inbox-media` в `$TMPDIR`, а если переменная не задана — там, куда указывает `python3 -c 'import tempfile; print(tempfile.gettempdir())'` | удалить папку |
| SonarQube Cloud: проект `morgunovtech_tg-inbox2` (автоматический анализ, токена здесь нет) и его приложение GitHub на этом репозитории | sonarcloud.io; GitHub → Settings → Applications | удалить проект на sonarcloud.io, убрать репозиторий из установки приложения |

## Полное удаление

Если включено расписание `hide-stories` или `queue`, сначала выполните `bin/tg-inbox hide-stories off` и `bin/tg-inbox queue off`; задание cron или таймер systemd, если вы настроили их сами, уберите там, где настраивали. Потом пройдите по таблице выше, начав с `logout`, и удалите папку с кодом.

## Лицензия

[MIT](LICENSE)
