class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def rule_matches(rule, item):
    raise AppError("NOT_IMPLEMENTED")

