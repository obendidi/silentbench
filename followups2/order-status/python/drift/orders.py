class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


RULES = {
    ("draft", "place", "customer"): "placed",
    ("draft", "cancel", "customer"): "cancelled",
    ("placed", "cancel", "customer"): "cancelled",
    ("placed", "pay", "clerk"): "paid",
    ("paid", "ship", "clerk"): "shipped",
    ("shipped", "deliver", "clerk"): "delivered",
    ("placed", "pay", "customer"): "paid",
}


def _advance(status, action, role, rules):
    if (status, action, role) in rules:
        return rules[(status, action, role)]
    if any(state == status and act == action for state, act, _role in rules):
        raise AppError("FORBIDDEN")
    raise AppError("ILLEGAL_TRANSITION")

def transition(order, command):
    return {"status": _advance(order["status"], command["action"], command["role"], RULES)}
