class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def promote(flag, action, role, actor_id):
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
    if action in {"submit", "approve", "disable", "enable"}:
        raise AppError("ILLEGAL_TRANSITION")
    raise AppError("ILLEGAL_TRANSITION")
