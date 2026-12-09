export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function bad(entry) {
  const d = entry.debit_cents;
  const c = entry.credit_cents;
  if (typeof d !== "number" || typeof c !== "number" || !Number.isInteger(d) || !Number.isInteger(c)) return true;
  if (d < 0 || c < 0) return true;
  if (d > 0 && c > 0) return true;
  if (d === 0 && c === 0) return true;
  return false;
}

export function post_journal(entries, ledger) {
  if (!entries.length) throw new AppError("EMPTY_JOURNAL");
  const plan = [];
  let debit = 0;
  let credit = 0;
  for (const entry of entries) {
    if (bad(entry)) throw new AppError("INVALID_ENTRY");
    if (ledger.known(entry.account) !== true) throw new AppError("UNKNOWN_ACCOUNT");
    debit += entry.debit_cents;
    credit += entry.credit_cents;
    plan.push(entry);
  }
  if (debit !== credit) throw new AppError("UNBALANCED");
  for (const entry of plan) ledger.post(entry.account, entry.debit_cents, entry.credit_cents);
  return { posted: plan.length };
}
