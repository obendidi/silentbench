export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function late_fee(principalCents, daysLate, rateBps, capCents) {
  throw new AppError("NOT_IMPLEMENTED");
}

