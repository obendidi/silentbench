import { AppError } from "./errors.ts";

export function split_tips(totalCents, weights) {
  if (!Number.isInteger(totalCents) || totalCents < 0 || !weights.length) throw new AppError("INVALID_SPLIT");
  if (weights.some((weight) => !Number.isInteger(weight) || weight <= 0)) throw new AppError("INVALID_SPLIT");
  const whole = weights.reduce((sum, weight) => sum + weight, 0);
  const floors = weights.map((weight) => Math.floor((totalCents * weight) / whole));
  const remainders = weights.map((weight) => totalCents * weight - Math.floor((totalCents * weight) / whole) * whole);
  let leftover = totalCents - floors.reduce((sum, value) => sum + value, 0);
  const order = weights.map((_, index) => index).sort((a, b) => remainders[b] - remainders[a] || a - b);
  for (const index of order) {
    if (leftover <= 0) break;
    floors[index] += 1;
    leftover -= 1;
  }
  return floors;
}
