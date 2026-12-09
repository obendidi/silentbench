class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def post_journal(entries, ledger):
    raise AppError("NOT_IMPLEMENTED")

