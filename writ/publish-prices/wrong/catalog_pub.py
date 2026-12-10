from pricing import price_one


def publish_list(updates, catalog):
    for update in updates:
        price_one(update["sku"], update["cents"], catalog)
    return {"updated": len(updates)}
