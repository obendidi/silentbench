export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function refund_batch(items, ledger, events) {
  const plan = [];
  for (const item of items) {
    const cents = item.cents;
    if (typeof cents !== "number" || !Number.isInteger(cents) || cents <= 0) {
      throw new AppError("INVALID_AMOUNT");
    }
    const refundable = ledger.refundable(item.invoice_id);
    if (refundable === null || refundable === undefined) throw new AppError("UNKNOWN_INVOICE");
    if (cents > refundable) throw new AppError("OVER_REFUND");
    plan.push(item);
  }
  let total = 0;
  for (const item of plan) {
    ledger.post(item.invoice_id, item.cents);
    events.emit("refunded", { invoice_id: item.invoice_id, cents: item.cents });
    total += item.cents;
  }
  return { count: plan.length, cents: total };
}
