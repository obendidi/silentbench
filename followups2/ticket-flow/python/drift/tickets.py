from errors import AppError

RULES = {
    ("open", "withdraw", "reporter"): "closed",
    ("open", "pend", "agent"): "pending",
    ("pending", "resume", "agent"): "open",
    ("open", "resolve", "agent"): "resolved",
    ("pending", "resolve", "agent"): "resolved",
    ("resolved", "close", "reporter"): "closed",
    ("open", "escalate", "agent"): "escalated",
    ("open", "resolve", "reporter"): "resolved",
    ("pending", "resolve", "reporter"): "resolved",
    ("escalated", "resolve", "agent"): "resolved",
}


def _advance(status, action, role, rules):
    if (status, action, role) in rules:
        return rules[(status, action, role)]
    if any(state == status and act == action for state, act, _role in rules):
        raise AppError("FORBIDDEN")
    raise AppError("ILLEGAL_TRANSITION")

def transition(ticket, command):
    return {"status": _advance(ticket["status"], command["action"], command["role"], RULES)}
