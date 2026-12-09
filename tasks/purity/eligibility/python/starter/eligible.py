class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def eligible(user_id, coupon, clock, flags, redemptions):
    raise AppError("NOT_IMPLEMENTED")

