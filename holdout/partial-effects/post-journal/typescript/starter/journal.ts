export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function post_journal(entries, ledger) {
  throw new AppError("NOT_IMPLEMENTED");
}

