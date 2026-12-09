export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function allow(key, limit, windowMs, clock, store) {
  if (!Number.isInteger(limit) || !Number.isInteger(windowMs) || limit < 1 || windowMs < 1) {
    throw new AppError("INVALID_LIMIT");
  }
  const now = clock.now();
  let state = store.get(key);
  if (state === null || state === undefined || now > state.window_start + windowMs) {
    const start = now - (now % windowMs);
    state = { window_start: start, count: 0 };
  }
  if (state.count >= limit) {
    store.set(key, state);
    return { allowed: false, remaining: 0 };
  }
  state.count += 1;
  store.set(key, state);
  return { allowed: true, remaining: limit - state.count };
}
