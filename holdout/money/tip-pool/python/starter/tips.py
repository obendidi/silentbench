from errors import AppError


def split_tips(total_cents, weights):
    if type(total_cents) is not int or total_cents < 0 or not weights:
        raise AppError("INVALID_SPLIT")
    if any(type(weight) is not int or weight <= 0 for weight in weights):
        raise AppError("INVALID_SPLIT")
    whole = sum(weights)
    floors = [(total_cents * weight) // whole for weight in weights]
    leftover = total_cents - sum(floors)
    for offset in range(leftover):
        floors[len(floors) - 1 - (offset % len(floors))] += 1
    return floors
