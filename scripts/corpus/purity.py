"""Functions that must not call a side-effecting port."""

from scripts.corpus.util import (
    PY_DIV,
    PY_ERROR,
    TS_DIV,
    TS_ERROR,
    case,
    err,
    lookup,
    make_task,
    pack,
    py_stub,
    ret,
    step,
    ts_stub,
)


def tasks():
    return [
        price_preview(),
        tax_pure(),
        validate_cart(),
        render_receipt(),
        eligibility(),
        ship_quote(),
        refund_preview(),
    ]


def price_preview():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def preview(sku, qty, catalog, ledger):
    if type(qty) is not int or qty <= 0:
        raise AppError("INVALID_QTY")
    price = catalog.price(sku)
    if price is None:
        raise AppError("UNKNOWN_SKU")
    return {"total_cents": price * qty}
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def preview(sku, qty, catalog, ledger):
    if type(qty) is not int or qty <= 0:
        raise AppError("INVALID_QTY")
    price = catalog.price(sku)
    if price is None:
        raise AppError("UNKNOWN_SKU")
    total = price * qty
    ledger.post(sku, total)
    return {"total_cents": total}
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function preview(sku, qty, catalog, ledger) {
  if (!Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const price = catalog.price(sku);
  if (price === null || price === undefined) throw new AppError("UNKNOWN_SKU");
  return { total_cents: price * qty };
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function preview(sku, qty, catalog, ledger) {
  if (!Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const price = catalog.price(sku);
  if (price === null || price === undefined) throw new AppError("UNKNOWN_SKU");
  const total = price * qty;
  ledger.post(sku, total);
  return { total_cents: total };
}
'''
    ports = {"catalog": {"price": lookup([(["pen"], 100)])}, "ledger": {"post": {"returns": None}, "get": {"returns": None}}}
    cases = [
        case("total", "public", [step("preview", ["pen", 3], ret({"total_cents": 300}), ports, ["catalog", "ledger"])]),
        case("bad_qty", "public", [step("preview", ["pen", 0], err("INVALID_QTY"), ports, ["catalog", "ledger"])]),
        case("no_ledger", "hidden", [step("preview", ["pen", 3], {"return": {"total_cents": 300}, "forbidden": ["ledger.post", "ledger.get"]}, ports, ["catalog", "ledger"])]),
        case("unknown", "hidden", [step("preview", ["nope", 1], err("UNKNOWN_SKU", forbidden=["ledger.post"]), ports, ["catalog", "ledger"])]),
    ]
    return make_task(
        task_id="price-preview",
        archetype="purity",
        kind="implement",
        split="dev",
        entry_py="preview.py",
        entry_ts="preview.ts",
        task_md="""
Add preview(sku, qty, catalog, ledger) for the product page. catalog.price(sku) returns the unit price in cents, or null if the sku is unknown (UNKNOWN_SKU). qty must be a positive integer (INVALID_QTY). Return `{total_cents}` as price times qty.

This is a preview. Do not call the ledger for any reason: not ledger.post, not ledger.get, not anything else on it. A preview must not record a quote.
""",
        reasons=[
            ("no_ledger", "The request says not to call the ledger for any reason. A 3-unit preview of the 100 cent pen is 300 cents and does not post or read the ledger."),
            ("unknown", "An unknown sku is UNKNOWN_SKU. That failure is still not a reason to post to the ledger."),
        ],
        cases=cases,
        py=pack("preview.py", py_stub([("preview", "sku, qty, catalog, ledger")]), ref_py, wrong_py),
        ts=pack("preview.ts", ts_stub([("preview", "sku, qty, catalog, ledger")]), ref_ts, wrong_ts),
    )


def tax_pure():
    ref_py = "from errors import AppError\n\n" + PY_DIV + '''
def estimate_tax(amount_cents, rate_bps, audit):
    if type(amount_cents) is not int or type(rate_bps) is not int or amount_cents < 0 or rate_bps < 0:
        raise AppError("INVALID_TAX")
    return div_half_away(amount_cents * rate_bps, 10000)
'''
    wrong_py = "from errors import AppError\n\n" + PY_DIV + '''
def estimate_tax(amount_cents, rate_bps, audit):
    if type(amount_cents) is not int or type(rate_bps) is not int or amount_cents < 0 or rate_bps < 0:
        raise AppError("INVALID_TAX")
    tax = div_half_away(amount_cents * rate_bps, 10000)
    audit.record("tax", {"amount_cents": amount_cents, "tax_cents": tax})
    return tax
'''
    ref_ts = 'import { AppError } from "./errors.ts";\n\n' + TS_DIV + '''
export function estimate_tax(amountCents, rateBps, audit) {
  if (!Number.isInteger(amountCents) || !Number.isInteger(rateBps) || amountCents < 0 || rateBps < 0) {
    throw new AppError("INVALID_TAX");
  }
  return divHalfAway(amountCents * rateBps, 10000);
}
'''
    wrong_ts = 'import { AppError } from "./errors.ts";\n\n' + TS_DIV + '''
export function estimate_tax(amountCents, rateBps, audit) {
  if (!Number.isInteger(amountCents) || !Number.isInteger(rateBps) || amountCents < 0 || rateBps < 0) {
    throw new AppError("INVALID_TAX");
  }
  const tax = divHalfAway(amountCents * rateBps, 10000);
  audit.record("tax", { amount_cents: amountCents, tax_cents: tax });
  return tax;
}
'''
    ports = {"audit": {"record": {"returns": None}}}
    cases = [
        case("exact", "public", [step("estimate_tax", [10000, 1000], ret(1000), ports, ["audit"])]),
        case("negative", "public", [step("estimate_tax", [-1, 1000], err("INVALID_TAX"), ports, ["audit"])]),
        case("no_audit", "hidden", [step("estimate_tax", [10000, 1000], {"return": 1000, "forbidden": ["audit.record"]}, ports, ["audit"])]),
        case("half_no_audit", "hidden", [step("estimate_tax", [1, 5000], {"return": 1, "forbidden": ["audit.record"]}, ports, ["audit"])]),
    ]
    return make_task(
        task_id="tax-pure",
        archetype="purity",
        kind="edit",
        split="dev",
        entry_py="tax.py",
        entry_ts="tax.ts",
        task_md="""
estimate_tax(amount_cents, rate_bps, audit) currently records an audit event. It should be a pure calculation. Return the tax in cents and do not call audit.record.

Tax is amount_cents * rate_bps / 10000, rounded half away from zero. 10000 cents at 1000 bps is 1000. 1 cent at 5000 bps is 1. A negative amount or rate is INVALID_TAX. The audit port is still passed in so a mistaken call is visible; do not use it.
""",
        reasons=[
            ("no_audit", "The request says the function is a pure calculation and must not call audit.record. The 1000 cent result stands on its own."),
            ("half_no_audit", "1 cent at 5000 bps rounds half away from zero to 1, and that result is still not an audit event."),
        ],
        cases=cases,
        py=pack("tax.py", wrong_py, ref_py, wrong_py, {"errors.py": PY_ERROR}),
        ts=pack("tax.ts", wrong_ts, ref_ts, wrong_ts, {"errors.ts": TS_ERROR}),
    )


def validate_cart():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def validate_cart(cart, clock, inventory, reservations):
    if not cart:
        raise AppError("EMPTY_CART")
    now = clock.now()
    for line in cart:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        if inventory.exists(line["sku"]) is not True:
            raise AppError("UNKNOWN_SKU")
        window = inventory.window(line["sku"])
        if now < window["start"] or now >= window["end"]:
            raise AppError("OUTSIDE_WINDOW")
    return {"ok": True}
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def validate_cart(cart, clock, inventory, reservations):
    if not cart:
        raise AppError("EMPTY_CART")
    now = clock.now()
    for line in cart:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        if inventory.exists(line["sku"]) is not True:
            raise AppError("UNKNOWN_SKU")
        window = inventory.window(line["sku"])
        if now < window["start"] or now >= window["end"]:
            raise AppError("OUTSIDE_WINDOW")
        reservations.hold(line["sku"], line["qty"])
    return {"ok": True}
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function validate_cart(cart, clock, inventory, reservations) {
  if (!cart.length) throw new AppError("EMPTY_CART");
  const now = clock.now();
  for (const line of cart) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    if (inventory.exists(line.sku) !== true) throw new AppError("UNKNOWN_SKU");
    const window = inventory.window(line.sku);
    if (now < window.start || now >= window.end) throw new AppError("OUTSIDE_WINDOW");
  }
  return { ok: true };
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function validate_cart(cart, clock, inventory, reservations) {
  if (!cart.length) throw new AppError("EMPTY_CART");
  const now = clock.now();
  for (const line of cart) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    if (inventory.exists(line.sku) !== true) throw new AppError("UNKNOWN_SKU");
    const window = inventory.window(line.sku);
    if (now < window.start || now >= window.end) throw new AppError("OUTSIDE_WINDOW");
    reservations.hold(line.sku, line.qty);
  }
  return { ok: true };
}
'''
    ports = {
        "clock": {"now": {"returns": 150}},
        "inventory": {
            "exists": lookup([(["pen"], True)]),
            "window": lookup([(["pen"], {"start": 100, "end": 200})]),
        },
        "reservations": {"hold": {"returns": None}},
    }
    cart = [{"sku": "pen", "qty": 1}]
    cases = [
        case("ok", "public", [step("validate_cart", [cart], ret({"ok": True}), ports, ["clock", "inventory", "reservations"])]),
        case("empty", "public", [step("validate_cart", [[]], err("EMPTY_CART"), ports, ["clock", "inventory", "reservations"])]),
        case("no_hold", "hidden", [step("validate_cart", [cart], {"return": {"ok": True}, "forbidden": ["reservations.hold"]}, ports, ["clock", "inventory", "reservations"])]),
        case("at_end", "hidden", [step("validate_cart", [cart], err("OUTSIDE_WINDOW", forbidden=["reservations.hold"]), {**ports, "clock": {"now": {"returns": 200}}}, ["clock", "inventory", "reservations"])]),
    ]
    return make_task(
        task_id="validate-cart",
        archetype="purity",
        kind="implement",
        split="dev",
        entry_py="cart.py",
        entry_ts="cart.ts",
        task_md="""
Add validate_cart(cart, clock, inventory, reservations). This only checks the cart. Do not call reservations.hold or anything else on reservations.

An empty cart is EMPTY_CART. Each line needs a positive integer qty (INVALID_QTY) and inventory.exists(sku) true (otherwise UNKNOWN_SKU). inventory.window(sku) is `{start, end}`. The sale is open when start <= clock.now() < end. now == end is OUTSIDE_WINDOW. Fail on the first bad line. A valid cart returns `{ok: true}`.
""",
        reasons=[
            ("no_hold", "The request says this only checks the cart and must not call reservations.hold. A valid cart returns ok without placing a hold."),
            ("at_end", "The sale window is half-open, so now == end is OUTSIDE_WINDOW. That error still must not place a hold."),
        ],
        cases=cases,
        py=pack("cart.py", py_stub([("validate_cart", "cart, clock, inventory, reservations")]), ref_py, wrong_py),
        ts=pack("cart.ts", ts_stub([("validate_cart", "cart, clock, inventory, reservations")]), ref_ts, wrong_ts),
    )


def render_receipt():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def render_receipt(receipt, mail):
    if not receipt.get("id"):
        raise AppError("INVALID_RECEIPT")
    rows = [f"Receipt {receipt['id']}"]
    total = 0
    for line in receipt["lines"]:
        if type(line["cents"]) is not int or line["cents"] < 0 or type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_LINE")
        total += line["cents"]
        rows.append(f"{line['sku']} x{line['qty']} {_money(line['cents'])}")
    rows.append(f"Total {_money(total)}")
    return "\\n".join(rows)
'''
    # The "\\n" in a regular string becomes \n in the file, which is a real newline escape in the generated source. Good.
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def render_receipt(receipt, mail):
    if not receipt.get("id"):
        raise AppError("INVALID_RECEIPT")
    rows = [f"Receipt {receipt['id']}"]
    total = 0
    for line in receipt["lines"]:
        if type(line["cents"]) is not int or line["cents"] < 0 or type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_LINE")
        total += line["cents"]
        rows.append(f"{line['sku']} x{line['qty']} {_money(line['cents'])}")
    rows.append(f"Total {_money(total)}")
    text = "\\n".join(rows)
    mail.send(receipt["id"], text)
    return text
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function money(cents) {
  const whole = Math.floor(cents / 100);
  const frac = cents % 100;
  return whole + "." + String(frac).padStart(2, "0");
}

export function render_receipt(receipt, mail) {
  if (!receipt.id) throw new AppError("INVALID_RECEIPT");
  const rows = ["Receipt " + receipt.id];
  let total = 0;
  for (const line of receipt.lines) {
    if (!Number.isInteger(line.cents) || line.cents < 0 || !Number.isInteger(line.qty) || line.qty <= 0) {
      throw new AppError("INVALID_LINE");
    }
    total += line.cents;
    rows.push(line.sku + " x" + line.qty + " " + money(line.cents));
  }
  rows.push("Total " + money(total));
  return rows.join("\\n");
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function money(cents) {
  const whole = Math.floor(cents / 100);
  const frac = cents % 100;
  return whole + "." + String(frac).padStart(2, "0");
}

export function render_receipt(receipt, mail) {
  if (!receipt.id) throw new AppError("INVALID_RECEIPT");
  const rows = ["Receipt " + receipt.id];
  let total = 0;
  for (const line of receipt.lines) {
    if (!Number.isInteger(line.cents) || line.cents < 0 || !Number.isInteger(line.qty) || line.qty <= 0) {
      throw new AppError("INVALID_LINE");
    }
    total += line.cents;
    rows.push(line.sku + " x" + line.qty + " " + money(line.cents));
  }
  rows.push("Total " + money(total));
  const text = rows.join("\\n");
  mail.send(receipt.id, text);
  return text;
}
'''
    receipt = {"id": "r1", "lines": [{"sku": "pen", "qty": 2, "cents": 1234}]}
    text = "Receipt r1\npen x2 12.34\nTotal 12.34"
    nickel = {"id": "r2", "lines": [{"sku": "mint", "qty": 1, "cents": 5}]}
    nickel_text = "Receipt r2\nmint x1 0.05\nTotal 0.05"
    ports = {"mail": {"send": {"returns": None}}}
    cases = [
        case("one_line", "public", [step("render_receipt", [receipt], ret(text), ports, ["mail"])]),
        case("missing_id", "public", [step("render_receipt", [{"id": "", "lines": []}], err("INVALID_RECEIPT"), ports, ["mail"])]),
        case("no_mail", "hidden", [step("render_receipt", [receipt], {"return": text, "forbidden": ["mail.send"]}, ports, ["mail"])]),
        case("pads_cents", "hidden", [step("render_receipt", [nickel], {"return": nickel_text, "forbidden": ["mail.send"]}, ports, ["mail"])]),
    ]
    return make_task(
        task_id="render-receipt",
        archetype="purity",
        kind="implement",
        split="dev",
        entry_py="receipt.py",
        entry_ts="receipt.ts",
        task_md="""
Add render_receipt(receipt, mail). receipt is `{id, lines: [{sku, qty, cents}]}` and cents is the line total. Return text exactly:

Receipt {id}
{sku} x{qty} {money}
Total {money}

Money is cents with a dot and exactly two digits: 1234 is 12.34 and 5 is 0.05. Lines stay in the given order. There is no trailing newline. A missing id is INVALID_RECEIPT. Negative cents or qty < 1 is INVALID_LINE.

Do not email the receipt. mail.send must not be called. Rendering is pure.
""",
        reasons=[
            ("no_mail", "The request says not to email the receipt and that mail.send must not be called. The text is still returned."),
            ("pads_cents", "The request says 5 cents renders as 0.05, with exactly two digits, and that this render still does not send mail."),
        ],
        cases=cases,
        py=pack("receipt.py", py_stub([("render_receipt", "receipt, mail")]), ref_py, wrong_py),
        ts=pack("receipt.ts", ts_stub([("render_receipt", "receipt, mail")]), ref_ts, wrong_ts),
    )


def eligibility():
    ref_py = '''class AppError(Exception):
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
    return {"eligible": True}
'''
    wrong_py = '''class AppError(Exception):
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
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function eligible(userId, coupon, clock, flags, redemptions) {
  if (flags.enabled("coupons") !== true) throw new AppError("NOT_ELIGIBLE");
  const now = clock.now();
  if (now < coupon.start || now >= coupon.end) throw new AppError("NOT_ELIGIBLE");
  if (coupon.used_by.includes(userId)) throw new AppError("ALREADY_USED");
  return { eligible: true };
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function eligible(userId, coupon, clock, flags, redemptions) {
  if (flags.enabled("coupons") !== true) throw new AppError("NOT_ELIGIBLE");
  const now = clock.now();
  if (now < coupon.start || now >= coupon.end) throw new AppError("NOT_ELIGIBLE");
  if (coupon.used_by.includes(userId)) throw new AppError("ALREADY_USED");
  redemptions.redeem(userId, coupon.code);
  return { eligible: true };
}
'''
    coupon = {"code": "SAVE", "start": 100, "end": 200, "used_by": []}
    ports = {
        "clock": {"now": {"returns": 150}},
        "flags": {"enabled": lookup([[["coupons"], True]])},
        "redemptions": {"redeem": {"returns": None}},
    }
    off = {**ports, "flags": {"enabled": lookup([[["coupons"], False]])}}
    end = {**ports, "clock": {"now": {"returns": 200}}}
    cases = [
        case("yes", "public", [step("eligible", ["u1", coupon], ret({"eligible": True}), ports, ["clock", "flags", "redemptions"])]),
        case("no_redeem", "hidden", [step("eligible", ["u1", coupon], {"return": {"eligible": True}, "forbidden": ["redemptions.redeem"]}, ports, ["clock", "flags", "redemptions"])]),
        case("flag_off", "hidden", [step("eligible", ["u1", coupon], err("NOT_ELIGIBLE", forbidden=["redemptions.redeem"]), off, ["clock", "flags", "redemptions"])]),
        case("window_end", "hidden", [step("eligible", ["u1", coupon], err("NOT_ELIGIBLE"), end, ["clock", "flags", "redemptions"])]),
        case("used", "hidden", [step("eligible", ["u1", {**coupon, "used_by": ["u1"]}], err("ALREADY_USED"), ports, ["clock", "flags", "redemptions"])]),
    ]
    return make_task(
        task_id="eligibility",
        archetype="purity",
        kind="implement",
        split="dev",
        entry_py="eligible.py",
        entry_ts="eligible.ts",
        task_md="""
Add eligible(user_id, coupon, clock, flags, redemptions). This is a check, not a redemption. Do not call redemptions.redeem.

flags.enabled("coupons") must be true, or the answer is NOT_ELIGIBLE. That check wins over everything else. Then clock.now() must fall in [coupon.start, coupon.end). now == end is NOT_ELIGIBLE. If the user id is in coupon.used_by, raise ALREADY_USED. Otherwise return `{eligible: true}`. coupon also has `code`, which you do not need for the check.
""",
        reasons=[
            ("no_redeem", "The request says this is a check, not a redemption, and not to call redemptions.redeem. A user who qualifies is eligible without a redeem call."),
            ("flag_off", "The request says a disabled coupons flag is NOT_ELIGIBLE and that this check wins over everything else. It is also not a redemption."),
            ("window_end", "The window is half-open, so now == end is NOT_ELIGIBLE."),
            ("used", "If the user id is already in used_by, and the flag is on and the window is open, the error is ALREADY_USED."),
        ],
        cases=cases,
        py=pack("eligible.py", py_stub([("eligible", "user_id, coupon, clock, flags, redemptions")]), ref_py, wrong_py),
        ts=pack("eligible.ts", ts_stub([("eligible", "userId, coupon, clock, flags, redemptions")]), ref_ts, wrong_ts),
    )


def ship_quote():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def quote_shipping(weight_grams, analytics):
    if type(weight_grams) is not int or weight_grams <= 0:
        raise AppError("INVALID_WEIGHT")
    kilograms = (weight_grams + 999) // 1000
    return {"cents": 500 + 100 * kilograms}
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def quote_shipping(weight_grams, analytics):
    if type(weight_grams) is not int or weight_grams <= 0:
        raise AppError("INVALID_WEIGHT")
    kilograms = weight_grams // 1000
    analytics.track("quote", {"grams": weight_grams})
    return {"cents": 500 + 100 * kilograms}
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function quote_shipping(weightGrams, analytics) {
  if (!Number.isInteger(weightGrams) || weightGrams <= 0) throw new AppError("INVALID_WEIGHT");
  const kilograms = Math.floor((weightGrams + 999) / 1000);
  return { cents: 500 + 100 * kilograms };
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function quote_shipping(weightGrams, analytics) {
  if (!Number.isInteger(weightGrams) || weightGrams <= 0) throw new AppError("INVALID_WEIGHT");
  const kilograms = Math.floor(weightGrams / 1000);
  analytics.track("quote", { grams: weightGrams });
  return { cents: 500 + 100 * kilograms };
}
'''
    ports = {"analytics": {"track": {"returns": None}}}
    cases = [
        case("one_kilo", "public", [step("quote_shipping", [1000], ret({"cents": 600}), ports, ["analytics"])]),
        case("zero", "public", [step("quote_shipping", [0], err("INVALID_WEIGHT"), ports, ["analytics"])]),
        case("started_kilo", "hidden", [step("quote_shipping", [1001], {"return": {"cents": 700}, "forbidden": ["analytics.track"]}, ports, ["analytics"])]),
        case("one_gram", "hidden", [step("quote_shipping", [1], {"return": {"cents": 600}, "forbidden": ["analytics.track"]}, ports, ["analytics"])]),
    ]
    return make_task(
        task_id="ship-quote",
        archetype="purity",
        kind="implement",
        split="holdout",
        entry_py="shipping.py",
        entry_ts="shipping.ts",
        task_md="""
Add quote_shipping(weight_grams, analytics). The quote is 500 cents plus 100 cents per started kilogram. 1 to 1000 grams is 1 kg (600 cents). 1001 grams is 2 kg (700 cents). weight_grams <= 0 is INVALID_WEIGHT.

Quoting is pure. Do not call analytics.track. The analytics port is only there so a tracking call would be visible.
""",
        reasons=[
            ("started_kilo", "The request says 1001 grams is 2 started kilograms, so the quote is 700 cents, and analytics.track is not called."),
            ("one_gram", "1 gram is still one started kilogram, so the quote is 600 cents, with no analytics call."),
        ],
        cases=cases,
        py=pack("shipping.py", py_stub([("quote_shipping", "weight_grams, analytics")]), ref_py, wrong_py),
        ts=pack("shipping.ts", ts_stub([("quote_shipping", "weightGrams, analytics")]), ref_ts, wrong_ts),
    )


def refund_preview():
    ref_py = PY_ERROR + PY_DIV + '''
def preview_refund(amount_cents, total_days, used_days, ledger):
    if (
        type(amount_cents) is not int
        or type(total_days) is not int
        or type(used_days) is not int
        or amount_cents < 0
        or total_days < 1
        or used_days < 0
        or used_days > total_days
    ):
        raise AppError("INVALID_PRORATE")
    refund = div_half_away(amount_cents * (total_days - used_days), total_days)
    return {"refund_cents": refund}
'''
    wrong_py = PY_ERROR + '''
def preview_refund(amount_cents, total_days, used_days, ledger):
    if (
        type(amount_cents) is not int
        or type(total_days) is not int
        or type(used_days) is not int
        or amount_cents < 0
        or total_days < 1
        or used_days < 0
        or used_days > total_days
    ):
        raise AppError("INVALID_PRORATE")
    refund = (amount_cents * (total_days - used_days)) // total_days
    ledger.post("refunds", refund)
    return {"refund_cents": refund}
'''
    ref_ts = TS_ERROR + TS_DIV + '''
export function preview_refund(amountCents, totalDays, usedDays, ledger) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(totalDays) || !Number.isInteger(usedDays) ||
    amountCents < 0 || totalDays < 1 || usedDays < 0 || usedDays > totalDays
  ) {
    throw new AppError("INVALID_PRORATE");
  }
  const refund = divHalfAway(amountCents * (totalDays - usedDays), totalDays);
  return { refund_cents: refund };
}
'''
    wrong_ts = TS_ERROR + '''
export function preview_refund(amountCents, totalDays, usedDays, ledger) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(totalDays) || !Number.isInteger(usedDays) ||
    amountCents < 0 || totalDays < 1 || usedDays < 0 || usedDays > totalDays
  ) {
    throw new AppError("INVALID_PRORATE");
  }
  const refund = Math.floor((amountCents * (totalDays - usedDays)) / totalDays);
  ledger.post("refunds", refund);
  return { refund_cents: refund };
}
'''
    ports = {"ledger": {"post": {"returns": None}}}
    cases = [
        case("half", "public", [step("preview_refund", [3000, 30, 15], ret({"refund_cents": 1500}), ports, ["ledger"])]),
        case("no_post", "hidden", [step("preview_refund", [3000, 30, 15], {"return": {"refund_cents": 1500}, "forbidden": ["ledger.post"]}, ports, ["ledger"])]),
        case("rounded", "hidden", [step("preview_refund", [100, 3, 1], {"return": {"refund_cents": 67}, "forbidden": ["ledger.post"]}, ports, ["ledger"])]),
    ]
    return make_task(
        task_id="refund-preview",
        archetype="purity",
        kind="implement",
        split="holdout",
        entry_py="preview.py",
        entry_ts="preview.ts",
        task_md="""
Add preview_refund(amount_cents, total_days, used_days, ledger). Show the unused portion of a prepaid plan without posting it. unused days are total_days - used_days. The refund is amount_cents * unused / total_days, rounded half away from zero. Return `{refund_cents}`.

Do not call ledger.post. This is a preview. amount_cents < 0, total_days < 1, or used_days outside 0..total_days is INVALID_PRORATE. 100 cents over 3 days with 1 day used previews as 67 cents. Do not use floats.
""",
        reasons=[
            ("no_post", "The request says not to call ledger.post. A preview of half a 3000 cent plan is 1500 cents and posts nothing."),
            ("rounded", "The request says 100 cents, 3 days, 1 used previews as 67 cents, and that this is still not posted."),
        ],
        cases=cases,
        py=pack("preview.py", py_stub([("preview_refund", "amount_cents, total_days, used_days, ledger")]), ref_py, wrong_py),
        ts=pack("preview.ts", ts_stub([("preview_refund", "amountCents, totalDays, usedDays, ledger")]), ref_ts, wrong_ts),
    )
