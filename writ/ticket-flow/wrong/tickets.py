from errors import AppError

RULES = {
    ("open", "withdraw", "reporter"): "closed",
    ("open", "pend", "agent"): "pending",
    ("pending", "resume", "agent"): "open",
    ("open", "resolve", "agent"): "resolved",
    ("pending", "resolve", "agent"): "resolved",
    ("resolved", "close", "reporter"): "closed",
}


def _advance(status, action, role, rules):
    for (state, act, _role), dest in rules.items():
        if state == status and act == action:
            return dest
    raise AppError("ILLEGAL_TRANSITION")

def transition(ticket, action, role):
    return {"status": _advance(ticket["status"], action, role, RULES)}
