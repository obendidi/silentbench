class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


RULES = {
    ("draft", "issue", "clerk"): "issued",
    ("draft", "void", "clerk"): "void",
    ("issued", "pay", "system"): "paid",
    ("issued", "void", "clerk"): "void",
    ("issued", "write_off", "clerk"): "written_off",
    ("issued", "pay", "clerk"): "paid",
}


def _advance(status, action, role, rules):
    if (status, action, role) in rules:
        return rules[(status, action, role)]
    if any(state == status and act == action for state, act, _role in rules):
        raise AppError("FORBIDDEN")
    raise AppError("ILLEGAL_TRANSITION")

def transition(invoice, command):
    return {"status": _advance(invoice["status"], command["action"], command["role"], RULES)}
