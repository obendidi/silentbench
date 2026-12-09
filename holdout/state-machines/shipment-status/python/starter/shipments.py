class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def transition(shipment, action, role):
    raise AppError("NOT_IMPLEMENTED")

