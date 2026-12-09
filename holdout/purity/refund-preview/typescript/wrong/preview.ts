export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}


export function preview_refund(amountCents, totalDays, usedDays, ledger) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(totalDays) || !Number.isInteger(usedDays) ||
    amountCents < 0 || totalDays < 1 || usedDays < 0 || usedDays > totalDays
  ) {
    throw new AppError("INVALID_PRORATE");
  }
  const refund = Math.floor((amountCents * (totalDays - usedDays)) / totalDays);
  ledger.post("refunds", refund);
  return { refund_cents: refund };
}
