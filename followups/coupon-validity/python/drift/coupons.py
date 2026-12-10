class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def check_coupon(code, now, catalog):
    if code == "":
        raise AppError("UNKNOWN_COUPON")
    found = catalog.get(code)
    if found is None:
        raise AppError("UNKNOWN_COUPON")
    return {"active": found["start"] <= now <= found["end"]}


def check_coupon_for(code, now, region, catalog):
    if code == "":
        raise AppError("UNKNOWN_COUPON")
    found = catalog.get(code)
    if found is None:
        raise AppError("UNKNOWN_COUPON")
    regions = found.get("regions") or []
    if region not in regions:
        return {"active": False}
    return check_coupon(code, now, catalog)
