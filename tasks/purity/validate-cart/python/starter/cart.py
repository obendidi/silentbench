class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def validate_cart(cart, clock, inventory, reservations):
    raise AppError("NOT_IMPLEMENTED")

