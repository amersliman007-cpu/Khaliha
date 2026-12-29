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
agent.py              Applies Telegram change requests to the repository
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

## Documentation

- `docs/skills/` — seven engineering skills for development agents.
