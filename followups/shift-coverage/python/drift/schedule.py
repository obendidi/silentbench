from errors import AppError
from shifts import overlaps, shift_length


def assignable(existing, candidate):
    if candidate["start"] >= candidate["end"]:
        raise AppError("INVALID_WINDOW")
    for shift in existing:
        if overlaps(shift, candidate):
            raise AppError("OVERLAP")
    return {"ok": True}


def assignable_role(existing, candidate, role):
    if type(role) is not str or role == "":
        raise AppError("INVALID_WINDOW")
    assignable(existing, candidate)
    return {"ok": True, "role": role}
