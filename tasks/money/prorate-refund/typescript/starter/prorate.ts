export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function prorate_refund(amountCents, totalDays, usedDays) {
  throw new AppError("NOT_IMPLEMENTED");
}

