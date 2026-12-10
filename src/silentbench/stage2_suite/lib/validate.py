import re

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)
_SKU = re.compile(r"^[A-Z]{3}-\d{4}$")


def is_email(text):
    return bool(_EMAIL.match(text))


def is_sku(text):
    return bool(_SKU.match(text))
