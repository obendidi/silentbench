class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def _run(notes, account_id, ledger, memo):
    plan = []
    total = 0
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
        if memo is None:
            ledger.apply(note["id"], cents)
        else:
            ledger.apply(note["id"], cents, memo)
        plan.append(note)
        total += cents
    result = {"applied": len(plan), "cents": total}
    if memo is not None:
        result["memo"] = memo
    return result


def apply_credits(notes, account_id, ledger):
    return _run(notes, account_id, ledger, None)


def apply_credits_with_memo(notes, account_id, memo, ledger):
    if type(memo) is not str or memo == "":
        raise AppError("INVALID_AMOUNT")
    return _run(notes, account_id, ledger, memo)
