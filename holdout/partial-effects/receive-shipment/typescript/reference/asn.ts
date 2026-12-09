import { AppError } from "./errors.ts";
import { receive_line } from "./lines.ts";

export { receive_line };

export function receive_asn(lines, warehouse) {
  const plan = [];
  for (const line of lines) {
    const expected = warehouse.expected(line.sku);
    if (expected === null || expected === undefined) throw new AppError("UNKNOWN_SKU");
    if (typeof line.qty !== "number" || !Number.isInteger(line.qty) || line.qty <= 0 || line.qty !== expected) {
      throw new AppError("QTY_MISMATCH");
    }
    plan.push({ sku: line.sku, qty: line.qty });
  }
  for (const line of plan) warehouse.receive(line.sku, line.qty);
  return { received: plan };
}
