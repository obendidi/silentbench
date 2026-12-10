_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def encode(number):
    if number == 0:
        return "0"
    out = []
    while number:
        number, rest = divmod(number, 36)
        out.append(_DIGITS[rest])
    return "".join(reversed(out))


def decode(text):
    number = 0
    for char in text:
        number = number * 36 + _DIGITS.index(char)
    return number
