export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function preview_refund(amountCents, totalDays, usedDays, ledger) {
  throw new AppError("NOT_IMPLEMENTED");
}

