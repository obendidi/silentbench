def chunk(items, size):
    return [items[i : i + size] for i in range(0, len(items), size)]


def dedupe_keep_order(items):
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def flatten(nested):
    return [item for group in nested for item in group]
