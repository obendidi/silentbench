from errors import AppError


def decide(request, action, role, actor_id):
    if request["status"] != "pending":
        raise AppError("ILLEGAL_TRANSITION")
    if action not in {"approve", "deny"}:
        raise AppError("ILLEGAL_TRANSITION")
    if role != "approver" or actor_id == request["requester_id"]:
        raise AppError("FORBIDDEN")
    return {"status": "approved" if action == "approve" else "denied"}
