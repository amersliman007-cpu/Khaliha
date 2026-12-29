---
name: n8n-workflows
description: How n8n automations are versioned, triggered, and kept safe.
applies_to:
  - n8n/
  - docs/
---

# n8n workflows

n8n orchestrates scheduled jobs: nightly Neon sync, monthly close reminders, and
Telegram notifications.

## Conventions

1. Exported workflows live in `n8n/*.json` and are reviewed like code.
2. Credentials are referenced by n8n credential name only; exported JSON must not
   contain tokens, passwords, or webhook secrets.
3. Every workflow is idempotent: re-running it must not double-post entries.
4. Destructive nodes (delete, truncate, bulk update) are not allowed on
   financial tables.
5. Workflows that change repository files open a pull request; they never commit
   to `main`.

## Review checklist

- [ ] Export contains no credentials.
- [ ] Trigger schedule is documented in the workflow name or notes.
- [ ] Failure path sends a Telegram alert.
