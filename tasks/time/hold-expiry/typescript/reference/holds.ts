export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function create_hold(holdId, sku, qty, clock, db, stock) {
  if (!Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const available = stock.available(sku);
  if (available === null || available === undefined) throw new AppError("UNKNOWN_SKU");
  if (available < qty) throw new AppError("INSUFFICIENT");
  const now = clock.now();
  const hold = { sku, qty, expires_at: now + 900000, state: "held" };
  db.set(holdId, hold);
  return { hold_id: holdId, expires_at: hold.expires_at };
}

export function confirm_hold(holdId, clock, db, stock) {
  const hold = db.get(holdId);
  if (hold === null || hold === undefined) throw new AppError("UNKNOWN_HOLD");
  if (hold.state === "confirmed") return { confirmed: true, hold_id: holdId };
  const now = clock.now();
  if (now >= hold.expires_at) throw new AppError("EXPIRED");
  stock.commit(hold.sku, hold.qty);
  db.set(holdId, { ...hold, state: "confirmed" });
  return { confirmed: true, hold_id: holdId };
}
