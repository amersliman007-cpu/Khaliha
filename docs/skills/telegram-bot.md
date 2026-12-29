---
name: telegram-bot
description: Rules for the Telegram webhook, update handling, and the agent bridge.
applies_to:
  - src/index.js
  - agent.py
  - .github/workflows/telegram-agent.yml
---

# Telegram bot

The bot is a thin front end. It must never hold database write logic; it forwards
a normalized request to GitHub Actions, which proposes the change as a pull
request.

## Webhook rules

1. Verify `X-Telegram-Bot-Api-Secret-Token` against `env.TELEGRAM_WEBHOOK_SECRET`
   before parsing the body.
2. Ignore updates without text and updates sent by bots.
3. Truncate user text (2000 chars) before dispatching; never trust it as shell
   input, file path, or SQL.
4. Answer Telegram quickly (`200 OK`) and do the slow work asynchronously.

## Change-request rules

1. Telegram-initiated changes reach the repository only through a branch and a
   pull request. Direct pushes to `main` are forbidden.
2. One request equals one branch equals one pull request, named
   `telegram/<update_id>-<slug>`.
3. Pass user text to scripts through environment variables, never through
   `${{ }}` interpolation inside `run:` blocks.
4. Report the pull request URL back to the chat.
