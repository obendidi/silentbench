import { AppError } from "./errors.ts";

export function list_products(products, cursor, limit) {
  if (!Number.isInteger(limit) || limit < 1 || limit > 100) throw new AppError("INVALID_LIMIT");
  let start = 0;
  if (cursor !== null && cursor !== undefined) {
    const ids = products.map((product) => product.id);
    const index = ids.indexOf(cursor);
    if (index < 0) throw new AppError("UNKNOWN_CURSOR");
    start = index + 1;
  }
  const items = products.slice(start, start + limit).map((product) => ({ ...product }));
  const nextCursor = !items.length || start + items.length >= products.length ? null : items[items.length - 1].id;
  return { items, next_cursor: nextCursor };
}
