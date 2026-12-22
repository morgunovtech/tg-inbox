# AGENTS.md

Rules for coding agents working in this repository. CLAUDE.md says the same in more detail.

- Every change goes through a branch and a PR. Close what will not be merged.
- No twins: when rewriting or porting code, delete the old version in the same PR.
- Never commit secrets: no Telegram session files, API hashes or phone numbers.
- The server reads a real person's Telegram: never print message texts or names in logs, tests or the journal; tests use invented names; every new Telegram request is allowlisted as read, media or write, with a test.
- When the project gains a key, server or registration outside the repo, add it to the README table «What it creates outside the repo» (README.ru.md: «Что появляется вне репозитория»).
