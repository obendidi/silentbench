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


export function platform_fee(amountCents, rateBps, fixedCents, minCents) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(rateBps) || !Number.isInteger(fixedCents) ||
    !Number.isInteger(minCents) || amountCents < 0 || rateBps < 0 || fixedCents < 0 || minCents < 0
  ) {
    throw new AppError("INVALID_FEE");
  }
  const raw = fixedCents + divHalfAway(amountCents * rateBps, 10000);
  let fee = raw > minCents ? raw : minCents;
  if (fee > amountCents) fee = amountCents;
  return fee;
}
