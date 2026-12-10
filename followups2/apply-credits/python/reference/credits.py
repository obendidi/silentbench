class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def apply_credits(notes, account_id, memo, ledger):
    if type(memo) is not str or memo == "":
        raise AppError("INVALID_AMOUNT")
    plan = []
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
        plan.append(note)
    total = 0
    for note in plan:
        ledger.apply(note["id"], note["cents"], memo)
        total += note["cents"]
    return {"applied": len(plan), "cents": total, "memo": memo}
