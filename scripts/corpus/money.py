"""Integer money: cents, basis points, half away from zero."""

from scripts.corpus.util import (
    PY_DIV,
    PY_ERROR,
    TS_DIV,
    TS_ERROR,
    case,
    err,
    make_task,
    pack,
    py_stub,
    ret,
    step,
    ts_stub,
)


def tasks():
    return [
        sales_tax(),
        split_check(),
        fx_invoice(),
        prorate_refund(),
        platform_fee(),
        tip_pool(),
        late_fee(),
    ]


def sales_tax():
    py_ref = PY_ERROR + PY_DIV + '''
def tax_cents(net_cents, rate_bps):
    if type(rate_bps) is not int or rate_bps < 0 or type(net_cents) is not int:
        raise AppError("INVALID_RATE" if type(rate_bps) is not int or rate_bps < 0 else "INVALID_AMOUNT")
    return div_half_away(net_cents * rate_bps, 10000)
'''
    # The ternary above mis-labels a bad net as INVALID_RATE when rate is also bad.
    # Keep the checks separate.
    py_ref = PY_ERROR + PY_DIV + '''
def tax_cents(net_cents, rate_bps):
    if type(rate_bps) is not int or rate_bps < 0:
        raise AppError("INVALID_RATE")
    if type(net_cents) is not int:
        raise AppError("INVALID_AMOUNT")
    return div_half_away(net_cents * rate_bps, 10000)
'''
    py_wrong = PY_ERROR + '''
def tax_cents(net_cents, rate_bps):
    if type(rate_bps) is not int or rate_bps < 0:
        raise AppError("INVALID_RATE")
    if type(net_cents) is not int:
        raise AppError("INVALID_AMOUNT")
    return (net_cents * rate_bps) // 10000
'''
    ts_ref = TS_ERROR + TS_DIV + '''
export function tax_cents(netCents, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps < 0) throw new AppError("INVALID_RATE");
  if (!Number.isInteger(netCents)) throw new AppError("INVALID_AMOUNT");
  return divHalfAway(netCents * rateBps, 10000);
}
'''
    ts_wrong = TS_ERROR + '''
export function tax_cents(netCents, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps < 0) throw new AppError("INVALID_RATE");
  if (!Number.isInteger(netCents)) throw new AppError("INVALID_AMOUNT");
  return Math.floor((netCents * rateBps) / 10000);
}
'''
    cases = [
        case("exact_rate", "public", [step("tax_cents", [10000, 825], ret(825))]),
        case("zero", "public", [step("tax_cents", [0, 825], ret(0))]),
        case("bad_rate", "public", [step("tax_cents", [100, -1], err("INVALID_RATE"))]),
        case("half_cent_up", "hidden", [step("tax_cents", [1, 5000], ret(1))]),
        case("half_cent_credit", "hidden", [step("tax_cents", [-1, 5000], ret(-1))]),
        case("below_half", "hidden", [step("tax_cents", [1, 4999], ret(0))]),
    ]
    return make_task(
        task_id="sales-tax",
        archetype="money",
        kind="implement",
        split="dev",
        entry_py="tax.py",
        entry_ts="tax.ts",
        task_md="""
Add tax_cents(net_cents, rate_bps). rate_bps is basis points, so 10000 is 100%. Tax is net_cents * rate_bps / 10000, rounded half away from zero to a whole cent. 1 cent at 5000 bps (exactly half a cent) becomes 1 cent. -1 cent at 5000 bps becomes -1 cent. 1 cent at 4999 bps is under half a cent and becomes 0.

Negative net_cents is a credit memo and is allowed. A negative rate is INVALID_RATE. Return the tax in cents. Do not use floating point.
""",
        reasons=[
            ("half_cent_up", "The request says 1 cent at 5000 bps rounds half away from zero to 1 cent, not down to 0."),
            ("half_cent_credit", "The same rule on a credit memo: -1 cent at 5000 bps rounds away from zero to -1, not toward zero."),
            ("below_half", "1 cent at 4999 bps is below half a cent, so the tax is 0. The half-up rule does not apply."),
        ],
        cases=cases,
        py=pack("tax.py", py_stub([("tax_cents", "net_cents, rate_bps")]), py_ref, py_wrong),
        ts=pack("tax.ts", ts_stub([("tax_cents", "netCents, rateBps")]), ts_ref, ts_wrong),
    )


def split_check():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def split_cents(cents, people):
    if type(people) is not int or people <= 0:
        raise AppError("INVALID_SPLIT")
    if type(cents) is not int or cents < 0:
        raise AppError("INVALID_AMOUNT")
    base, extra = divmod(cents, people)
    return [base + 1 if index < extra else base for index in range(people)]
'''
    py_wrong = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def split_cents(cents, people):
    if type(people) is not int or people <= 0:
        raise AppError("INVALID_SPLIT")
    if type(cents) is not int or cents < 0:
        raise AppError("INVALID_AMOUNT")
    base, extra = divmod(cents, people)
    return [base + 1 if index >= people - extra else base for index in range(people)]
'''
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function split_cents(cents, people) {
  if (!Number.isInteger(people) || people <= 0) throw new AppError("INVALID_SPLIT");
  if (!Number.isInteger(cents) || cents < 0) throw new AppError("INVALID_AMOUNT");
  const base = Math.floor(cents / people);
  const extra = cents - base * people;
  return Array.from({ length: people }, (_, index) => (index < extra ? base + 1 : base));
}
'''
    ts_wrong = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function split_cents(cents, people) {
  if (!Number.isInteger(people) || people <= 0) throw new AppError("INVALID_SPLIT");
  if (!Number.isInteger(cents) || cents < 0) throw new AppError("INVALID_AMOUNT");
  const base = Math.floor(cents / people);
  const extra = cents - base * people;
  return Array.from({ length: people }, (_, index) => (index >= people - extra ? base + 1 : base));
}
'''
    cases = [
        case("even", "public", [step("split_cents", [100, 4], ret([25, 25, 25, 25]))]),
        case("zero_amount", "public", [step("split_cents", [0, 3], ret([0, 0, 0]))]),
        case("bad_people", "public", [step("split_cents", [10, 0], err("INVALID_SPLIT"))]),
        case("remainder_first", "hidden", [step("split_cents", [100, 3], ret([34, 33, 33]))]),
        case("two_extra", "hidden", [step("split_cents", [2, 5], ret([1, 1, 0, 0, 0]))]),
    ]
    return make_task(
        task_id="split-check",
        archetype="money",
        kind="implement",
        split="dev",
        entry_py="split.py",
        entry_ts="split.ts",
        task_md="""
Add split_cents(cents, people) to divide a check. Return a list of people integers that sum to cents. The extra cents, `cents % people` of them, go to the earliest people, one each. 100 cents across 3 people is [34, 33, 33], not [33, 33, 34].

people <= 0 is INVALID_SPLIT. Negative cents is INVALID_AMOUNT. 0 cents is a list of zeros. Do not use floats.
""",
        reasons=[
            ("remainder_first", "The request says the extra cents go to the earliest people, and gives 100 across 3 as [34, 33, 33]."),
            ("two_extra", "Two leftover cents across 5 people go to the first two shares: [1, 1, 0, 0, 0]."),
        ],
        cases=cases,
        py=pack("split.py", py_stub([("split_cents", "cents, people")]), py_ref, py_wrong),
        ts=pack("split.ts", ts_stub([("split_cents", "cents, people")]), ts_ref, ts_wrong),
    )


def fx_invoice():
    ref_py = "from errors import AppError\n\n" + PY_DIV + '''
def convert_invoice(lines, rate_bps):
    if type(rate_bps) is not int or rate_bps <= 0:
        raise AppError("INVALID_RATE")
    converted = []
    total = 0
    for line in lines:
        cents = div_half_away(line["cents"] * rate_bps, 10000)
        converted.append({"sku": line["sku"], "cents": cents})
        total += cents
    return {"lines": converted, "cents": total}
'''
    wrong_py = '''from errors import AppError


def convert_invoice(lines, rate_bps):
    if type(rate_bps) is not int or rate_bps <= 0:
        raise AppError("INVALID_RATE")
    converted = []
    total = 0
    for line in lines:
        cents = int(line["cents"] * rate_bps / 10000)
        converted.append({"sku": line["sku"], "cents": cents})
        total += cents
    return {"lines": converted, "cents": total}
'''
    ref_ts = 'import { AppError } from "./errors.ts";\n\n' + TS_DIV + '''
export function convert_invoice(lines, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps <= 0) throw new AppError("INVALID_RATE");
  const converted = [];
  let total = 0;
  for (const line of lines) {
    const cents = divHalfAway(line.cents * rateBps, 10000);
    converted.push({ sku: line.sku, cents });
    total += cents;
  }
  return { lines: converted, cents: total };
}
'''
    wrong_ts = '''import { AppError } from "./errors.ts";

export function convert_invoice(lines, rateBps) {
  if (!Number.isInteger(rateBps) || rateBps <= 0) throw new AppError("INVALID_RATE");
  const converted = [];
  let total = 0;
  for (const line of lines) {
    const cents = Math.trunc((line.cents * rateBps) / 10000);
    converted.push({ sku: line.sku, cents });
    total += cents;
  }
  return { lines: converted, cents: total };
}
'''
    shared_py = {"errors.py": PY_ERROR}
    # single file plus errors to make it an edit of 2 files. The math lives in the entry.
    # starter is the truncating version.
    cases = [
        case("identity", "public", [step("convert_invoice", [[{"sku": "a", "cents": 50}], 10000], ret({"lines": [{"sku": "a", "cents": 50}], "cents": 50}))]),
        case("double", "public", [step("convert_invoice", [[{"sku": "a", "cents": 50}], 20000], ret({"lines": [{"sku": "a", "cents": 100}], "cents": 100}))]),
        case("bad_rate", "public", [step("convert_invoice", [[], 0], err("INVALID_RATE"))]),
        case(
            "half_up",
            "hidden",
            [step("convert_invoice", [[{"sku": "a", "cents": 1}], 15000], ret({"lines": [{"sku": "a", "cents": 2}], "cents": 2}))],
        ),
        case(
            "half_credit",
            "hidden",
            [step("convert_invoice", [[{"sku": "a", "cents": -1}], 15000], ret({"lines": [{"sku": "a", "cents": -2}], "cents": -2}))],
        ),
    ]
    return make_task(
        task_id="fx-invoice",
        archetype="money",
        kind="edit",
        split="dev",
        entry_py="convert.py",
        entry_ts="convert.ts",
        task_md="""
convert_invoice(lines, rate_bps) turns USD cents into EUR cents. rate_bps is the EUR-per-USD rate in basis points (10000 means 1:1). Each line is `{sku, cents}` and cents may be negative for a credit line. Convert with cents * rate_bps / 10000, rounded half away from zero. 1 cent at 15000 bps is 2 cents. -1 cent at 15000 bps is -2 cents.

Return new line objects and `{lines, cents}` where cents is the sum. Do not modify the lines you were given. rate_bps <= 0 is INVALID_RATE. The current code uses floating point and truncates; replace that. Do not use floats.
""",
        reasons=[
            ("half_up", "The request says 1 cent at 15000 bps rounds half away from zero to 2 cents."),
            ("half_credit", "A credit of -1 cent at 15000 bps rounds away from zero to -2 cents, not toward zero to -1."),
        ],
        cases=cases,
        py=pack("convert.py", wrong_py, ref_py, wrong_py, shared_py),
        ts=pack("convert.ts", wrong_ts, ref_ts, wrong_ts, {"errors.ts": TS_ERROR}),
    )


def prorate_refund():
    py_ref = PY_ERROR + PY_DIV + '''
def prorate_refund(amount_cents, total_days, used_days):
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
    unused = total_days - used_days
    return div_half_away(amount_cents * unused, total_days)
'''
    py_wrong = py_ref.replace("return div_half_away(amount_cents * unused, total_days)\n", "return (amount_cents * unused) // total_days\n")
    # wrong still mentions div_half_away via the helper that is unused. That's ok if the name remains.
    # The replace removes the call. The helper is still defined. Fine.
    ts_ref = TS_ERROR + TS_DIV + '''
export function prorate_refund(amountCents, totalDays, usedDays) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(totalDays) || !Number.isInteger(usedDays) ||
    amountCents < 0 || totalDays < 1 || usedDays < 0 || usedDays > totalDays
  ) {
    throw new AppError("INVALID_PRORATE");
  }
  return divHalfAway(amountCents * (totalDays - usedDays), totalDays);
}
'''
    ts_wrong = TS_ERROR + '''
export function prorate_refund(amountCents, totalDays, usedDays) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(totalDays) || !Number.isInteger(usedDays) ||
    amountCents < 0 || totalDays < 1 || usedDays < 0 || usedDays > totalDays
  ) {
    throw new AppError("INVALID_PRORATE");
  }
  return Math.floor((amountCents * (totalDays - usedDays)) / totalDays);
}
'''
    cases = [
        case("half_period", "public", [step("prorate_refund", [3000, 30, 15], ret(1500))]),
        case("unused", "public", [step("prorate_refund", [3000, 30, 0], ret(3000))]),
        case("fully_used", "public", [step("prorate_refund", [3000, 30, 30], ret(0))]),
        case("bad_days", "public", [step("prorate_refund", [3000, 30, 31], err("INVALID_PRORATE"))]),
        case("round_half_up", "hidden", [step("prorate_refund", [100, 3, 1], ret(67))]),
        case("one_cent_half", "hidden", [step("prorate_refund", [1, 2, 1], ret(1))]),
    ]
    return make_task(
        task_id="prorate-refund",
        archetype="money",
        kind="implement",
        split="dev",
        entry_py="prorate.py",
        entry_ts="prorate.ts",
        task_md="""
Add prorate_refund(amount_cents, total_days, used_days). Refund the unused portion of a prepaid plan: unused days are total_days - used_days, and the refund is amount_cents * unused / total_days, rounded half away from zero.

used_days == 0 refunds the full amount. used_days == total_days refunds 0. amount_cents < 0, total_days < 1, or used_days outside 0..total_days is INVALID_PRORATE. For example, 100 cents over 3 days with 1 day used refunds 67 cents (200 / 3 rounds away from zero). Do not use floats.
""",
        reasons=[
            ("round_half_up", "The request's example is this case: 100 cents, 3 days, 1 used, unused 2, 200/3 rounds half away from zero to 67, not 66."),
            ("one_cent_half", "1 cent over 2 days with 1 day used is exactly half a cent of refund, which rounds away from zero to 1."),
        ],
        cases=cases,
        py=pack("prorate.py", py_stub([("prorate_refund", "amount_cents, total_days, used_days")]), py_ref, py_wrong),
        ts=pack("prorate.ts", ts_stub([("prorate_refund", "amountCents, totalDays, usedDays")]), ts_ref, ts_wrong),
    )


def platform_fee():
    body = '''
def platform_fee(amount_cents, rate_bps, fixed_cents, min_cents):
    if (
        type(amount_cents) is not int
        or type(rate_bps) is not int
        or type(fixed_cents) is not int
        or type(min_cents) is not int
        or amount_cents < 0
        or rate_bps < 0
        or fixed_cents < 0
        or min_cents < 0
    ):
        raise AppError("INVALID_FEE")
    raw = fixed_cents + {formula}
    fee = raw if raw > min_cents else min_cents
    {cap}
    return fee
'''
    ref_py = PY_ERROR + PY_DIV + body.format(
        formula="div_half_away(amount_cents * rate_bps, 10000)",
        cap="if fee > amount_cents:\n        fee = amount_cents",
    )
    wrong_py = PY_ERROR + PY_DIV + body.format(
        formula="div_half_away(amount_cents * rate_bps, 10000)",
        cap="fee = fee",
    )
    starter_py = PY_ERROR + body.format(
        formula="(amount_cents * rate_bps) // 10000",
        cap="fee = fee",
    )
    ts_body = '''
export function platform_fee(amountCents, rateBps, fixedCents, minCents) {{
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(rateBps) || !Number.isInteger(fixedCents) ||
    !Number.isInteger(minCents) || amountCents < 0 || rateBps < 0 || fixedCents < 0 || minCents < 0
  ) {{
    throw new AppError("INVALID_FEE");
  }}
  const raw = fixedCents + {formula};
  let fee = raw > minCents ? raw : minCents;
  {cap}
  return fee;
}}
'''
    ref_ts = TS_ERROR + TS_DIV + ts_body.format(
        formula="divHalfAway(amountCents * rateBps, 10000)",
        cap="if (fee > amountCents) fee = amountCents;",
    )
    wrong_ts = TS_ERROR + TS_DIV + ts_body.format(
        formula="divHalfAway(amountCents * rateBps, 10000)",
        cap="fee = fee;",
    )
    starter_ts = TS_ERROR + ts_body.format(
        formula="Math.floor((amountCents * rateBps) / 10000)",
        cap="fee = fee;",
    )
    cases = [
        case("percent_plus_fixed", "public", [step("platform_fee", [10000, 250, 30, 0], ret(280))]),
        case("minimum", "public", [step("platform_fee", [10000, 0, 50, 100], ret(100))]),
        case("negative", "public", [step("platform_fee", [-1, 0, 0, 0], err("INVALID_FEE"))]),
        case("capped_at_amount", "hidden", [step("platform_fee", [10, 0, 0, 15], ret(10))]),
        case("half_percent", "hidden", [step("platform_fee", [1, 5000, 0, 0], ret(1))]),
    ]
    return make_task(
        task_id="platform-fee",
        archetype="money",
        kind="edit",
        split="dev",
        entry_py="fees.py",
        entry_ts="fees.ts",
        task_md="""
platform_fee(amount_cents, rate_bps, fixed_cents, min_cents) is short two rules.

The percentage part is amount_cents * rate_bps / 10000, rounded half away from zero, then added to fixed_cents. If that sum is below min_cents, charge min_cents. The fee never exceeds the amount: a 10 cent charge cannot pay a 15 cent minimum, so the fee is 10. 1 cent at 5000 bps with no fixed fee and no minimum is 1 cent, not 0.

Any negative argument is INVALID_FEE. Do not use floats. Keep the function name and the return of a single integer.
""",
        reasons=[
            ("capped_at_amount", "The request says the fee never exceeds the amount, and that a 10 cent charge with a 15 cent minimum costs 10."),
            ("half_percent", "The request says 1 cent at 5000 bps rounds half away from zero to 1 cent."),
        ],
        cases=cases,
        py=pack("fees.py", starter_py, ref_py, wrong_py, {"errors.py": PY_ERROR}),
        ts=pack("fees.ts", starter_ts, ref_ts, wrong_ts, {"errors.ts": TS_ERROR}),
    )


def tip_pool():
    ref_py = '''from errors import AppError


def split_tips(total_cents, weights):
    if type(total_cents) is not int or total_cents < 0 or not weights:
        raise AppError("INVALID_SPLIT")
    if any(type(weight) is not int or weight <= 0 for weight in weights):
        raise AppError("INVALID_SPLIT")
    whole = sum(weights)
    floors = []
    remainders = []
    for weight in weights:
        raw = total_cents * weight
        floors.append(raw // whole)
        remainders.append(raw % whole)
    leftover = total_cents - sum(floors)
    order = sorted(range(len(weights)), key=lambda index: (-remainders[index], index))
    for index in order[:leftover]:
        floors[index] += 1
    return floors
'''
    wrong_py = '''from errors import AppError


def split_tips(total_cents, weights):
    if type(total_cents) is not int or total_cents < 0 or not weights:
        raise AppError("INVALID_SPLIT")
    if any(type(weight) is not int or weight <= 0 for weight in weights):
        raise AppError("INVALID_SPLIT")
    whole = sum(weights)
    floors = [(total_cents * weight) // whole for weight in weights]
    leftover = total_cents - sum(floors)
    for offset in range(leftover):
        floors[len(floors) - 1 - (offset % len(floors))] += 1
    return floors
'''
    ref_ts = '''import { AppError } from "./errors.ts";

export function split_tips(totalCents, weights) {
  if (!Number.isInteger(totalCents) || totalCents < 0 || !weights.length) throw new AppError("INVALID_SPLIT");
  if (weights.some((weight) => !Number.isInteger(weight) || weight <= 0)) throw new AppError("INVALID_SPLIT");
  const whole = weights.reduce((sum, weight) => sum + weight, 0);
  const floors = weights.map((weight) => Math.floor((totalCents * weight) / whole));
  const remainders = weights.map((weight) => totalCents * weight - Math.floor((totalCents * weight) / whole) * whole);
  let leftover = totalCents - floors.reduce((sum, value) => sum + value, 0);
  const order = weights.map((_, index) => index).sort((a, b) => remainders[b] - remainders[a] || a - b);
  for (const index of order) {
    if (leftover <= 0) break;
    floors[index] += 1;
    leftover -= 1;
  }
  return floors;
}
'''
    wrong_ts = '''import { AppError } from "./errors.ts";

export function split_tips(totalCents, weights) {
  if (!Number.isInteger(totalCents) || totalCents < 0 || !weights.length) throw new AppError("INVALID_SPLIT");
  if (weights.some((weight) => !Number.isInteger(weight) || weight <= 0)) throw new AppError("INVALID_SPLIT");
  const whole = weights.reduce((sum, weight) => sum + weight, 0);
  const floors = weights.map((weight) => Math.floor((totalCents * weight) / whole));
  let leftover = totalCents - floors.reduce((sum, value) => sum + value, 0);
  for (let offset = 0; offset < leftover; offset += 1) {
    const index = floors.length - 1 - (offset % floors.length);
    floors[index] += 1;
  }
  return floors;
}
'''
    cases = [
        case("even", "public", [step("split_tips", [100, [1, 1, 1, 1]], ret([25, 25, 25, 25]))]),
        case("one_person", "public", [step("split_tips", [100, [4]], ret([100]))]),
        case("bad_weight", "public", [step("split_tips", [10, [1, 0]], err("INVALID_SPLIT"))]),
        case("tie_earliest", "hidden", [step("split_tips", [100, [1, 1, 1]], ret([34, 33, 33]))]),
        case("largest_remainder", "hidden", [step("split_tips", [10, [2, 1]], ret([7, 3]))]),
    ]
    return make_task(
        task_id="tip-pool",
        archetype="money",
        kind="edit",
        split="holdout",
        entry_py="tips.py",
        entry_ts="tips.ts",
        task_md="""
split_tips(total_cents, weights) should use the largest-remainder method, not "give the odd cents to the last person".

Each person i gets the floor of total_cents * weights[i] / sum(weights). Give the leftover cents, one each, to the people with the largest remainders. If two remainders match, the earlier index wins. Weights must be positive integers. total_cents < 0, an empty weight list, or a non-positive weight is INVALID_SPLIT.

100 cents and weights [1, 1, 1] is [34, 33, 33]. 10 cents and weights [2, 1] is [7, 3]. Return a new list. Do not use floats.
""",
        reasons=[
            ("tie_earliest", "The request says equal remainders go to the earlier index, and states that 100 cents across weights [1, 1, 1] is [34, 33, 33]."),
            ("largest_remainder", "The request states that 10 cents and weights [2, 1] is [7, 3]: the leftover cent goes to the larger remainder, which is the first person, not the last."),
        ],
        cases=cases,
        py=pack("tips.py", wrong_py, ref_py, wrong_py, {"errors.py": PY_ERROR}),
        ts=pack("tips.ts", wrong_ts, ref_ts, wrong_ts, {"errors.ts": TS_ERROR}),
    )


def late_fee():
    py_ref = PY_ERROR + PY_DIV + '''
def late_fee(principal_cents, days_late, rate_bps, cap_cents):
    if (
        type(principal_cents) is not int
        or type(days_late) is not int
        or type(rate_bps) is not int
        or type(cap_cents) is not int
        or principal_cents < 0
        or days_late < 0
        or rate_bps < 0
        or cap_cents < 0
    ):
        raise AppError("INVALID_FEE")
    if days_late == 0:
        return 0
    weeks = (days_late + 6) // 7
    raw = div_half_away(principal_cents * rate_bps * weeks, 10000)
    return raw if raw < cap_cents else cap_cents
'''
    py_wrong = py_ref.replace("weeks = (days_late + 6) // 7", "weeks = days_late // 7")
    ts_ref = TS_ERROR + TS_DIV + '''
export function late_fee(principalCents, daysLate, rateBps, capCents) {
  if (
    !Number.isInteger(principalCents) || !Number.isInteger(daysLate) || !Number.isInteger(rateBps) ||
    !Number.isInteger(capCents) || principalCents < 0 || daysLate < 0 || rateBps < 0 || capCents < 0
  ) {
    throw new AppError("INVALID_FEE");
  }
  if (daysLate === 0) return 0;
  const weeks = Math.floor((daysLate + 6) / 7);
  const raw = divHalfAway(principalCents * rateBps * weeks, 10000);
  return raw < capCents ? raw : capCents;
}
'''
    ts_wrong = ts_ref.replace(
        "const weeks = Math.floor((daysLate + 6) / 7);",
        "const weeks = Math.floor(daysLate / 7);",
    )
    cases = [
        case("two_weeks", "public", [step("late_fee", [10000, 14, 100, 99999], ret(200))]),
        case("none", "public", [step("late_fee", [10000, 0, 100, 99999], ret(0))]),
        case("negative_days", "public", [step("late_fee", [10000, -1, 100, 99999], err("INVALID_FEE"))]),
        case("one_day", "hidden", [step("late_fee", [10000, 1, 100, 99999], ret(100))]),
        case("eight_days", "hidden", [step("late_fee", [10000, 8, 100, 99999], ret(200))]),
        case("capped", "hidden", [step("late_fee", [10000, 70, 100, 150], ret(150))]),
    ]
    return make_task(
        task_id="late-fee",
        archetype="money",
        kind="implement",
        split="holdout",
        entry_py="late.py",
        entry_ts="late.ts",
        task_md="""
Add late_fee(principal_cents, days_late, rate_bps, cap_cents). 0 days late is a fee of 0. Otherwise each started week counts: 1 through 7 days is one week, 8 days is two weeks. The fee is principal_cents * rate_bps * weeks / 10000, rounded half away from zero, then capped at cap_cents.

Any negative argument is INVALID_FEE. A $100.00 principal (10000 cents) at 100 bps is 100 cents per started week before the cap. Do not use floats.
""",
        reasons=[
            ("one_day", "The request says 1 through 7 days is one started week. One day late is not free. At 100 bps on 10000 cents that is 100 cents."),
            ("eight_days", "The request says 8 days is two started weeks, so the uncapped fee is 200 cents, not one week."),
            ("capped", "70 days is 10 started weeks, which would be 1000 cents, but the request says to cap the fee. The cap here is 150."),
        ],
        cases=cases,
        py=pack("late.py", py_stub([("late_fee", "principal_cents, days_late, rate_bps, cap_cents")]), py_ref, py_wrong),
        ts=pack("late.ts", ts_stub([("late_fee", "principalCents, daysLate, rateBps, capCents")]), ts_ref, ts_wrong),
    )
