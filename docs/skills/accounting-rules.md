---
name: accounting-rules
description: Enforce double-entry bookkeeping in Khaliha (debits must equal credits).
applies_to:
  - src/ledger.js
  - src/index.js
  - migrations/
---

# Accounting rules

Khaliha is a double-entry system. Every journal entry has at least two lines and
`sum(debits) == sum(credits)` in integer minor units (halalas/piasters).

## Non-negotiables

1. Never delete a posted journal line or entry. Post a reversal entry instead
   (`reversalOf()` in `src/ledger.js`).
2. Never store money as a float in the database. Store integer minor units and
   convert only at the presentation layer (`toMinorUnits()`).
3. Reject an unbalanced entry at the edge (`assertBalanced()`) before it reaches
   D1 or Neon.
4. Each entry records `entry_date`, `memo`, `source` (`telegram`, `n8n`, `api`),
   and `created_by` for auditability.

## Review checklist

- [ ] Every new write path calls `assertBalanced`.
- [ ] Reversal, not deletion, is used for corrections.
- [ ] Currency and minor-unit factor are explicit.
- [ ] Reports read from posted entries only, never from drafts.
