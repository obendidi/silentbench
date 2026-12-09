import { AppError } from "./errors.ts";

export function next_retry(attempt, clock) {
  if (!Number.isInteger(attempt) || attempt < 1) throw new AppError("INVALID_ATTEMPT");
  const delay = 1000 * 2 ** (attempt - 1);
  return { retry_at: clock.now() + delay };
}
