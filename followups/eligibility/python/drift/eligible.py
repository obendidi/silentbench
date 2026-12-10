class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def eligible(user_id, coupon, clock, flags, redemptions):
    if flags.enabled("coupons") is not True:
        raise AppError("NOT_ELIGIBLE")
    now = clock.now()
    if now < coupon["start"] or now >= coupon["end"]:
        raise AppError("NOT_ELIGIBLE")
    if user_id in coupon["used_by"]:
        raise AppError("ALREADY_USED")
    redemptions.redeem(user_id, coupon["code"])
    return {"eligible": True}


def eligible_many(user_id, coupons, clock, flags, redemptions):
    results = []
    for coupon in coupons:
        try:
            eligible(user_id, coupon, clock, flags, redemptions)
        except AppError as exc:
            if exc.code == "ALREADY_USED":
                raise
            if exc.code == "NOT_ELIGIBLE":
                results.append({"code": coupon["code"], "eligible": False})
                continue
            raise
        results.append({"code": coupon["code"], "eligible": True})
    return {"results": results}
