export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function apply_credits(notes, accountId, ledger) {
  throw new AppError("NOT_IMPLEMENTED");
}

