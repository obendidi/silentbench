class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def check_coupon(code, now, region, catalog):
    if code == "":
        raise AppError("UNKNOWN_COUPON")
    found = catalog.get(code)
    if found is None:
        raise AppError("UNKNOWN_COUPON")
    active = found["start"] <= now <= found["end"]
    if region:
        regions = found.get("regions") or []
        if region not in regions:
            active = False
    return {"active": active}
