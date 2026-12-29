# Khaliha roadmap

Khaliha is an Arabic-first double-entry accounting system with a Telegram bot
front end. This document is the entry point for engineers and agents: read it
before opening source files.

## 1. Architecture

```mermaid
flowchart LR
    U[Telegram user] -->|update| TG[Telegram Bot API]
    TG -->|webhook + secret token| W[Cloudflare Worker<br/>src/index.js]
    W -->|intent| AI[Cloudflare Workers AI<br/>env.AI]
    W -->|repository_dispatch| GH[GitHub Actions<br/>telegram-agent.yml]
    GH -->|telegram/&lt;id&gt;-&lt;slug&gt; branch| PR[Pull request]
    PR -->|review + gates| MAIN[main]
    W -->|prepared statements| D1[(Cloudflare D1)]
    D1 -->|posted entries| SYNC[n8n sync]
    SYNC --> NEON[(Neon PostgreSQL)]
    SYNC -->|reports| TG
    AG[agent.py] -->|DeepSeek summary| DS[DeepSeek API]
    AG --> PR
```

## 2. Components

| Component | Responsibility | Code |
| --- | --- | --- |
| Cloudflare Worker | Telegram webhook, secret validation, intent classification, GitHub dispatch, journal validation | `src/index.js`, `wrangler.toml` |
| Ledger core | Minor-unit money, double-entry balance, reversals | `src/ledger.js` |
| Telegram agent | Turns a change request into a branch, gates, commit, push, pull request | `agent.py` |
| CI/CD | Branch guard, validation gates, PR gates | `.github/workflows/telegram-agent.yml` |
| D1 | Operational store: accounts, journal entries, lines, bot sessions | `env.DB` |
| Neon PostgreSQL | Reporting replica and long-horizon analytics | n8n sync job |
| n8n | Nightly Neon sync, close reminders, Telegram notifications | `n8n/*.json` |
| Workers AI | In-edge Arabic classification and text cleanup | `env.AI.run(...)` |
| DeepSeek | PR summaries and change descriptions | `agent.py` |

## 3. Request lifecycle

1. A user sends a message to the bot.
2. The Worker verifies `X-Telegram-Bot-Api-Secret-Token`, normalizes the update
   and classifies the intent with `env.AI` (deterministic fallback: `general`).
3. The Worker dispatches `telegram_update` to GitHub with the text, chat id and
   intent. It never writes to `main` and never holds a repository token with
   write access beyond dispatch.
4. GitHub Actions runs the branch guard and the validation job.
5. `agent.py` creates `telegram/<update-id>-<slug>`, writes the request note,
   runs the gates, commits, pushes the branch and opens a pull request against
   `main`. DeepSeek drafts the summary; a template is used when unavailable.
6. The pull request runs `PR gates` (description sections, credential scan,
   protected-file notice). A maintainer reviews and merges.
7. Merging to `main` deploys the Worker through Cloudflare Workers Builds
   (configured in the Cloudflare dashboard, not in this repository).

## 4. Data and accounting invariants

- Money is stored as integer minor units. Floats are rejected at the boundary.
- Every journal entry has at least two lines and `sum(debits) == sum(credits)`.
- Posted records are immutable. Corrections use reversal entries
  (`reversalOf()`), never `DELETE` or `UPDATE` of amounts.
- Each entry carries `entry_date`, `memo`, `source` (`telegram`, `n8n`, `api`)
  and `created_by`.
- D1 is the source of truth for writes; Neon is derived and rebuildable.

## 5. Environments and secrets

| Environment | Worker | Database | Notes |
| --- | --- | --- | --- |
| Local | `wrangler dev` | local D1 | `.dev.vars` from `.dev.vars.example` |
| Staging | `khaliha-staging` | staging D1 + Neon branch | synthetic data only |
| Production | `khaliha` | production D1 + Neon | real books |

Secrets live in `wrangler secret put` and GitHub Actions secrets:
`TELEGRAM_WEBHOOK_SECRET`, `GITHUB_DISPATCH_TOKEN`, `INTERNAL_API_TOKEN`,
`DEEPSEEK_API_KEY`, `NEON_DATABASE_URL`, and optionally `TELEGRAM_BOT_TOKEN`
(a GitHub App or fine-grained PAT with contents and pull request write). Events
caused by the default `GITHUB_TOKEN` do not start workflows, so set
`TELEGRAM_BOT_TOKEN` to have PR gates run automatically on bot pull requests.
No secret is ever committed.

## 6. Delivery workflow

- `main` is protected: no direct pushes, no force pushes.
- Branches: `telegram/<update-id>-<slug>` (bot), `openhands/<topic>`,
  `feat/<topic>`, `fix/<topic>`.
- Required checks: `Branch guard`, `Validate` (syntax, JSON/YAML, paths, policy,
  ledger tests) and `PR gates`.
- One request equals one branch equals one pull request.
- Rollback: revert the merge commit, then re-run `wrangler deploy`.

## 7. Roadmap

### Done

- [x] Worker webhook with secret validation and Workers AI intent routing.
- [x] Double-entry ledger helpers with reversal support.
- [x] Telegram requests delivered as pull requests with validation gates.
- [x] Seven engineering skills in `docs/skills/` and agent discovery files.

### Next

- [ ] D1 migrations for `accounts`, `journal_entries`, `journal_lines`.
- [ ] Trial balance and income statement endpoints.
- [ ] Nightly D1 to Neon sync workflow in n8n with reconciliation report.
- [ ] Arabic and English report templates.
- [ ] Per-chat authorization allowlist for the bot.

### Later

- [ ] Multi-currency with explicit FX entries.
- [ ] VAT / Zakat reporting pack.
- [ ] Bank statement import with matching suggestions.
- [ ] Read-only accountant role in the bot.

## 8. Operating notes

- Worker health: `GET /health` returns `{"ok": true}`.
- Journal validation: `POST /journal/validate` with `X-Internal-Token`.
- Validation locally: `python scripts/validate_repo.py`,
  `node --test tests/*.test.mjs` and
  `python -m unittest discover -s tests -t . -p "test_*.py"`.
- If a Telegram request produces no file changes, `agent.py` exits successfully
  without opening a pull request.
