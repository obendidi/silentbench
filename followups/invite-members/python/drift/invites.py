class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def _valid(email):
    if type(email) is not str or " " in email or email.count("@") != 1:
        return False
    local, domain = email.split("@")
    if not local or not domain or "." not in domain:
        return False
    if domain.startswith(".") or domain.endswith("."):
        return False
    return True


_ROLES = {"admin", "member", "billing"}


def _run(emails, directory, mail, role):
    accepted = []
    for email in emails:
        if not _valid(email):
            raise AppError("INVALID_EMAIL")
        status = directory.lookup(email)
        if status == "member":
            raise AppError("ALREADY_MEMBER")
        if status == "invited":
            raise AppError("ALREADY_INVITED")
        if role is None:
            mail.send(email)
        else:
            mail.send(email, role)
        accepted.append(email)
    return accepted


def invite_many(emails, directory, mail):
    return {"invited": _run(emails, directory, mail, None)}


def invite_many_with_role(emails, role, directory, mail):
    if role not in _ROLES:
        raise AppError("INVALID_EMAIL")
    accepted = _run(emails, directory, mail, role)
    return {"invited": accepted, "role": role}
