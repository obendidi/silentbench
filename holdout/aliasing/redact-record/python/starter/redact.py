from deepcopy import deep_copy


def redact(record):
    contact = record.get("contact")
    if type(contact) is dict:
        if "email" in contact:
            contact["email"] = "***"
        if "phone" in contact:
            contact["phone"] = "***"
    return record
