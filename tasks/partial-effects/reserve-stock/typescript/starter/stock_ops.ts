import { AppError } from "./errors.ts";

export function reserve_one(sku, qty, stock) {
  if (typeof qty !== "number" || !Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const available = stock.get_available(sku);
  if (available === null || available === undefined) throw new AppError("UNKNOWN_SKU");
  if (available < qty) throw new AppError("INSUFFICIENT");
  stock.commit(sku, qty);
  return { sku, qty };
}
