class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def post_journal(entries, ledger):
    if not entries:
        raise AppError("EMPTY_JOURNAL")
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
        ledger.post(entry["account"], amount_debit, amount_credit)
        debit += amount_debit
        credit += amount_credit
    if debit != credit:
        raise AppError("UNBALANCED")
    return {"posted": len(entries)}
