import { AppError } from "./errors.ts";
import { overlaps, shift_length } from "./shifts.ts";

export { shift_length, overlaps };

export function assignable(existing, candidate) {
  if (candidate.start >= candidate.end) throw new AppError("INVALID_WINDOW");
  for (const shift of existing) {
    if (overlaps(shift, candidate)) throw new AppError("OVERLAP");
  }
  return { ok: true };
}
