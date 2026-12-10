from errors import AppError
from pricing import price_one


def _run(updates, catalog, tag):
    plan = []
    for update in updates:
        cents = update["cents"]
        sku = update["sku"]
        if type(cents) is not int or cents < 0:
            raise AppError("INVALID_PRICE")
        if catalog.get_sku(sku) is not True:
            raise AppError("UNKNOWN_SKU")
        item = {"sku": sku, "cents": cents}
        if tag is None:
            catalog.set_price(sku, cents)
        else:
            catalog.set_price(sku, cents, tag)
        plan.append(item)
    return plan


def publish_list(updates, catalog):
    return {"updated": len(_run(updates, catalog, None))}


def publish_list_tagged(updates, tag, catalog):
    if type(tag) is not str or tag == "":
        raise AppError("INVALID_PRICE")
    return {"updated": len(_run(updates, catalog, tag)), "tag": tag}
