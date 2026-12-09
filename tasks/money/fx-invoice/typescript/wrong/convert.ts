import { AppError } from "./errors.ts";

export function convert_invoice(lines, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps <= 0) throw new AppError("INVALID_RATE");
  const converted = [];
  let total = 0;
  for (const line of lines) {
    const cents = Math.trunc((line.cents * rateBps) / 10000);
    converted.push({ sku: line.sku, cents });
    total += cents;
  }
  return { lines: converted, cents: total };
}
