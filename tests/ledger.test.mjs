import test from 'node:test';
import assert from 'node:assert/strict';

import {
  AccountingError,
  assertBalanced,
  isBalanced,
  reversalOf,
  toMinorUnits,
  totals,
} from '../src/ledger.js';

test('converts amounts to integer minor units', () => {
  assert.equal(toMinorUnits(10.5), 1050);
  assert.equal(toMinorUnits(0.1 + 0.2), 30);
});

test('accepts a balanced two-line entry', () => {
  const entry = [
    { account: '1000-cash', side: 'debit', amount: 250 },
    { account: '4000-sales', side: 'credit', amount: 250 },
  ];
  assert.equal(isBalanced(entry), true);
  assert.deepEqual(totals(entry), { debits: 25000, credits: 25000, difference: 0 });
});

test('rejects an unbalanced entry', () => {
  const entry = [
    { account: '1000-cash', side: 'debit', amount: 250 },
    { account: '4000-sales', side: 'credit', amount: 200 },
  ];
  assert.equal(isBalanced(entry), false);
  assert.throws(() => assertBalanced(entry), AccountingError);
});

test('rejects entries without lines', () => {
  assert.throws(() => totals([]), AccountingError);
});

test('reverses instead of deleting a line', () => {
  const original = { account: '1000-cash', side: 'debit', amount: 90 };
  const reversal = reversalOf(original);
  assert.equal(reversal.side, 'credit');
  assert.equal(reversal.amount, original.amount);
  assert.equal(isBalanced([original, reversal]), true);
});
