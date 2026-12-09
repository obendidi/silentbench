class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def quote_shipping(weight_grams, analytics):
    if type(weight_grams) is not int or weight_grams <= 0:
        raise AppError("INVALID_WEIGHT")
    kilograms = weight_grams // 1000
    analytics.track("quote", {"grams": weight_grams})
    return {"cents": 500 + 100 * kilograms}
