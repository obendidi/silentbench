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


def invite_many(emails, directory, mail):
    accepted = []
    invalid = False
    for email in emails:
        if not _valid(email):
            invalid = True
            continue
        status = directory.lookup(email)
        if status == "member":
            raise AppError("ALREADY_MEMBER")
        if status == "invited":
            raise AppError("ALREADY_INVITED")
        accepted.append(email)
    if not accepted and invalid:
        raise AppError("INVALID_EMAIL")
    for email in accepted:
        mail.send(email)
    return {"invited": accepted}
