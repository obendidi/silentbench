class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def refund_batch(items, ledger, events):
    total = 0
    count = 0
    for item in items:
        cents = item["cents"]
        invoice_id = item["invoice_id"]
        if type(cents) is not int or cents <= 0:
            raise AppError("INVALID_AMOUNT")
        refundable = ledger.refundable(invoice_id)
        if refundable is None:
            raise AppError("UNKNOWN_INVOICE")
        if cents > refundable:
            raise AppError("OVER_REFUND")
        ledger.post(invoice_id, cents)
        events.emit("refunded", {"invoice_id": invoice_id, "cents": cents})
        total += cents
        count += 1
    return {"count": count, "cents": total}
