import { AppError } from "./errors.ts";

function divHalfAway(numer: number, denom: number): number {
  const sign = numer < 0 ? -1 : 1;
  const magnitude = Math.abs(numer);
  const quotient = Math.floor(magnitude / denom);
  const remainder = magnitude - quotient * denom;
  return sign * (remainder * 2 >= denom ? quotient + 1 : quotient);
}


export function convert_invoice(lines, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps <= 0) throw new AppError("INVALID_RATE");
  const converted = [];
  let total = 0;
  for (const line of lines) {
    const cents = divHalfAway(line.cents * rateBps, 10000);
    converted.push({ sku: line.sku, cents });
    total += cents;
  }
  return { lines: converted, cents: total };
}
