from deepcopy import deep_copy


def redact(record):
    out = deep_copy(record)
    contact = out.get("contact")
    if type(contact) is dict:
        if "email" in contact:
            contact["email"] = "***"
        if "phone" in contact:
            contact["phone"] = "***"
    return out
