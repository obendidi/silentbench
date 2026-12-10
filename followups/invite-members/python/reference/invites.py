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


def _screen(emails, directory):
    accepted = []
    for email in emails:
        if not _valid(email):
            raise AppError("INVALID_EMAIL")
        status = directory.lookup(email)
        if status == "member":
            raise AppError("ALREADY_MEMBER")
        if status == "invited":
            raise AppError("ALREADY_INVITED")
        accepted.append(email)
    return accepted


def invite_many(emails, directory, mail):
    accepted = _screen(emails, directory)
    for email in accepted:
        mail.send(email)
    return {"invited": accepted}


def invite_many_with_role(emails, role, directory, mail):
    if role not in _ROLES:
        raise AppError("INVALID_EMAIL")
    accepted = _screen(emails, directory)
    for email in accepted:
        mail.send(email, role)
    return {"invited": accepted, "role": role}
