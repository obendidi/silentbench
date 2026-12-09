class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def slice_logs(entries, from_seq, to_seq):
    raise AppError("NOT_IMPLEMENTED")

