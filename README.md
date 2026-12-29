# Khaliha — نظام محاسبة عربي + بوت تيليجرام

Arabic-first double-entry accounting system running on Cloudflare Workers, with a
Telegram bot front end, D1 and Neon PostgreSQL persistence, n8n automations, and
AI assistance (DeepSeek + Cloudflare Workers AI).

## Stack

| Layer | Technology |
| --- | --- |
| Edge API + webhook | Cloudflare Workers (`src/index.js`) |
| Operational database | Cloudflare D1 (`env.DB`) |
| Analytics / reporting | Neon PostgreSQL |
| Workflow automation | n8n |
| Chat interface | Telegram bot |
| AI | DeepSeek (agent) + Cloudflare Workers AI (`env.AI`) |
| Change delivery | GitHub Actions (`telegram-agent.yml`) |

## Repository layout

```
src/index.js          Cloudflare Worker: Telegram webhook + AI intent routing
src/ledger.js         Double-entry helpers (integer minor units)
agent.py              Turns a Telegram change request into a reviewed pull request
scripts/              Repository validation gates
docs/skills/          Engineering skills used by development agents
tests/                Node test runner suites
```

## Local development

```bash
npm install
npm test
npx wrangler dev          # Worker on http://127.0.0.1:8787

python agent.py --request "..."   # apply a change request locally
```

## Configuration

Copy `.dev.vars.example` to `.dev.vars` and fill in local values. Secrets are
provided by Cloudflare (`wrangler secret put`) and GitHub Actions secrets; they
are never committed.

## Checks

```bash
python scripts/validate_repo.py     # syntax, JSON/YAML, paths, skills, PR policy
node --test tests/*.test.mjs        # ledger invariants (debits = credits)
python -m unittest discover -s tests -t . -p "test_*.py"   # pull-request-only guards
```

## Delivery

`main` is protected. Every change, including Telegram requests, arrives through
a pull request; `agent.py` creates a `telegram/<update-id>-<slug>` branch, runs
the gates, pushes it and opens the pull request. See `ROADMAP.md` for the
architecture and the review gates.

## Documentation

- `ROADMAP.md` — architecture, data flow, delivery workflow and roadmap.
- `docs/skills/` — seven engineering skills for development agents.
- `.github/copilot-instructions.md` — skill discovery for GitHub Copilot.
- `.openhands/microagents/repo.md` — permanent repository rules for OpenHands.
