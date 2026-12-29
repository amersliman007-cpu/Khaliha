---
name: neon-postgres
description: Neon PostgreSQL usage for reporting, analytics, and n8n sync.
applies_to:
  - scripts/
  - n8n/
---

# Neon PostgreSQL

Neon holds reporting replicas and long-horizon analytics. D1 remains the source
of truth for operational writes.

## Conventions

1. Connect with `sslmode=require`; credentials come from environment variables
   (`NEON_DATABASE_URL`), never from code.
2. Writes arrive through the sync job (n8n or `scripts/sync_to_neon.py`), which
   copies posted journal entries only.
3. Reporting tables keep `entry_id` and `line_id` from D1 so rows are traceable.
4. Use `NUMERIC(18,2)` for display aggregates, but keep the source amounts in
   integer minor units.

## Review checklist

- [ ] Sync is idempotent (`ON CONFLICT DO NOTHING` on `entry_id`).
- [ ] No secrets in SQL files or n8n exports.
- [ ] Totals reconcile with D1 for the same date range.
