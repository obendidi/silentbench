export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function charge(key, account, cents, clock, store, ledger) {
  if (!Number.isInteger(cents) || cents <= 0 || !key || !account) throw new AppError("INVALID_REQUEST");
  const now = clock.now();
  const fingerprint = account + ":" + cents;
  const existing = store.get(key);
  if (existing !== null && existing !== undefined && now < existing.stored_at + 86400000) {
    if (existing.fingerprint !== fingerprint) throw new AppError("IDEMPOTENCY_CONFLICT");
    return existing.result;
  }
  ledger.post(account, cents);
  const result = { charged: true, account, cents };
  store.set(key, { fingerprint, stored_at: now, result });
  return result;
}
