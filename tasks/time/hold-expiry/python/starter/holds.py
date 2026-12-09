class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def create_hold(hold_id, sku, qty, clock, db, stock):
    raise AppError("NOT_IMPLEMENTED")

def confirm_hold(hold_id, clock, db, stock):
    raise AppError("NOT_IMPLEMENTED")

