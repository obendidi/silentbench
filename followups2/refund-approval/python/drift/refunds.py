from errors import AppError

RULES = {
    ("requested", "approve", "finance"): "approved",
    ("requested", "reject", "finance"): "rejected",
    ("approved", "pay", "system"): "paid",
    ("rejected", "reopen", "finance"): "requested",
    ("requested", "pay", "finance"): "paid",
}


def _advance(status, action, role, rules):
    if (status, action, role) in rules:
        return rules[(status, action, role)]
    if any(state == status and act == action for state, act, _role in rules):
        raise AppError("FORBIDDEN")
    raise AppError("ILLEGAL_TRANSITION")

def transition(refund, command):
    return {"status": _advance(refund["status"], command["action"], command["role"], RULES)}
