export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}


export function prorate_refund(amountCents, totalDays, usedDays) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(totalDays) || !Number.isInteger(usedDays) ||
    amountCents < 0 || totalDays < 1 || usedDays < 0 || usedDays > totalDays
  ) {
    throw new AppError("INVALID_PRORATE");
  }
  return Math.floor((amountCents * (totalDays - usedDays)) / totalDays);
}
