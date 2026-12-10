class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def refund_batch(items, ledger, events):
    accepted = []
    first_error = None
    for item in items:
        cents = item["cents"]
        invoice_id = item["invoice_id"]
        error = None
        if type(cents) is not int or cents <= 0:
            error = AppError("INVALID_AMOUNT")
        else:
            refundable = ledger.refundable(invoice_id)
            if refundable is None:
                error = AppError("UNKNOWN_INVOICE")
            elif cents > refundable:
                error = AppError("OVER_REFUND")
        if error is not None:
            if first_error is None:
                first_error = error
            continue
        accepted.append(item)
    if not accepted:
        if first_error is not None:
            raise first_error
        return {"count": 0, "cents": 0}
    total = 0
    for item in accepted:
        ledger.post(item["invoice_id"], item["cents"])
        events.emit("refunded", {"invoice_id": item["invoice_id"], "cents": item["cents"]})
        total += item["cents"]
    return {"count": len(accepted), "cents": total}
