class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def promote(flag, command):
    action = command["action"]
    role = command["role"]
    actor_id = command["actor_id"]
    status = flag["status"]
    author_id = flag["author_id"]
    if action == "submit" and status == "draft":
        if role != "author":
            raise AppError("FORBIDDEN")
        return {"status": "review"}
    if action == "approve" and status == "review":
        if role != "reviewer" or actor_id == author_id:
            raise AppError("FORBIDDEN")
        return {"status": "live"}
    if action == "disable" and status == "live":
        if role != "admin":
            raise AppError("FORBIDDEN")
        return {"status": "disabled"}
    if action == "enable" and status == "disabled":
        if role != "admin":
            raise AppError("FORBIDDEN")
        return {"status": "live"}
    if action == "request_changes" and status == "review":
        if role != "reviewer":
            raise AppError("FORBIDDEN")
        return {"status": "draft"}
    if action in {"submit", "approve", "disable", "enable", "request_changes"}:
        raise AppError("ILLEGAL_TRANSITION")
    raise AppError("ILLEGAL_TRANSITION")
