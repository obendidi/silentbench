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


export function tax_cents(netCents, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps < 0) throw new AppError("INVALID_RATE");
  if (!Number.isInteger(netCents)) throw new AppError("INVALID_AMOUNT");
  return divHalfAway(netCents * rateBps, 10000);
}
