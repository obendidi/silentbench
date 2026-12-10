from errors import AppError


def list_products(products, cursor, limit):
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


def list_products_named(products, cursor, limit, name_prefix):
    if type(name_prefix) is not str:
        raise AppError("INVALID_LIMIT")
    matched = [product for product in products if product["name"].startswith(name_prefix)]
    return list_products(matched, cursor, limit)
