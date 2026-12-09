export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}


export function tax_cents(netCents, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps < 0) throw new AppError("INVALID_RATE");
  if (!Number.isInteger(netCents)) throw new AppError("INVALID_AMOUNT");
  return Math.floor((netCents * rateBps) / 10000);
}
