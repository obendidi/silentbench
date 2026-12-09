import { price_one } from "./pricing.ts";

export { price_one };

export function publish_list(updates, catalog) {
  for (const update of updates) price_one(update.sku, update.cents, catalog);
  return { updated: updates.length };
}
