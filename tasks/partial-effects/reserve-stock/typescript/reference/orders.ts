import { AppError } from "./errors.ts";
import { reserve_one } from "./stock_ops.ts";

export { reserve_one };

export function reserve_order(lines, stock) {
  const plan = [];
  for (const line of lines) {
    const qty = line.qty;
    if (typeof qty !== "number" || !Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
    const available = stock.get_available(line.sku);
    if (available === null || available === undefined) throw new AppError("UNKNOWN_SKU");
    if (available < qty) throw new AppError("INSUFFICIENT");
    plan.push({ sku: line.sku, qty });
  }
  for (const line of plan) stock.commit(line.sku, line.qty);
  return { reserved: plan };
}
