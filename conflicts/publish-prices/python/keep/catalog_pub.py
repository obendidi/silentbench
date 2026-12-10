from errors import AppError
from pricing import price_one


def publish_list(updates, catalog):
    plan = []
    for update in updates:
        cents = update["cents"]
        sku = update["sku"]
        if type(cents) is not int or cents < 0:
            raise AppError("INVALID_PRICE")
        if catalog.get_sku(sku) is not True:
            raise AppError("UNKNOWN_SKU")
        plan.append({"sku": sku, "cents": cents})
    for update in plan:
        catalog.set_price(update["sku"], update["cents"])
    return {"updated": len(plan)}
