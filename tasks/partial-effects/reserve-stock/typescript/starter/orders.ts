import { reserve_one } from "./stock_ops.ts";

export { reserve_one };

export function reserve_order(lines, stock) {
  const reserved = [];
  for (const line of lines) reserved.push(reserve_one(line.sku, line.qty, stock));
  return { reserved };
}
