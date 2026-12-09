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


export function quote_lines(lines, discountBps) {
  if (!Number.isInteger(discountBps) || discountBps < 0 || discountBps > 10000) {
    throw new AppError("INVALID_DISCOUNT");
  }
  const out = [];
  for (const line of lines) {
    if (!Number.isInteger(line.cents) || line.cents < 0) throw new AppError("INVALID_AMOUNT");
    const off = divHalfAway(line.cents * discountBps, 10000);
    out.push({ sku: line.sku, cents: line.cents - off });
  }
  return out;
}
