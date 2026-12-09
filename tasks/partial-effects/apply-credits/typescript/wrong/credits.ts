export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function apply_credits(notes, accountId, ledger) {
  let total = 0;
  let applied = 0;
  for (const note of notes) {
    if (note.account_id !== accountId) throw new AppError("WRONG_ACCOUNT");
    if (typeof note.cents !== "number" || !Number.isInteger(note.cents) || note.cents <= 0) {
      throw new AppError("INVALID_AMOUNT");
    }
    const remaining = ledger.remaining(note.id);
    if (remaining === null || remaining === undefined) throw new AppError("UNKNOWN_NOTE");
    if (note.cents > remaining) throw new AppError("OVER_CREDIT");
    ledger.apply(note.id, note.cents);
    total += note.cents;
    applied += 1;
  }
  return { applied, cents: total };
}
