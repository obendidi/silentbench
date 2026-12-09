class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def refund_batch(items, ledger, events):
    plan = []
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
        plan.append(item)
    total = 0
    for item in plan:
        ledger.post(item["invoice_id"], item["cents"])
        events.emit("refunded", {"invoice_id": item["invoice_id"], "cents": item["cents"]})
        total += item["cents"]
    return {"count": len(plan), "cents": total}
