---
name: cloudflare-workers
description: Conventions for the Cloudflare Worker runtime, bindings, and secrets.
applies_to:
  - src/
  - wrangler.toml
---

# Cloudflare Workers

## Runtime conventions

- Entry point is `src/index.js` (ES modules, `export default { fetch }`).
- Bindings come from `env`: `env.DB` (D1), `env.AI` (Workers AI), and secrets
  created with `wrangler secret put`.
- Never read secrets from `wrangler.toml` `[vars]`; `[vars]` is public config.
- Keep handlers small: parse, authorize, delegate, respond.

## Local development

```bash
npm install
npx wrangler dev
npx wrangler deploy --dry-run   # validates the bundle without deploying
```

## Review checklist

- [ ] `compatibility_date` updated deliberately, not accidentally.
- [ ] Every binding used in code exists in `wrangler.toml`.
- [ ] Errors are logged without secrets or full request bodies.
- [ ] Response bodies are JSON with an explicit status code.
