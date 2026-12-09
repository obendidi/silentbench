export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function preview(sku, qty, catalog, ledger) {
  if (!Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const price = catalog.price(sku);
  if (price === null || price === undefined) throw new AppError("UNKNOWN_SKU");
  return { total_cents: price * qty };
}
