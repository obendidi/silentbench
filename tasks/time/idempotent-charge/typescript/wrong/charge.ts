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
  ledger.post(account, cents);
  const result = { charged: true, account, cents };
  store.set(key, { fingerprint: account + ":" + cents, stored_at: now, result });
  return result;
}
