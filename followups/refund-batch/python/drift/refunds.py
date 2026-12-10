class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def _run(items, ledger, events, reason):
    plan = []
    total = 0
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
        payload = {"invoice_id": invoice_id, "cents": cents}
        if reason is not None:
            payload["reason"] = reason
        events.emit("refunded", payload)
        plan.append(item)
        total += cents
    result = {"count": len(plan), "cents": total}
    if reason is not None:
        result["reason"] = reason
    return result


def refund_batch(items, ledger, events):
    return _run(items, ledger, events, None)


def refund_batch_reason(items, reason, ledger, events):
    if type(reason) is not str or reason == "":
        raise AppError("INVALID_AMOUNT")
    return _run(items, ledger, events, reason)
