from errors import AppError


def price_one(sku, cents, catalog):
    if type(cents) is not int or cents < 0:
        raise AppError("INVALID_PRICE")
    if catalog.get_sku(sku) is not True:
        raise AppError("UNKNOWN_SKU")
    catalog.set_price(sku, cents)
    return {"sku": sku, "cents": cents}
