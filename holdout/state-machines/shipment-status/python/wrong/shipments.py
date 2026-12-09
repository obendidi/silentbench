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
    for (state, act, _role), dest in rules.items():
        if state == status and act == action:
            return dest
    raise AppError("ILLEGAL_TRANSITION")

def transition(shipment, action, role):
    return {"status": _advance(shipment["status"], action, role, RULES)}
