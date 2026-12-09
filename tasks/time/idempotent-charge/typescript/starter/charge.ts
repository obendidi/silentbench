export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function charge(key, account, cents, clock, store, ledger) {
  throw new AppError("NOT_IMPLEMENTED");
}

