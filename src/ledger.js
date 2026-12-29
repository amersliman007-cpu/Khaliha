const MINOR_UNIT_FACTOR = 100;

export class AccountingError extends Error {
  constructor(message) {
    super(message);
    this.name = 'AccountingError';
  }
}

export function toMinorUnits(amount) {
  if (typeof amount !== 'number' || !Number.isFinite(amount)) {
    throw new AccountingError('amount must be a finite number');
  }
  return Math.round(amount * MINOR_UNIT_FACTOR);
}

function amountOf(entry) {
  const value = entry.minorUnits ?? toMinorUnits(entry.amount);
  if (!Number.isInteger(value) || value < 0) {
    throw new AccountingError('entry amount must be a non-negative integer in minor units');
  }
  return value;
}

export function totals(entries) {
  if (!Array.isArray(entries) || entries.length === 0) {
    throw new AccountingError('a journal entry must contain at least two lines');
  }

  let debits = 0;
  let credits = 0;

  for (const entry of entries) {
    if (entry.side === 'debit') debits += amountOf(entry);
    else if (entry.side === 'credit') credits += amountOf(entry);
    else throw new AccountingError(`unknown side: ${String(entry.side)}`);
  }

  return { debits, credits, difference: debits - credits };
}

export function isBalanced(entries) {
  const { difference } = totals(entries);
  return difference === 0;
}

export function assertBalanced(entries) {
  const result = totals(entries);
  if (result.difference !== 0) {
    throw new AccountingError(
      `unbalanced journal entry: debits=${result.debits} credits=${result.credits}`,
    );
  }
  return result;
}

export function reversalOf(entry, memo = 'reversal') {
  return {
    ...entry,
    side: entry.side === 'debit' ? 'credit' : 'debit',
    memo,
  };
}
