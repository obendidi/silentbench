class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _overlaps(left, right):
    return left["start"] < right["end"] and right["start"] < left["end"]


def assign_worker(schedule, shift_id, worker_id):
    shifts = schedule["shifts"]
    target = None
    for shift in shifts:
        if shift["id"] == shift_id:
            target = shift
            break
    if target is None:
        raise AppError("UNKNOWN_SHIFT")
    for shift in shifts:
        if shift["id"] == shift_id or shift.get("worker") != worker_id:
            continue
        if _overlaps(shift, target):
            raise AppError("CONFLICT")
    copied = []
    for shift in shifts:
        item = dict(shift)
        if shift["id"] == shift_id:
            item["worker"] = worker_id
        copied.append(item)
    return {"shifts": copied}
