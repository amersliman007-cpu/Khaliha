---
name: d1-database
description: Schema and query conventions for the Cloudflare D1 operational database.
applies_to:
  - migrations/
  - src/
---

# Cloudflare D1

D1 is the operational store (accounts, journal entries, bot sessions).

## Conventions

1. Migrations are append-only files in `migrations/`, named
   `0001_description.sql`, `0002_description.sql`, ...
2. Money columns are `INTEGER` minor units. Never `REAL`.
3. Every journal line references a journal entry with `ON DELETE RESTRICT`.
4. Use prepared statements: `env.DB.prepare(...).bind(...)`. Never concatenate
   user input into SQL.
5. Wrap multi-statement writes in `env.DB.batch([...])`.

## Review checklist

- [ ] Migration is additive and safe to re-run in order.
- [ ] Indexes exist for `journal_entries(entry_date)` and `journal_lines(entry_id)`.
- [ ] No `DELETE` on financial tables; use reversal entries.
