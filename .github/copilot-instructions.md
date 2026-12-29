# GitHub Copilot instructions — Khaliha

Khaliha is an Arabic-first double-entry accounting system with a Telegram bot,
running on Cloudflare Workers (D1), Neon PostgreSQL, n8n, DeepSeek and
Cloudflare Workers AI.

## Read first

1. `ROADMAP.md` — architecture, data flow, and delivery workflow.
2. `.openhands/microagents/repo.md` — permanent repository rules.
3. Only then open source files. Do not scan the whole tree to get oriented.

## Engineering skills

Seven skills live in `docs/skills/`. Read the matching skill before changing the
area it covers:

| Area | Skill | Read it when |
| --- | --- | --- |
| Journal entries, money, reversals | [docs/skills/accounting-rules.md](../docs/skills/accounting-rules.md) | Any change to `src/ledger.js`, journal writes, or reports |
| Telegram webhook and agent bridge | [docs/skills/telegram-bot.md](../docs/skills/telegram-bot.md) | Changes to `src/index.js` webhook code, `agent.py`, or `telegram-agent.yml` |
| Worker runtime and bindings | [docs/skills/cloudflare-workers.md](../docs/skills/cloudflare-workers.md) | Any change under `src/` or `wrangler.toml` |
| D1 schema and queries | [docs/skills/d1-database.md](../docs/skills/d1-database.md) | New tables, migrations, or SQL |
| Neon PostgreSQL reporting | [docs/skills/neon-postgres.md](../docs/skills/neon-postgres.md) | Reporting, sync jobs, analytics SQL |
| n8n automations | [docs/skills/n8n-workflows.md](../docs/skills/n8n-workflows.md) | Workflow exports, scheduled jobs |
| DeepSeek / Workers AI | [docs/skills/ai-integrations.md](../docs/skills/ai-integrations.md) | Prompts, model calls, AI-driven routing |

## Hard rules

- Never push to `main`. All changes arrive through a pull request; Telegram
  requests use a `telegram/<id>-<slug>` branch.
- Never commit credentials. Read secrets from environment variables or Worker
  bindings only.
- Debits must equal credits. Never delete financial records; post a reversal.
- Run `python scripts/validate_repo.py` and `node --test tests/*.test.mjs` before
  proposing a change.
