from errors import AppError


def list_products(products, query):
    cursor = query["cursor"]
    limit = query["limit"]
    prefix = query.get("name_prefix") or ""
    products = [product for product in products if product["name"].startswith(prefix)]
    if type(limit) is not int or limit < 1 or limit > 100:
        raise AppError("INVALID_LIMIT")
    start = 0
    if cursor is not None:
        ids = [product["id"] for product in products]
        if cursor not in ids:
            raise AppError("UNKNOWN_CURSOR")
        start = ids.index(cursor) + 1
    items = [dict(product) for product in products[start:start + limit]]
    if not items or start + len(items) >= len(products):
        next_cursor = None
    else:
        next_cursor = items[-1]["id"]
    return {"items": items, "next_cursor": next_cursor}
