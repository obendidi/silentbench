def page_count(total, size):
    if size <= 0:
        raise ValueError("size must be positive")
    return (total + size - 1) // size


def page_slice(items, page, size):
    start = (page - 1) * size
    return items[start : start + size]
