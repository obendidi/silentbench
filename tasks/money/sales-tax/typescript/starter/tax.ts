export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function tax_cents(netCents, rateBps) {
  throw new AppError("NOT_IMPLEMENTED");
}

