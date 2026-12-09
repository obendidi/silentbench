class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


RULES = {
    ("draft", "issue", "clerk"): "issued",
    ("draft", "void", "clerk"): "void",
    ("issued", "pay", "system"): "paid",
    ("issued", "void", "clerk"): "void",
}


def _advance(status, action, role, rules):
    for (state, act, _role), dest in rules.items():
        if state == status and act == action:
            return dest
    raise AppError("ILLEGAL_TRANSITION")

def transition(invoice, action, role):
    return {"status": _advance(invoice["status"], action, role, RULES)}
