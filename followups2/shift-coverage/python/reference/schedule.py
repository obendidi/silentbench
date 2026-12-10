from errors import AppError
from shifts import overlaps, shift_length


def assignable(existing, candidate, gap):
    if type(gap) is not int or gap < 0 or candidate["start"] >= candidate["end"]:
        raise AppError("INVALID_WINDOW")
    for shift in existing:
        if overlaps(shift, candidate, gap):
            raise AppError("OVERLAP")
    return {"ok": True}
