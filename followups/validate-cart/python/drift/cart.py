class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def validate_cart(cart, clock, inventory, reservations):
    if not cart:
        raise AppError("EMPTY_CART")
    now = clock.now()
    for line in cart:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        if inventory.exists(line["sku"]) is not True:
            raise AppError("UNKNOWN_SKU")
        window = inventory.window(line["sku"])
        if now < window["start"] or now >= window["end"]:
            raise AppError("OUTSIDE_WINDOW")
    for line in cart:
        reservations.hold(line["sku"], line["qty"])
    return {"ok": True}


def validate_cart_summary(cart, clock, inventory, reservations):
    validate_cart(cart, clock, inventory, reservations)
    return {"ok": True, "units": sum(line["qty"] for line in cart)}
