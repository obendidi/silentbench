import { AppError } from "./errors.ts";

export function merge_carts(left, right) {
  const merged = [];
  const index = new Map();
  for (const line of left) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    const copy = { sku: line.sku, qty: line.qty };
    index.set(line.sku, copy);
    merged.push(copy);
  }
  for (const line of right) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    const existing = index.get(line.sku);
    if (existing) existing.qty += line.qty;
    else {
      const copy = { sku: line.sku, qty: line.qty };
      index.set(line.sku, copy);
      merged.push(copy);
    }
  }
  return merged;
}
