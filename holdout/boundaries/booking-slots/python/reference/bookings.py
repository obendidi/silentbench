from errors import AppError
from slots import overlaps, slot_length


def can_book(existing, request):
    if request["start"] >= request["end"]:
        raise AppError("INVALID_SLOT")
    for slot in existing:
        if overlaps(slot, request):
            raise AppError("OVERLAP")
    return {"ok": True}
