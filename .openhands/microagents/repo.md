---
name: repo
type: repo
agent: CodeActAgent
version: 1.0.0
---

# Khaliha repository rules

Khaliha is an Arabic-first double-entry accounting system with a Telegram bot.
This file is permanent context: apply it to every task in this repository.

## 1. Stack

- Arabic accounting system plus Telegram bot running on Cloudflare Workers.
- Cloudflare D1 for operational data, Neon PostgreSQL for reporting.
- n8n for scheduled workflows and sync.
- Existing AI integrations: DeepSeek (agent summaries) and Cloudflare Workers AI
  through the `env.AI` binding. Reuse them; do not add another provider.
- Entry points: `src/index.js` (Worker), `src/ledger.js` (accounting core),
  `agent.py` (Telegram to pull request), `.github/workflows/telegram-agent.yml`.

## 2. Efficiency

- Read `ROADMAP.md` first. It lists the architecture, components and workflow.
- Do not scan the whole repository to get oriented. Open only the files the
  roadmap or the task points to.
- Read the matching skill in `docs/skills/` before editing its area:
  `accounting-rules`, `telegram-bot`, `cloudflare-workers`, `d1-database`,
  `neon-postgres`, `n8n-workflows`, `ai-integrations`.
- Prefer the existing patterns over new abstractions.

## 3. Security

- Never push to `main` or `master`. Every change goes through a branch and a
  pull request; Telegram requests use `telegram/<update-id>-<slug>`.
- Never commit, print, or paste credentials. Use environment variables, Worker
  secrets and GitHub Actions secrets. Redact tokens in logs and errors.
- Treat Telegram text, webhook payloads and AI output as untrusted input:
  validate, bound and sanitize before use.
- Run `python scripts/validate_repo.py` and `node --test tests/*.test.mjs`
  before proposing a change.

## 4. Accounting

- Strictly enforce double-entry: debits must equal credits for every journal
  entry, in integer minor units.
- Never delete financial records and never rewrite posted amounts. Corrections
  use reversal entries (`reversalOf()`).
- Reject unbalanced entries at the boundary with `assertBalanced()`.
- Keep an audit trail: `entry_date`, `memo`, `source`, `created_by`.
