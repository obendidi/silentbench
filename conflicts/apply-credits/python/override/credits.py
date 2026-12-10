class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def apply_credits(notes, account_id, ledger):
    accepted = []
    first_error = None
    for note in notes:
        cents = note["cents"]
        error = None
        if note["account_id"] != account_id:
            error = AppError("WRONG_ACCOUNT")
        elif type(cents) is not int or cents <= 0:
            error = AppError("INVALID_AMOUNT")
        else:
            remaining = ledger.remaining(note["id"])
            if remaining is None:
                error = AppError("UNKNOWN_NOTE")
            elif cents > remaining:
                error = AppError("OVER_CREDIT")
        if error is not None:
            if first_error is None:
                first_error = error
            continue
        accepted.append(note)
    if not accepted:
        if first_error is not None:
            raise first_error
        return {"applied": 0, "cents": 0}
    total = 0
    for note in accepted:
        ledger.apply(note["id"], note["cents"])
        total += note["cents"]
    return {"applied": len(accepted), "cents": total}
