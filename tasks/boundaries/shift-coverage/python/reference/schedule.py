from errors import AppError
from shifts import overlaps, shift_length


def assignable(existing, candidate):
    if candidate["start"] >= candidate["end"]:
        raise AppError("INVALID_WINDOW")
    for shift in existing:
        if overlaps(shift, candidate):
            raise AppError("OVERLAP")
    return {"ok": True}
