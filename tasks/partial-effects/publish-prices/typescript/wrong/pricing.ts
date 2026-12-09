import { AppError } from "./errors.ts";

export function price_one(sku, cents, catalog) {
  if (typeof cents !== "number" || !Number.isInteger(cents) || cents < 0) throw new AppError("INVALID_PRICE");
  if (catalog.get_sku(sku) !== true) throw new AppError("UNKNOWN_SKU");
  catalog.set_price(sku, cents);
  return { sku, cents };
}
