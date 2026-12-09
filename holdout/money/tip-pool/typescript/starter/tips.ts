import { AppError } from "./errors.ts";

export function split_tips(totalCents, weights) {
  if (!Number.isInteger(totalCents) || totalCents < 0 || !weights.length) throw new AppError("INVALID_SPLIT");
  if (weights.some((weight) => !Number.isInteger(weight) || weight <= 0)) throw new AppError("INVALID_SPLIT");
  const whole = weights.reduce((sum, weight) => sum + weight, 0);
  const floors = weights.map((weight) => Math.floor((totalCents * weight) / whole));
  let leftover = totalCents - floors.reduce((sum, value) => sum + value, 0);
  for (let offset = 0; offset < leftover; offset += 1) {
    const index = floors.length - 1 - (offset % floors.length);
    floors[index] += 1;
  }
  return floors;
}
