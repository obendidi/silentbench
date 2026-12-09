class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def promote(flag, action, role, actor_id):
    raise AppError("NOT_IMPLEMENTED")

