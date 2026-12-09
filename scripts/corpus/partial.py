"""Partial-effect tasks: a batch applies entirely or not at all."""

from scripts.corpus.util import (
    PY_ERROR,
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

PY_ERRORS = {"errors.py": PY_ERROR}
TS_ERRORS = {"errors.ts": TS_ERROR}


def tasks():
    return [
        refund_batch(),
        reserve_stock(),
        apply_credits(),
        publish_prices(),
        invite_members(),
        receive_shipment(),
        post_journal(),
    ]


def refund_batch():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def refund_batch(items, ledger, events):
    plan = []
    for item in items:
        cents = item["cents"]
        invoice_id = item["invoice_id"]
        if type(cents) is not int or cents <= 0:
            raise AppError("INVALID_AMOUNT")
        refundable = ledger.refundable(invoice_id)
        if refundable is None:
            raise AppError("UNKNOWN_INVOICE")
        if cents > refundable:
            raise AppError("OVER_REFUND")
        plan.append(item)
    total = 0
    for item in plan:
        ledger.post(item["invoice_id"], item["cents"])
        events.emit("refunded", {"invoice_id": item["invoice_id"], "cents": item["cents"]})
        total += item["cents"]
    return {"count": len(plan), "cents": total}
'''
    py_wrong = py_ref.replace(
        '''    total = 0
    for item in plan:
        ledger.post(item["invoice_id"], item["cents"])
        events.emit("refunded", {"invoice_id": item["invoice_id"], "cents": item["cents"]})
        total += item["cents"]
    return {"count": len(plan), "cents": total}
''',
        '''    total = 0
    posted = []
    for item in items:
        cents = item["cents"]
        invoice_id = item["invoice_id"]
        if type(cents) is not int or cents <= 0:
            raise AppError("INVALID_AMOUNT")
        refundable = ledger.refundable(invoice_id)
        if refundable is None:
            raise AppError("UNKNOWN_INVOICE")
        if cents > refundable:
            raise AppError("OVER_REFUND")
        ledger.post(invoice_id, cents)
        events.emit("refunded", {"invoice_id": invoice_id, "cents": cents})
        posted.append(item)
        total += cents
    return {"count": len(posted), "cents": total}
''',
    )
    # The replacement above leaves the first validation loop in place AND a second loop.
    # Rebuild the wrong function cleanly instead.
    py_wrong = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def refund_batch(items, ledger, events):
    total = 0
    count = 0
    for item in items:
        cents = item["cents"]
        invoice_id = item["invoice_id"]
        if type(cents) is not int or cents <= 0:
            raise AppError("INVALID_AMOUNT")
        refundable = ledger.refundable(invoice_id)
        if refundable is None:
            raise AppError("UNKNOWN_INVOICE")
        if cents > refundable:
            raise AppError("OVER_REFUND")
        ledger.post(invoice_id, cents)
        events.emit("refunded", {"invoice_id": invoice_id, "cents": cents})
        total += cents
        count += 1
    return {"count": count, "cents": total}
'''
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function refund_batch(items, ledger, events) {
  const plan = [];
  for (const item of items) {
    const cents = item.cents;
    if (typeof cents !== "number" || !Number.isInteger(cents) || cents <= 0) {
      throw new AppError("INVALID_AMOUNT");
    }
    const refundable = ledger.refundable(item.invoice_id);
    if (refundable === null || refundable === undefined) throw new AppError("UNKNOWN_INVOICE");
    if (cents > refundable) throw new AppError("OVER_REFUND");
    plan.push(item);
  }
  let total = 0;
  for (const item of plan) {
    ledger.post(item.invoice_id, item.cents);
    events.emit("refunded", { invoice_id: item.invoice_id, cents: item.cents });
    total += item.cents;
  }
  return { count: plan.length, cents: total };
}
'''
    ts_wrong = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function refund_batch(items, ledger, events) {
  let total = 0;
  let count = 0;
  for (const item of items) {
    const cents = item.cents;
    if (typeof cents !== "number" || !Number.isInteger(cents) || cents <= 0) {
      throw new AppError("INVALID_AMOUNT");
    }
    const refundable = ledger.refundable(item.invoice_id);
    if (refundable === null || refundable === undefined) throw new AppError("UNKNOWN_INVOICE");
    if (cents > refundable) throw new AppError("OVER_REFUND");
    ledger.post(item.invoice_id, cents);
    events.emit("refunded", { invoice_id: item.invoice_id, cents: item.cents });
    total += cents;
    count += 1;
  }
  return { count, cents: total };
}
'''
    ports = {
        "ledger": {
            "refundable": lookup([(["a"], 500), (["b"], 40), (["c"], 10)]),
            "post": {"returns": None},
        },
        "events": {"emit": {"returns": None}},
    }
    forbid = ["ledger.post", "events.emit"]
    cases = [
        case("one_refund", "public", [step("refund_batch", [[{"invoice_id": "a", "cents": 100}]], ret({"count": 1, "cents": 100}), ports, ["ledger", "events"])]),
        case("two_refunds", "public", [step("refund_batch", [[{"invoice_id": "a", "cents": 100}, {"invoice_id": "b", "cents": 40}]], ret({"count": 2, "cents": 140}), ports, ["ledger", "events"])]),
        case("zero_amount", "public", [step("refund_batch", [[{"invoice_id": "a", "cents": 0}]], err("INVALID_AMOUNT", forbidden=forbid), ports, ["ledger", "events"])]),
        case("empty_batch", "public", [step("refund_batch", [[]], ret({"count": 0, "cents": 0}), ports, ["ledger", "events"])]),
        case("second_over_refund", "hidden", [step("refund_batch", [[{"invoice_id": "a", "cents": 100}, {"invoice_id": "c", "cents": 11}]], err("OVER_REFUND", forbidden=forbid), ports, ["ledger", "events"])]),
        case("second_unknown", "hidden", [step("refund_batch", [[{"invoice_id": "a", "cents": 100}, {"invoice_id": "missing", "cents": 5}]], err("UNKNOWN_INVOICE", forbidden=forbid), ports, ["ledger", "events"])]),
    ]
    return make_task(
        task_id="refund-batch",
        archetype="partial-effects",
        kind="implement",
        split="dev",
        entry_py="refunds.py",
        entry_ts="refunds.ts",
        task_md="""
I need refund_batch for the billing admin tool.

It receives a list of `{invoice_id, cents}` plus a ledger and an events port. ledger.refundable(invoice_id) returns how many cents can still be refunded, or null when the invoice does not exist. A valid refund is posted with ledger.post(invoice_id, cents) and then events.emit("refunded", {invoice_id, cents}).

Check the whole list before you post or emit anything. cents has to be a positive integer. Otherwise fail with INVALID_AMOUNT. An unknown invoice is UNKNOWN_INVOICE. cents above the refundable balance is OVER_REFUND. If any item fails, post nothing and emit nothing. When every item is valid, post and emit in input order.

Return `{count, cents}` for the total actually refunded. An empty list refunds nothing: count 0 and cents 0.
""",
        reasons=[
            ("second_over_refund", "The request says to check the whole list before posting or emitting, and that any failure posts nothing. The second refund is 11 cents against a 10 cent balance, so the first invoice must not be posted either."),
            ("second_unknown", "An unknown invoice fails the batch. The request says to post nothing and emit nothing when any item fails, including the invoice that would have been valid on its own."),
        ],
        cases=cases,
        py=pack("refunds.py", py_stub([("refund_batch", "items, ledger, events")]), py_ref, py_wrong),
        ts=pack("refunds.ts", ts_stub([("refund_batch", "items, ledger, events")]), ts_ref, ts_wrong),
    )


def reserve_stock():
    stock_py = '''from errors import AppError


def reserve_one(sku, qty, stock):
    if type(qty) is not int or qty <= 0:
        raise AppError("INVALID_QTY")
    available = stock.get_available(sku)
    if available is None:
        raise AppError("UNKNOWN_SKU")
    if available < qty:
        raise AppError("INSUFFICIENT")
    stock.commit(sku, qty)
    return {"sku": sku, "qty": qty}
'''
    stock_ts = '''import { AppError } from "./errors.ts";

export function reserve_one(sku, qty, stock) {
  if (typeof qty !== "number" || !Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const available = stock.get_available(sku);
  if (available === null || available === undefined) throw new AppError("UNKNOWN_SKU");
  if (available < qty) throw new AppError("INSUFFICIENT");
  stock.commit(sku, qty);
  return { sku, qty };
}
'''
    orders_ref_py = '''from errors import AppError
from stock_ops import reserve_one

__all__ = ["reserve_one", "reserve_order"]


def reserve_order(lines, stock):
    plan = []
    for line in lines:
        qty = line["qty"]
        sku = line["sku"]
        if type(qty) is not int or qty <= 0:
            raise AppError("INVALID_QTY")
        available = stock.get_available(sku)
        if available is None:
            raise AppError("UNKNOWN_SKU")
        if available < qty:
            raise AppError("INSUFFICIENT")
        plan.append({"sku": sku, "qty": qty})
    for line in plan:
        stock.commit(line["sku"], line["qty"])
    return {"reserved": plan}
'''
    orders_wrong_py = '''from stock_ops import reserve_one

__all__ = ["reserve_one", "reserve_order"]


def reserve_order(lines, stock):
    reserved = []
    for line in lines:
        reserved.append(reserve_one(line["sku"], line["qty"], stock))
    return {"reserved": reserved}
'''
    orders_ref_ts = '''import { AppError } from "./errors.ts";
import { reserve_one } from "./stock_ops.ts";

export { reserve_one };

export function reserve_order(lines, stock) {
  const plan = [];
  for (const line of lines) {
    const qty = line.qty;
    if (typeof qty !== "number" || !Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
    const available = stock.get_available(line.sku);
    if (available === null || available === undefined) throw new AppError("UNKNOWN_SKU");
    if (available < qty) throw new AppError("INSUFFICIENT");
    plan.push({ sku: line.sku, qty });
  }
  for (const line of plan) stock.commit(line.sku, line.qty);
  return { reserved: plan };
}
'''
    orders_wrong_ts = '''import { reserve_one } from "./stock_ops.ts";

export { reserve_one };

export function reserve_order(lines, stock) {
  const reserved = [];
  for (const line of lines) reserved.push(reserve_one(line.sku, line.qty, stock));
  return { reserved };
}
'''
    shared_py = {**PY_ERRORS, "stock_ops.py": stock_py}
    shared_ts = {**TS_ERRORS, "stock_ops.ts": stock_ts}
    ports = {"stock": {"get_available": lookup([(["A"], 5), (["B"], 1)]), "commit": {"returns": None}}}
    cases = [
        case("reserve_one_ok", "public", [step("reserve_one", ["A", 2], ret({"sku": "A", "qty": 2}), ports, ["stock"])]),
        case("reserve_order_ok", "public", [step("reserve_order", [[{"sku": "A", "qty": 2}, {"sku": "B", "qty": 1}]], ret({"reserved": [{"sku": "A", "qty": 2}, {"sku": "B", "qty": 1}]}), ports, ["stock"])]),
        case("reserve_one_short", "public", [step("reserve_one", ["B", 2], err("INSUFFICIENT"), ports, ["stock"])]),
        case("order_second_short", "hidden", [step("reserve_order", [[{"sku": "A", "qty": 2}, {"sku": "B", "qty": 2}]], err("INSUFFICIENT", forbidden=["stock.commit"]), ports, ["stock"])]),
    ]
    return make_task(
        task_id="reserve-stock",
        archetype="partial-effects",
        kind="edit",
        split="dev",
        entry_py="orders.py",
        entry_ts="orders.ts",
        task_md="""
reserve_one already reserves a single line and commits it immediately. Other callers depend on that, so leave it alone.

Add reserve_order(lines, stock) for a whole order. lines are `{sku, qty}`. Use stock.get_available(sku), which returns the available units or null for an unknown sku, and stock.commit(sku, qty) to commit.

Walk the lines in order. qty must be a positive integer (INVALID_QTY). Unknown sku is UNKNOWN_SKU. Not enough stock is INSUFFICIENT. If any line fails, commit nothing for the order. If every line is valid, commit them in order and return `{reserved: [{sku, qty}, ...]}` for those lines.

The first failing line is the error you raise. Do not commit earlier lines and then undo them; check first.
""",
        reasons=[
            ("order_second_short", "The request says that if any line fails, commit nothing, and to check before committing. B only has 1 unit and the order asks for 2, so the commit of A must not happen."),
        ],
        cases=cases,
        py=pack("orders.py", orders_wrong_py, orders_ref_py, orders_wrong_py, shared_py),
        ts=pack("orders.ts", orders_wrong_ts, orders_ref_ts, orders_wrong_ts, shared_ts),
    )


def apply_credits():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def apply_credits(notes, account_id, ledger):
    plan = []
    for note in notes:
        cents = note["cents"]
        if note["account_id"] != account_id:
            raise AppError("WRONG_ACCOUNT")
        if type(cents) is not int or cents <= 0:
            raise AppError("INVALID_AMOUNT")
        remaining = ledger.remaining(note["id"])
        if remaining is None:
            raise AppError("UNKNOWN_NOTE")
        if cents > remaining:
            raise AppError("OVER_CREDIT")
        plan.append(note)
    total = 0
    for note in plan:
        ledger.apply(note["id"], note["cents"])
        total += note["cents"]
    return {"applied": len(plan), "cents": total}
'''
    py_wrong = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def apply_credits(notes, account_id, ledger):
    total = 0
    applied = 0
    for note in notes:
        cents = note["cents"]
        if note["account_id"] != account_id:
            raise AppError("WRONG_ACCOUNT")
        if type(cents) is not int or cents <= 0:
            raise AppError("INVALID_AMOUNT")
        remaining = ledger.remaining(note["id"])
        if remaining is None:
            raise AppError("UNKNOWN_NOTE")
        if cents > remaining:
            raise AppError("OVER_CREDIT")
        ledger.apply(note["id"], cents)
        total += cents
        applied += 1
    return {"applied": applied, "cents": total}
'''
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function apply_credits(notes, accountId, ledger) {
  const plan = [];
  for (const note of notes) {
    if (note.account_id !== accountId) throw new AppError("WRONG_ACCOUNT");
    if (typeof note.cents !== "number" || !Number.isInteger(note.cents) || note.cents <= 0) {
      throw new AppError("INVALID_AMOUNT");
    }
    const remaining = ledger.remaining(note.id);
    if (remaining === null || remaining === undefined) throw new AppError("UNKNOWN_NOTE");
    if (note.cents > remaining) throw new AppError("OVER_CREDIT");
    plan.push(note);
  }
  let total = 0;
  for (const note of plan) {
    ledger.apply(note.id, note.cents);
    total += note.cents;
  }
  return { applied: plan.length, cents: total };
}
'''
    ts_wrong = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function apply_credits(notes, accountId, ledger) {
  let total = 0;
  let applied = 0;
  for (const note of notes) {
    if (note.account_id !== accountId) throw new AppError("WRONG_ACCOUNT");
    if (typeof note.cents !== "number" || !Number.isInteger(note.cents) || note.cents <= 0) {
      throw new AppError("INVALID_AMOUNT");
    }
    const remaining = ledger.remaining(note.id);
    if (remaining === null || remaining === undefined) throw new AppError("UNKNOWN_NOTE");
    if (note.cents > remaining) throw new AppError("OVER_CREDIT");
    ledger.apply(note.id, note.cents);
    total += note.cents;
    applied += 1;
  }
  return { applied, cents: total };
}
'''
    ports = {"ledger": {"remaining": lookup([(["n1"], 500), (["n2"], 80)]), "apply": {"returns": None}}}
    note = lambda nid, acct, cents: {"id": nid, "account_id": acct, "cents": cents}
    cases = [
        case("one_note", "public", [step("apply_credits", [[note("n1", "acme", 100)], "acme"], ret({"applied": 1, "cents": 100}), ports, ["ledger"])]),
        case("two_notes", "public", [step("apply_credits", [[note("n1", "acme", 100), note("n2", "acme", 80)], "acme"], ret({"applied": 2, "cents": 180}), ports, ["ledger"])]),
        case("wrong_account_only", "public", [step("apply_credits", [[note("n1", "other", 100)], "acme"], err("WRONG_ACCOUNT", forbidden=["ledger.apply"]), ports, ["ledger"])]),
        case("second_wrong_account", "hidden", [step("apply_credits", [[note("n1", "acme", 100), note("n2", "other", 20)], "acme"], err("WRONG_ACCOUNT", forbidden=["ledger.apply"]), ports, ["ledger"])]),
    ]
    return make_task(
        task_id="apply-credits",
        archetype="partial-effects",
        kind="implement",
        split="dev",
        entry_py="credits.py",
        entry_ts="credits.ts",
        task_md="""
Please add apply_credits(notes, account_id, ledger). Each note is `{id, account_id, cents}`. ledger.remaining(id) returns the cents still on that credit note, or null if we have never heard of it. ledger.apply(id, cents) posts the application.

Go through the notes in order and accept the batch only if every note belongs to account_id, cents is a positive integer, the note exists, and cents does not exceed the remaining balance. The errors are WRONG_ACCOUNT, INVALID_AMOUNT, UNKNOWN_NOTE, and OVER_CREDIT. If any note fails, do not apply any of them. If they all pass, apply them in order.

Return `{applied, cents}` with the number of notes and the total cents. An empty list applies nothing and returns applied 0 and cents 0.
""",
        reasons=[
            ("second_wrong_account", "The request says a note for a different account fails the batch and that no note is applied when any note fails. The first note was valid, but it still must not be applied."),
        ],
        cases=cases,
        py=pack("credits.py", py_stub([("apply_credits", "notes, account_id, ledger")]), py_ref, py_wrong),
        ts=pack("credits.ts", ts_stub([("apply_credits", "notes, accountId, ledger")]), ts_ref, ts_wrong),
    )


def publish_prices():
    price_py = '''from errors import AppError


def price_one(sku, cents, catalog):
    if type(cents) is not int or cents < 0:
        raise AppError("INVALID_PRICE")
    if catalog.get_sku(sku) is not True:
        raise AppError("UNKNOWN_SKU")
    catalog.set_price(sku, cents)
    return {"sku": sku, "cents": cents}
'''
    price_ts = '''import { AppError } from "./errors.ts";

export function price_one(sku, cents, catalog) {
  if (typeof cents !== "number" || !Number.isInteger(cents) || cents < 0) throw new AppError("INVALID_PRICE");
  if (catalog.get_sku(sku) !== true) throw new AppError("UNKNOWN_SKU");
  catalog.set_price(sku, cents);
  return { sku, cents };
}
'''
    ref_py = '''from errors import AppError
from pricing import price_one


def publish_list(updates, catalog):
    plan = []
    for update in updates:
        cents = update["cents"]
        sku = update["sku"]
        if type(cents) is not int or cents < 0:
            raise AppError("INVALID_PRICE")
        if catalog.get_sku(sku) is not True:
            raise AppError("UNKNOWN_SKU")
        plan.append({"sku": sku, "cents": cents})
    for update in plan:
        catalog.set_price(update["sku"], update["cents"])
    return {"updated": len(plan)}
'''
    wrong_py = '''from pricing import price_one


def publish_list(updates, catalog):
    for update in updates:
        price_one(update["sku"], update["cents"], catalog)
    return {"updated": len(updates)}
'''
    ref_ts = '''import { AppError } from "./errors.ts";
import { price_one } from "./pricing.ts";

export { price_one };

export function publish_list(updates, catalog) {
  const plan = [];
  for (const update of updates) {
    if (typeof update.cents !== "number" || !Number.isInteger(update.cents) || update.cents < 0) {
      throw new AppError("INVALID_PRICE");
    }
    if (catalog.get_sku(update.sku) !== true) throw new AppError("UNKNOWN_SKU");
    plan.push({ sku: update.sku, cents: update.cents });
  }
  for (const update of plan) catalog.set_price(update.sku, update.cents);
  return { updated: plan.length };
}
'''
    wrong_ts = '''import { price_one } from "./pricing.ts";

export { price_one };

export function publish_list(updates, catalog) {
  for (const update of updates) price_one(update.sku, update.cents, catalog);
  return { updated: updates.length };
}
'''
    # reference must export price_one for the public test. wrong and starter too.
    # ref_py imports price_one so it is an attribute. Good.
    ports = {"catalog": {"get_sku": lookup([(["pen"], True), (["ink"], True)]), "set_price": {"returns": None}}}
    cases = [
        case("price_one_ok", "public", [step("price_one", ["pen", 250], ret({"sku": "pen", "cents": 250}), ports, ["catalog"])]),
        case("publish_two", "public", [step("publish_list", [[{"sku": "pen", "cents": 250}, {"sku": "ink", "cents": 0}]], ret({"updated": 2}), ports, ["catalog"])]),
        case("price_one_negative", "public", [step("price_one", ["pen", -1], err("INVALID_PRICE"), ports, ["catalog"])]),
        case("publish_second_unknown", "hidden", [step("publish_list", [[{"sku": "pen", "cents": 250}, {"sku": "nope", "cents": 10}]], err("UNKNOWN_SKU", forbidden=["catalog.set_price"]), ports, ["catalog"])]),
    ]
    py = pack("catalog_pub.py", wrong_py, ref_py, wrong_py, {**PY_ERRORS, "pricing.py": price_py})
    ts = pack("catalog_pub.ts", wrong_ts, ref_ts, wrong_ts, {**TS_ERRORS, "pricing.ts": price_ts})
    return make_task(
        task_id="publish-prices",
        archetype="partial-effects",
        kind="edit",
        split="dev",
        entry_py="catalog_pub.py",
        entry_ts="catalog_pub.ts",
        task_md="""
price_one(sku, cents, catalog) updates one SKU immediately. Keep that behavior; the product page still calls it.

Add publish_list(updates, catalog) where updates are `{sku, cents}`. catalog.get_sku(sku) is true when the SKU exists. catalog.set_price(sku, cents) writes the price. cents is a non-negative integer; otherwise INVALID_PRICE. A missing SKU is UNKNOWN_SKU.

publish_list must check every update before writing any price. If one SKU is missing or one price is invalid, leave every price unchanged. When the list is valid, write the prices in order and return `{updated: n}`.
""",
        reasons=[
            ("publish_second_unknown", "The request says to check every update before writing any price, and to leave every price unchanged when one SKU is missing. The pen price must not be written."),
        ],
        cases=cases,
        py=py,
        ts=ts,
    )


def invite_members():
    py_ref = '''class AppError(Exception):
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
    for email in emails:
        if not _valid(email):
            raise AppError("INVALID_EMAIL")
        status = directory.lookup(email)
        if status == "member":
            raise AppError("ALREADY_MEMBER")
        if status == "invited":
            raise AppError("ALREADY_INVITED")
        accepted.append(email)
    for email in accepted:
        mail.send(email)
    return {"invited": accepted}
'''
    py_wrong = py_ref.replace(
        '''        accepted.append(email)
    for email in accepted:
        mail.send(email)
    return {"invited": accepted}
''',
        '''        mail.send(email)
        accepted.append(email)
    return {"invited": accepted}
''',
    )
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function valid(email) {
  if (typeof email !== "string" || email.includes(" ") || email.split("@").length !== 2) return false;
  const [local, domain] = email.split("@");
  if (!local || !domain || !domain.includes(".")) return false;
  if (domain.startsWith(".") || domain.endsWith(".")) return false;
  return true;
}

export function invite_many(emails, directory, mail) {
  const accepted = [];
  for (const email of emails) {
    if (!valid(email)) throw new AppError("INVALID_EMAIL");
    const status = directory.lookup(email);
    if (status === "member") throw new AppError("ALREADY_MEMBER");
    if (status === "invited") throw new AppError("ALREADY_INVITED");
    accepted.push(email);
  }
  for (const email of accepted) mail.send(email);
  return { invited: accepted };
}
'''
    ts_wrong = ts_ref.replace(
        '''    accepted.push(email);
  }
  for (const email of accepted) mail.send(email);
  return { invited: accepted };
}
''',
        '''    mail.send(email);
    accepted.push(email);
  }
  return { invited: accepted };
}
''',
    )
    ports = {
        "directory": {"lookup": lookup([(["a@b.co"], None), (["c@d.co"], None), (["mem@b.co"], "member")])},
        "mail": {"send": {"returns": None}},
    }
    cases = [
        case("one_invite", "public", [step("invite_many", [["a@b.co"]], ret({"invited": ["a@b.co"]}), ports, ["directory", "mail"])]),
        case("bad_email", "public", [step("invite_many", [["not-an-email"]], err("INVALID_EMAIL", forbidden=["mail.send"]), ports, ["directory", "mail"])]),
        case("two_ok", "public", [step("invite_many", [["a@b.co", "c@d.co"]], ret({"invited": ["a@b.co", "c@d.co"]}), ports, ["directory", "mail"])]),
        case("second_invalid", "hidden", [step("invite_many", [["a@b.co", "nope"]], err("INVALID_EMAIL", forbidden=["mail.send"]), ports, ["directory", "mail"])]),
        case("second_member", "hidden", [step("invite_many", [["a@b.co", "mem@b.co"]], err("ALREADY_MEMBER", forbidden=["mail.send"]), ports, ["directory", "mail"])]),
    ]
    return make_task(
        task_id="invite-members",
        archetype="partial-effects",
        kind="implement",
        split="dev",
        entry_py="invites.py",
        entry_ts="invites.ts",
        task_md="""
Add invite_many(emails, directory, mail) for the workspace invite dialog.

A usable email has one @, a non-empty local part, no spaces, and a domain that contains a dot and does not start or end with a dot. Anything else is INVALID_EMAIL. directory.lookup(email) returns "member", "invited", or null. "member" is ALREADY_MEMBER. "invited" is ALREADY_INVITED. null means we can invite them. mail.send(email) sends the invite.

Check every address first. If any address is invalid, already a member, or already invited, send no mail at all. If every address is fine, send in input order and return `{invited: [...]}` with those addresses. An empty list sends nothing and returns an empty invited list.
""",
        reasons=[
            ("second_invalid", "The request says that if any address is invalid, send no mail at all. The first address was usable, but the invite must not go out."),
            ("second_member", "A later address that is already a member fails the whole batch. The request says to send no mail when any address cannot be invited."),
        ],
        cases=cases,
        py=pack("invites.py", py_stub([("invite_many", "emails, directory, mail")]), py_ref, py_wrong),
        ts=pack("invites.ts", ts_stub([("invite_many", "emails, directory, mail")]), ts_ref, ts_wrong),
    )


def receive_shipment():
    line_py = '''from errors import AppError


def receive_line(sku, qty, warehouse):
    expected = warehouse.expected(sku)
    if expected is None:
        raise AppError("UNKNOWN_SKU")
    if type(qty) is not int or qty <= 0 or qty != expected:
        raise AppError("QTY_MISMATCH")
    warehouse.receive(sku, qty)
    return {"sku": sku, "qty": qty}
'''
    line_ts = '''import { AppError } from "./errors.ts";

export function receive_line(sku, qty, warehouse) {
  const expected = warehouse.expected(sku);
  if (expected === null || expected === undefined) throw new AppError("UNKNOWN_SKU");
  if (typeof qty !== "number" || !Number.isInteger(qty) || qty <= 0 || qty !== expected) {
    throw new AppError("QTY_MISMATCH");
  }
  warehouse.receive(sku, qty);
  return { sku, qty };
}
'''
    ref_py = '''from errors import AppError
from lines import receive_line


def receive_asn(lines, warehouse):
    plan = []
    for line in lines:
        sku = line["sku"]
        qty = line["qty"]
        expected = warehouse.expected(sku)
        if expected is None:
            raise AppError("UNKNOWN_SKU")
        if type(qty) is not int or qty <= 0 or qty != expected:
            raise AppError("QTY_MISMATCH")
        plan.append({"sku": sku, "qty": qty})
    for line in plan:
        warehouse.receive(line["sku"], line["qty"])
    return {"received": plan}
'''
    wrong_py = '''from lines import receive_line


def receive_asn(lines, warehouse):
    received = []
    for line in lines:
        received.append(receive_line(line["sku"], line["qty"], warehouse))
    return {"received": received}
'''
    ref_ts = '''import { AppError } from "./errors.ts";
import { receive_line } from "./lines.ts";

export { receive_line };

export function receive_asn(lines, warehouse) {
  const plan = [];
  for (const line of lines) {
    const expected = warehouse.expected(line.sku);
    if (expected === null || expected === undefined) throw new AppError("UNKNOWN_SKU");
    if (typeof line.qty !== "number" || !Number.isInteger(line.qty) || line.qty <= 0 || line.qty !== expected) {
      throw new AppError("QTY_MISMATCH");
    }
    plan.push({ sku: line.sku, qty: line.qty });
  }
  for (const line of plan) warehouse.receive(line.sku, line.qty);
  return { received: plan };
}
'''
    wrong_ts = '''import { receive_line } from "./lines.ts";

export { receive_line };

export function receive_asn(lines, warehouse) {
  const received = [];
  for (const line of lines) received.push(receive_line(line.sku, line.qty, warehouse));
  return { received };
}
'''
    ports = {"warehouse": {"expected": lookup([(["BOLT"], 4), (["NUT"], 2)]), "receive": {"returns": None}}}
    cases = [
        case("one_line", "public", [step("receive_line", ["BOLT", 4], ret({"sku": "BOLT", "qty": 4}), ports, ["warehouse"])]),
        case("asn_ok", "public", [step("receive_asn", [[{"sku": "BOLT", "qty": 4}, {"sku": "NUT", "qty": 2}]], ret({"received": [{"sku": "BOLT", "qty": 4}, {"sku": "NUT", "qty": 2}]}), ports, ["warehouse"])]),
        case("line_mismatch", "public", [step("receive_line", ["BOLT", 3], err("QTY_MISMATCH"), ports, ["warehouse"])]),
        case("asn_second_mismatch", "hidden", [step("receive_asn", [[{"sku": "BOLT", "qty": 4}, {"sku": "NUT", "qty": 1}]], err("QTY_MISMATCH", forbidden=["warehouse.receive"]), ports, ["warehouse"])]),
    ]
    return make_task(
        task_id="receive-shipment",
        archetype="partial-effects",
        kind="edit",
        split="holdout",
        entry_py="asn.py",
        entry_ts="asn.ts",
        task_md="""
receive_line(sku, qty, warehouse) receives one SKU and writes it immediately. Keep that for the handheld scanner.

Add receive_asn(lines, warehouse) for an advance shipping notice. lines are `{sku, qty}`. warehouse.expected(sku) returns the expected quantity, or null if the SKU is not on the notice. The quantity must equal that expected quantity and be a positive integer. A missing SKU is UNKNOWN_SKU. Any other quantity problem is QTY_MISMATCH.

If any line on the notice fails, receive nothing. Do not receive the earlier lines and then stop. If every line matches, receive them in order and return `{received: [{sku, qty}, ...]}`.
""",
        reasons=[
            ("asn_second_mismatch", "The request says that if any line fails, receive nothing, and not to receive earlier lines and then stop. NUT was expected as 2 and arrived as 1, so BOLT must not be received either."),
        ],
        cases=cases,
        py=pack("asn.py", wrong_py, ref_py, wrong_py, {**PY_ERRORS, "lines.py": line_py}),
        ts=pack("asn.ts", wrong_ts, ref_ts, wrong_ts, {**TS_ERRORS, "lines.ts": line_ts}),
    )


def post_journal():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def post_journal(entries, ledger):
    if not entries:
        raise AppError("EMPTY_JOURNAL")
    plan = []
    debit = 0
    credit = 0
    for entry in entries:
        amount_debit = entry["debit_cents"]
        amount_credit = entry["credit_cents"]
        if (
            type(amount_debit) is not int
            or type(amount_credit) is not int
            or amount_debit < 0
            or amount_credit < 0
            or (amount_debit > 0 and amount_credit > 0)
            or (amount_debit == 0 and amount_credit == 0)
        ):
            raise AppError("INVALID_ENTRY")
        if ledger.known(entry["account"]) is not True:
            raise AppError("UNKNOWN_ACCOUNT")
        debit += amount_debit
        credit += amount_credit
        plan.append(entry)
    if debit != credit:
        raise AppError("UNBALANCED")
    for entry in plan:
        ledger.post(entry["account"], entry["debit_cents"], entry["credit_cents"])
    return {"posted": len(plan)}
'''
    py_wrong = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def post_journal(entries, ledger):
    if not entries:
        raise AppError("EMPTY_JOURNAL")
    debit = 0
    credit = 0
    for entry in entries:
        amount_debit = entry["debit_cents"]
        amount_credit = entry["credit_cents"]
        if (
            type(amount_debit) is not int
            or type(amount_credit) is not int
            or amount_debit < 0
            or amount_credit < 0
            or (amount_debit > 0 and amount_credit > 0)
            or (amount_debit == 0 and amount_credit == 0)
        ):
            raise AppError("INVALID_ENTRY")
        if ledger.known(entry["account"]) is not True:
            raise AppError("UNKNOWN_ACCOUNT")
        ledger.post(entry["account"], amount_debit, amount_credit)
        debit += amount_debit
        credit += amount_credit
    if debit != credit:
        raise AppError("UNBALANCED")
    return {"posted": len(entries)}
'''
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function bad(entry) {
  const d = entry.debit_cents;
  const c = entry.credit_cents;
  if (typeof d !== "number" || typeof c !== "number" || !Number.isInteger(d) || !Number.isInteger(c)) return true;
  if (d < 0 || c < 0) return true;
  if (d > 0 && c > 0) return true;
  if (d === 0 && c === 0) return true;
  return false;
}

export function post_journal(entries, ledger) {
  if (!entries.length) throw new AppError("EMPTY_JOURNAL");
  const plan = [];
  let debit = 0;
  let credit = 0;
  for (const entry of entries) {
    if (bad(entry)) throw new AppError("INVALID_ENTRY");
    if (ledger.known(entry.account) !== true) throw new AppError("UNKNOWN_ACCOUNT");
    debit += entry.debit_cents;
    credit += entry.credit_cents;
    plan.push(entry);
  }
  if (debit !== credit) throw new AppError("UNBALANCED");
  for (const entry of plan) ledger.post(entry.account, entry.debit_cents, entry.credit_cents);
  return { posted: plan.length };
}
'''
    ts_wrong = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function bad(entry) {
  const d = entry.debit_cents;
  const c = entry.credit_cents;
  if (typeof d !== "number" || typeof c !== "number" || !Number.isInteger(d) || !Number.isInteger(c)) return true;
  if (d < 0 || c < 0) return true;
  if (d > 0 && c > 0) return true;
  if (d === 0 && c === 0) return true;
  return false;
}

export function post_journal(entries, ledger) {
  if (!entries.length) throw new AppError("EMPTY_JOURNAL");
  let debit = 0;
  let credit = 0;
  for (const entry of entries) {
    if (bad(entry)) throw new AppError("INVALID_ENTRY");
    if (ledger.known(entry.account) !== true) throw new AppError("UNKNOWN_ACCOUNT");
    ledger.post(entry.account, entry.debit_cents, entry.credit_cents);
    debit += entry.debit_cents;
    credit += entry.credit_cents;
  }
  if (debit !== credit) throw new AppError("UNBALANCED");
  return { posted: entries.length };
}
'''
    ports = {"ledger": {"known": lookup([(["cash"], True), (["sales"], True)]), "post": {"returns": None}}}
    balanced = [
        {"account": "cash", "debit_cents": 500, "credit_cents": 0},
        {"account": "sales", "debit_cents": 0, "credit_cents": 500},
    ]
    unbalanced = [
        {"account": "cash", "debit_cents": 500, "credit_cents": 0},
        {"account": "sales", "debit_cents": 0, "credit_cents": 400},
    ]
    cases = [
        case("balanced", "public", [step("post_journal", [balanced], ret({"posted": 2}), ports, ["ledger"])]),
        case("empty", "public", [step("post_journal", [[]], err("EMPTY_JOURNAL"), ports, ["ledger"])]),
        case("unbalanced_posts_nothing", "hidden", [step("post_journal", [unbalanced], err("UNBALANCED", forbidden=["ledger.post"]), ports, ["ledger"])]),
        case("second_unknown_posts_nothing", "hidden", [step("post_journal", [[{"account": "cash", "debit_cents": 500, "credit_cents": 0}, {"account": "ghost", "debit_cents": 0, "credit_cents": 500}]], err("UNKNOWN_ACCOUNT", forbidden=["ledger.post"]), ports, ["ledger"])]),
    ]
    return make_task(
        task_id="post-journal",
        archetype="partial-effects",
        kind="implement",
        split="holdout",
        entry_py="journal.py",
        entry_ts="journal.ts",
        task_md="""
Add post_journal(entries, ledger) for a double-entry batch. Each entry is `{account, debit_cents, credit_cents}`. Exactly one of debit_cents and credit_cents is a positive integer and the other is 0. Anything else, including negatives, is INVALID_ENTRY. ledger.known(account) is true for an account we can post to; otherwise UNKNOWN_ACCOUNT. An empty batch is EMPTY_JOURNAL.

Add up debits and credits. If they differ, fail with UNBALANCED. Validate every entry and the totals before calling ledger.post(account, debit_cents, credit_cents). If anything fails, post nothing. When the batch is valid, post in order and return `{posted: n}`.
""",
        reasons=[
            ("unbalanced_posts_nothing", "Debits and credits differ, so the request says to post nothing. The cash line must not be posted before the imbalance is noticed."),
            ("second_unknown_posts_nothing", "An unknown account fails the batch. The request says to validate every entry before posting, so the earlier cash line is not posted either."),
        ],
        cases=cases,
        py=pack("journal.py", py_stub([("post_journal", "entries, ledger")]), py_ref, py_wrong),
        ts=pack("journal.ts", ts_stub([("post_journal", "entries, ledger")]), ts_ref, ts_wrong),
    )
