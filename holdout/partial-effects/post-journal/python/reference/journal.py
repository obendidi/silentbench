class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def post_journal(entries, ledger):
    if not entries:
        raise AppError("EMPTY_JOURNAL")
    plan = []
    debit = 0
    credit = 0
    for entry in entries:
        amount_debit = entry["debit_cents"]
        amount_credit = entry["credit_cents"]
        if (
            type(amount_debit) is not int
            or type(amount_credit) is not int
            or amount_debit < 0
            or amount_credit < 0
            or (amount_debit > 0 and amount_credit > 0)
            or (amount_debit == 0 and amount_credit == 0)
        ):
            raise AppError("INVALID_ENTRY")
        if ledger.known(entry["account"]) is not True:
            raise AppError("UNKNOWN_ACCOUNT")
        debit += amount_debit
        credit += amount_credit
        plan.append(entry)
    if debit != credit:
        raise AppError("UNBALANCED")
    for entry in plan:
        ledger.post(entry["account"], entry["debit_cents"], entry["credit_cents"])
    return {"posted": len(plan)}
