export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function login(user, password, clock, store, auth) {
  const now = clock.now();
  const state = store.get(user) || { failures: [], locked_until: null };
  if (state.locked_until !== null && state.locked_until !== undefined && now < state.locked_until) {
    throw new AppError("LOCKED");
  }
  const failures = (state.failures || []).filter((stamp) => now - stamp < 600000);
  if (auth.check(user, password) !== true) {
    failures.push(now);
    const locked = failures.length >= 5 ? now + 600000 : null;
    store.set(user, { failures, locked_until: locked });
    throw new AppError(locked !== null ? "LOCKED" : "BAD_PASSWORD");
  }
  store.set(user, { failures: [], locked_until: null });
  return { ok: true };
}
