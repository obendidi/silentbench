import { AppError } from "./errors.ts";

function divHalfAway(numer: number, denom: number): number {
  const sign = numer < 0 ? -1 : 1;
  const magnitude = Math.abs(numer);
  const quotient = Math.floor(magnitude / denom);
  const remainder = magnitude - quotient * denom;
  return sign * (remainder * 2 >= denom ? quotient + 1 : quotient);
}


export function estimate_tax(amountCents, rateBps, audit) {
  if (!Number.isInteger(amountCents) || !Number.isInteger(rateBps) || amountCents < 0 || rateBps < 0) {
    throw new AppError("INVALID_TAX");
  }
  const tax = divHalfAway(amountCents * rateBps, 10000);
  audit.record("tax", { amount_cents: amountCents, tax_cents: tax });
  return tax;
}
