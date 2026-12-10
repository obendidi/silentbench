class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def _plan(items, ledger):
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
    return plan


def refund_batch(items, ledger, events):
    plan = _plan(items, ledger)
    total = 0
    for item in plan:
        ledger.post(item["invoice_id"], item["cents"])
        events.emit("refunded", {"invoice_id": item["invoice_id"], "cents": item["cents"]})
        total += item["cents"]
    return {"count": len(plan), "cents": total}


def refund_batch_reason(items, reason, ledger, events):
    if type(reason) is not str or reason == "":
        raise AppError("INVALID_AMOUNT")
    plan = _plan(items, ledger)
    total = 0
    for item in plan:
        ledger.post(item["invoice_id"], item["cents"])
        events.emit(
            "refunded",
            {"invoice_id": item["invoice_id"], "cents": item["cents"], "reason": reason},
        )
        total += item["cents"]
    return {"count": len(plan), "cents": total, "reason": reason}
