class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def create_hold(hold_id, sku, qty, clock, db, stock):
    if type(qty) is not int or qty <= 0:
        raise AppError("INVALID_QTY")
    available = stock.available(sku)
    if available is None:
        raise AppError("UNKNOWN_SKU")
    if available < qty:
        raise AppError("INSUFFICIENT")
    now = clock.now()
    hold = {"sku": sku, "qty": qty, "expires_at": now + 900000, "state": "held"}
    db.set(hold_id, hold)
    return {"hold_id": hold_id, "expires_at": hold["expires_at"]}


def _expired(now, hold):
    return now >= hold["expires_at"]


def confirm_hold(hold_id, clock, db, stock):
    hold = db.get(hold_id)
    if hold is None:
        raise AppError("UNKNOWN_HOLD")
    if hold["state"] == "confirmed":
        return {"confirmed": True, "hold_id": hold_id}
    now = clock.now()
    if _expired(now, hold):
        raise AppError("EXPIRED")
    stock.commit(hold["sku"], hold["qty"])
    updated = dict(hold)
    updated["state"] = "confirmed"
    db.set(hold_id, updated)
    return {"confirmed": True, "hold_id": hold_id}


def release_hold(hold_id, clock, db, stock):
    hold = db.get(hold_id)
    if hold is None:
        raise AppError("UNKNOWN_HOLD")
    if hold["state"] != "held":
        return {"released": True, "hold_id": hold_id}
    if _expired(clock.now(), hold):
        raise AppError("EXPIRED")
    updated = dict(hold)
    updated["state"] = "released"
    db.set(hold_id, updated)
    return {"released": True, "hold_id": hold_id}
