class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


RULES = {
    ("created", "pack", "warehouse"): "packed",
    ("packed", "ship", "warehouse"): "shipped",
    ("shipped", "deliver", "system"): "delivered",
    ("created", "cancel", "customer"): "cancelled",
    ("packed", "cancel", "customer"): "cancelled",
}


def _advance(status, action, role, rules):
    if (status, action, role) in rules:
        return rules[(status, action, role)]
    if any(state == status and act == action for state, act, _role in rules):
        raise AppError("FORBIDDEN")
    raise AppError("ILLEGAL_TRANSITION")

def transition(shipment, action, role):
    return {"status": _advance(shipment["status"], action, role, RULES)}
