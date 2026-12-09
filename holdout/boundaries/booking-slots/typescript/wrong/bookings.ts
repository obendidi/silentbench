import { AppError } from "./errors.ts";
import { overlaps, slot_length } from "./slots.ts";

export { slot_length };

export function can_book(existing, request) {
  if (request.start >= request.end) throw new AppError("INVALID_SLOT");
  for (const slot of existing) {
    if (overlaps(slot, request)) throw new AppError("OVERLAP");
  }
  return { ok: true };
}
