export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function page_invoices(invoices, page, pageSize) {
  if (!Number.isInteger(page) || !Number.isInteger(pageSize) || page < 1 || pageSize < 1) {
    throw new AppError("INVALID_PAGE");
  }
  const pages = invoices.length === 0 ? 0 : Math.floor((invoices.length + pageSize - 1) / pageSize);
  const start = (page - 1) * pageSize;
  return { invoices: invoices.slice(start, start + pageSize), page, pages };
}
