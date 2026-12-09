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


export function late_fee(principalCents, daysLate, rateBps, capCents) {
  if (
    !Number.isInteger(principalCents) || !Number.isInteger(daysLate) || !Number.isInteger(rateBps) ||
    !Number.isInteger(capCents) || principalCents < 0 || daysLate < 0 || rateBps < 0 || capCents < 0
  ) {
    throw new AppError("INVALID_FEE");
  }
  if (daysLate === 0) return 0;
  const weeks = Math.floor((daysLate + 6) / 7);
  const raw = divHalfAway(principalCents * rateBps * weeks, 10000);
  return raw < capCents ? raw : capCents;
}
