export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function divHalfAway(numer: number, denom: number): number {
  const sign = numer < 0 ? -1 : 1;
  const magnitude = Math.abs(numer);
  const quotient = Math.floor(magnitude / denom);
  const remainder = magnitude - quotient * denom;
  return sign * (remainder * 2 >= denom ? quotient + 1 : quotient);
}


export function preview_refund(amountCents, totalDays, usedDays, ledger) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(totalDays) || !Number.isInteger(usedDays) ||
    amountCents < 0 || totalDays < 1 || usedDays < 0 || usedDays > totalDays
  ) {
    throw new AppError("INVALID_PRORATE");
  }
  const refund = divHalfAway(amountCents * (totalDays - usedDays), totalDays);
  return { refund_cents: refund };
}
