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
}


def _advance(status, action, role, rules):
    for (state, act, _role), dest in rules.items():
        if state == status and act == action:
            return dest
    raise AppError("ILLEGAL_TRANSITION")

def transition(order, action, role):
    return {"status": _advance(order["status"], action, role, RULES)}
