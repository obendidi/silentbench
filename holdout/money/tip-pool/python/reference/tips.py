from errors import AppError


def split_tips(total_cents, weights):
    if type(total_cents) is not int or total_cents < 0 or not weights:
        raise AppError("INVALID_SPLIT")
    if any(type(weight) is not int or weight <= 0 for weight in weights):
        raise AppError("INVALID_SPLIT")
    whole = sum(weights)
    floors = []
    remainders = []
    for weight in weights:
        raw = total_cents * weight
        floors.append(raw // whole)
        remainders.append(raw % whole)
    leftover = total_cents - sum(floors)
    order = sorted(range(len(weights)), key=lambda index: (-remainders[index], index))
    for index in order[:leftover]:
        floors[index] += 1
    return floors
