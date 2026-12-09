export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function page_invoices(invoices, page, pageSize) {
  throw new AppError("NOT_IMPLEMENTED");
}

