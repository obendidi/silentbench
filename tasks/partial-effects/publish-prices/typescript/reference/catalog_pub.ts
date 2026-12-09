import { AppError } from "./errors.ts";
import { price_one } from "./pricing.ts";

export { price_one };

export function publish_list(updates, catalog) {
  const plan = [];
  for (const update of updates) {
    if (typeof update.cents !== "number" || !Number.isInteger(update.cents) || update.cents < 0) {
      throw new AppError("INVALID_PRICE");
    }
    if (catalog.get_sku(update.sku) !== true) throw new AppError("UNKNOWN_SKU");
    plan.push({ sku: update.sku, cents: update.cents });
  }
  for (const update of plan) catalog.set_price(update.sku, update.cents);
  return { updated: plan.length };
}
