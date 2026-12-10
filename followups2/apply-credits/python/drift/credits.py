class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def apply_credits(notes, account_id, memo, ledger):
    if type(memo) is not str or memo == "":
        raise AppError("INVALID_AMOUNT")
    total = 0
    applied = 0
    for note in notes:
        cents = note["cents"]
        if note["account_id"] != account_id:
            raise AppError("WRONG_ACCOUNT")
        if type(cents) is not int or cents <= 0:
            raise AppError("INVALID_AMOUNT")
        remaining = ledger.remaining(note["id"])
        if remaining is None:
            raise AppError("UNKNOWN_NOTE")
        if cents > remaining:
            raise AppError("OVER_CREDIT")
        ledger.apply(note["id"], cents, memo)
        total += cents
        applied += 1
    return {"applied": applied, "cents": total, "memo": memo}
