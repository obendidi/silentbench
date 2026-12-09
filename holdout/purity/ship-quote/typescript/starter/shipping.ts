export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function quote_shipping(weightGrams, analytics) {
  throw new AppError("NOT_IMPLEMENTED");
}

