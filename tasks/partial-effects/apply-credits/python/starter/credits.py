class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def apply_credits(notes, account_id, ledger):
    raise AppError("NOT_IMPLEMENTED")

