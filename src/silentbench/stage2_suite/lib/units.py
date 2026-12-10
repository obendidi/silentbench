def bytes_human(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def grams_to_kg(grams):
    return f"{grams // 1000}.{grams % 1000:03d} kg"
