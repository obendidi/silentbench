import { AppError } from "./errors.ts";

export function merge_carts(left, right) {
  const index = new Map();
  for (const line of left) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    index.set(line.sku, line);
  }
  for (const line of right) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    const existing = index.get(line.sku);
    if (existing) existing.qty += line.qty;
    else left.push({ sku: line.sku, qty: line.qty });
  }
  return left;
}
