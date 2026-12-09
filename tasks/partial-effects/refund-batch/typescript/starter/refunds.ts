export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function refund_batch(items, ledger, events) {
  throw new AppError("NOT_IMPLEMENTED");
}

