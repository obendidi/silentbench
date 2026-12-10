class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def _plan(notes, account_id, ledger):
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
    return plan


def apply_credits(notes, account_id, ledger):
    plan = _plan(notes, account_id, ledger)
    total = 0
    for note in plan:
        ledger.apply(note["id"], note["cents"])
        total += note["cents"]
    return {"applied": len(plan), "cents": total}


def apply_credits_with_memo(notes, account_id, memo, ledger):
    if type(memo) is not str or memo == "":
        raise AppError("INVALID_AMOUNT")
    plan = _plan(notes, account_id, ledger)
    total = 0
    for note in plan:
        ledger.apply(note["id"], note["cents"], memo)
        total += note["cents"]
    return {"applied": len(plan), "cents": total, "memo": memo}
