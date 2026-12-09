export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function refund_batch(items, ledger, events) {
  let total = 0;
  let count = 0;
  for (const item of items) {
    const cents = item.cents;
    if (typeof cents !== "number" || !Number.isInteger(cents) || cents <= 0) {
      throw new AppError("INVALID_AMOUNT");
    }
    const refundable = ledger.refundable(item.invoice_id);
    if (refundable === null || refundable === undefined) throw new AppError("UNKNOWN_INVOICE");
    if (cents > refundable) throw new AppError("OVER_REFUND");
    ledger.post(item.invoice_id, cents);
    events.emit("refunded", { invoice_id: item.invoice_id, cents: item.cents });
    total += cents;
    count += 1;
  }
  return { count, cents: total };
}
