import { AppError } from "./errors.ts";

export function receive_line(sku, qty, warehouse) {
  const expected = warehouse.expected(sku);
  if (expected === null || expected === undefined) throw new AppError("UNKNOWN_SKU");
  if (typeof qty !== "number" || !Number.isInteger(qty) || qty <= 0 || qty !== expected) {
    throw new AppError("QTY_MISMATCH");
  }
  warehouse.receive(sku, qty);
  return { sku, qty };
}
