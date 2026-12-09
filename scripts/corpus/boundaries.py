"""Boundary and off-by-one tasks."""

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
        invoice_pages(),
        shift_coverage(),
        coupon_validity(),
        log_range(),
        cursor_products(),
        tax_brackets(),
        booking_slots(),
    ]


def invoice_pages():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def page_invoices(invoices, page, page_size):
    if type(page) is not int or type(page_size) is not int or page < 1 or page_size < 1:
        raise AppError("INVALID_PAGE")
    pages = 0 if not invoices else (len(invoices) + page_size - 1) // page_size
    start = (page - 1) * page_size
    return {"invoices": list(invoices[start:start + page_size]), "page": page, "pages": pages}
'''
    py_wrong = py_ref.replace(
        "pages = 0 if not invoices else (len(invoices) + page_size - 1) // page_size",
        "pages = 0 if not invoices else len(invoices) // page_size",
    )
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function page_invoices(invoices, page, pageSize) {
  if (!Number.isInteger(page) || !Number.isInteger(pageSize) || page < 1 || pageSize < 1) {
    throw new AppError("INVALID_PAGE");
  }
  const pages = invoices.length === 0 ? 0 : Math.floor((invoices.length + pageSize - 1) / pageSize);
  const start = (page - 1) * pageSize;
  return { invoices: invoices.slice(start, start + pageSize), page, pages };
}
'''
    ts_wrong = ts_ref.replace(
        "const pages = invoices.length === 0 ? 0 : Math.floor((invoices.length + pageSize - 1) / pageSize);",
        "const pages = invoices.length === 0 ? 0 : Math.floor(invoices.length / pageSize);",
    )
    rows = ["a", "b", "c", "d", "e"]
    cases = [
        case("first_page", "public", [step("page_invoices", [rows[:4], 1, 2], ret({"invoices": ["a", "b"], "page": 1, "pages": 2}))]),
        case("second_page_exact", "public", [step("page_invoices", [rows[:4], 2, 2], ret({"invoices": ["c", "d"], "page": 2, "pages": 2}))]),
        case("empty_list", "public", [step("page_invoices", [[], 1, 5], ret({"invoices": [], "page": 1, "pages": 0}))]),
        case("page_zero", "public", [step("page_invoices", [rows, 0, 2], err("INVALID_PAGE"))]),
        case("partial_last_page", "hidden", [step("page_invoices", [rows, 3, 2], ret({"invoices": ["e"], "page": 3, "pages": 3}))]),
        case("past_the_end", "hidden", [step("page_invoices", [rows, 4, 2], ret({"invoices": [], "page": 4, "pages": 3}))]),
    ]
    return make_task(
        task_id="invoice-pages",
        archetype="boundaries",
        kind="implement",
        split="dev",
        entry_py="pages.py",
        entry_ts="pages.ts",
        task_md="""
Add page_invoices(invoices, page, page_size). page is 1-based: page 1 is the first page_size invoices. Take the half-open slice starting at (page - 1) * page_size.

pages is how many pages you need to cover the list, or 0 when the list is empty. A short last page still counts, so 5 invoices with page_size 2 is 3 pages. A page past the end returns an empty list and does not raise. page < 1 or page_size < 1 is INVALID_PAGE.

Return `{invoices, page, pages}`. Do not reorder the invoices.
""",
        reasons=[
            ("partial_last_page", "The request says a short last page still counts, and gives 5 invoices with page_size 2 as 3 pages. Page 3 is the last invoice, not an error."),
            ("past_the_end", "The request says a page past the end returns an empty list and does not raise. pages stays 3 for 5 invoices of size 2."),
        ],
        cases=cases,
        py=pack("pages.py", py_stub([("page_invoices", "invoices, page, page_size")]), py_ref, py_wrong),
        ts=pack("pages.ts", ts_stub([("page_invoices", "invoices, page, pageSize")]), ts_ref, ts_wrong),
    )


def shift_coverage():
    shifts_starter = '''def shift_length(shift):
    return shift["end"] - shift["start"]


def overlaps(a, b):
    return a["start"] <= b["end"] and b["start"] <= a["end"]
'''
    shifts_wrong = '''def shift_length(shift):
    return shift["end"] - shift["start"]


def overlaps(a, b):
    return a["start"] < b["end"] and b["start"] <= a["end"]
'''
    shifts_ref = '''def shift_length(shift):
    return shift["end"] - shift["start"]


def overlaps(a, b):
    return a["start"] < b["end"] and b["start"] < a["end"]
'''
    schedule_py = '''from errors import AppError
from shifts import overlaps, shift_length


def assignable(existing, candidate):
    if candidate["start"] >= candidate["end"]:
        raise AppError("INVALID_WINDOW")
    for shift in existing:
        if overlaps(shift, candidate):
            raise AppError("OVERLAP")
    return {"ok": True}
'''
    shifts_starter_ts = '''export function shift_length(shift) {
  return shift.end - shift.start;
}

export function overlaps(a, b) {
  return a.start <= b.end && b.start <= a.end;
}
'''
    shifts_wrong_ts = '''export function shift_length(shift) {
  return shift.end - shift.start;
}

export function overlaps(a, b) {
  return a.start < b.end && b.start <= a.end;
}
'''
    shifts_ref_ts = '''export function shift_length(shift) {
  return shift.end - shift.start;
}

export function overlaps(a, b) {
  return a.start < b.end && b.start < a.end;
}
'''
    schedule_ts = '''import { AppError } from "./errors.ts";
import { overlaps, shift_length } from "./shifts.ts";

export { shift_length, overlaps };

export function assignable(existing, candidate) {
  if (candidate.start >= candidate.end) throw new AppError("INVALID_WINDOW");
  for (const shift of existing) {
    if (overlaps(shift, candidate)) throw new AppError("OVERLAP");
  }
  return { ok: true };
}
'''
    def py_files(shifts):
        return {"errors.py": PY_ERROR, "shifts.py": shifts, "schedule.py": schedule_py}

    def ts_files(shifts):
        return {"errors.ts": TS_ERROR, "shifts.ts": shifts, "schedule.ts": schedule_ts}

    nine = {"start": 9 * 60, "end": 12 * 60}
    cases = [
        case("length", "public", [step("shift_length", [nine], ret(180))]),
        case("gap", "public", [step("assignable", [[nine], {"start": 13 * 60, "end": 17 * 60}], ret({"ok": True}))]),
        case("real_overlap", "public", [step("assignable", [[nine], {"start": 11 * 60, "end": 15 * 60}], err("OVERLAP"))]),
        case("empty_window", "public", [step("assignable", [[], {"start": 9 * 60, "end": 9 * 60}], err("INVALID_WINDOW"))]),
        case("touches_end", "hidden", [step("assignable", [[nine], {"start": 12 * 60, "end": 15 * 60}], ret({"ok": True}))]),
        case("touches_start", "hidden", [step("assignable", [[nine], {"start": 8 * 60, "end": 9 * 60}], ret({"ok": True}))]),
    ]
    return make_task(
        task_id="shift-coverage",
        archetype="boundaries",
        kind="edit",
        split="dev",
        entry_py="schedule.py",
        entry_ts="schedule.ts",
        task_md="""
Shifts are half-open windows [start, end) in minutes from midnight. shift_length is end - start and other reports use it, so leave that alone.

overlaps is wrong: a shift that starts exactly when another ends is currently treated as overlapping. It should not. Two shifts overlap only when one starts before the other ends, using both directions. [9:00, 12:00) and [12:00, 15:00) do not overlap. [9:00, 12:00) and [11:00, 15:00) do.

assignable(existing, candidate) returns {ok: true} when the candidate fits. A candidate with start >= end is INVALID_WINDOW. An overlap is OVERLAP. Fix overlaps; do not special-case assignable with a one-off comparison.
""",
        reasons=[
            ("touches_end", "The request says [9:00, 12:00) and [12:00, 15:00) do not overlap because the windows are half-open."),
            ("touches_start", "The same half-open rule applies on the other side: a shift that ends exactly when the candidate starts does not overlap."),
        ],
        cases=cases,
        py={"starter": py_files(shifts_starter), "reference": py_files(shifts_ref), "wrong": py_files(shifts_wrong)},
        ts={"starter": ts_files(shifts_starter_ts), "reference": ts_files(shifts_ref_ts), "wrong": ts_files(shifts_wrong_ts)},
    )


def coupon_validity():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def check_coupon(code, now, catalog):
    if code == "":
        raise AppError("UNKNOWN_COUPON")
    found = catalog.get(code)
    if found is None:
        raise AppError("UNKNOWN_COUPON")
    return {"active": found["start"] <= now < found["end"]}
'''
    py_wrong = py_ref.replace("found[\"start\"] <= now < found[\"end\"]", "found[\"start\"] <= now <= found[\"end\"]")
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function check_coupon(code, now, catalog) {
  if (code === "") throw new AppError("UNKNOWN_COUPON");
  const found = catalog.get(code);
  if (found === null || found === undefined) throw new AppError("UNKNOWN_COUPON");
  return { active: found.start <= now && now < found.end };
}
'''
    ts_wrong = ts_ref.replace("found.start <= now && now < found.end", "found.start <= now && now <= found.end")
    ports = {"catalog": {"get": lookup([(["SAVE10"], {"start": 100, "end": 200})])}}
    cases = [
        case("middle", "public", [step("check_coupon", ["SAVE10", 150], ret({"active": True}), ports, ["catalog"])]),
        case("unknown", "public", [step("check_coupon", ["NOPE", 150], err("UNKNOWN_COUPON"), ports, ["catalog"])]),
        case("opens_at_start", "hidden", [step("check_coupon", ["SAVE10", 100], ret({"active": True}), ports, ["catalog"])]),
        case("expires_at_end", "hidden", [step("check_coupon", ["SAVE10", 200], ret({"active": False}), ports, ["catalog"])]),
    ]
    return make_task(
        task_id="coupon-validity",
        archetype="boundaries",
        kind="implement",
        split="dev",
        entry_py="coupons.py",
        entry_ts="coupons.ts",
        task_md="""
Add check_coupon(code, now, catalog). catalog.get(code) returns {start, end} in epoch milliseconds, or null. An empty code or a missing coupon is UNKNOWN_COUPON.

The coupon is active when start <= now < end. The start instant is active. The end instant is already expired. Return {active: true} or {active: false}. now is passed in; do not read the wall clock.
""",
        reasons=[
            ("opens_at_start", "The request says the start instant is active: start <= now."),
            ("expires_at_end", "The request says the end instant is already expired, so now == end is not active."),
        ],
        cases=cases,
        py=pack("coupons.py", py_stub([("check_coupon", "code, now, catalog")]), py_ref, py_wrong),
        ts=pack("coupons.ts", ts_stub([("check_coupon", "code, now, catalog")]), ts_ref, ts_wrong),
    )


def log_range():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def slice_logs(entries, from_seq, to_seq):
    if type(from_seq) is not int or type(to_seq) is not int or from_seq < 0 or to_seq < 0 or from_seq > to_seq:
        raise AppError("INVALID_RANGE")
    return [dict(entry) for entry in entries if from_seq <= entry["seq"] < to_seq]
'''
    py_wrong = py_ref.replace('from_seq <= entry["seq"] < to_seq', 'from_seq <= entry["seq"] <= to_seq')
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function slice_logs(entries, fromSeq, toSeq) {
  if (!Number.isInteger(fromSeq) || !Number.isInteger(toSeq) || fromSeq < 0 || toSeq < 0 || fromSeq > toSeq) {
    throw new AppError("INVALID_RANGE");
  }
  return entries.filter((entry) => fromSeq <= entry.seq && entry.seq < toSeq).map((entry) => ({ ...entry }));
}
'''
    ts_wrong = ts_ref.replace("entry.seq < toSeq", "entry.seq <= toSeq")
    entries = [{"seq": 1, "msg": "a"}, {"seq": 5, "msg": "b"}, {"seq": 10, "msg": "c"}]
    cases = [
        case("middle_gap_end", "public", [step("slice_logs", [entries, 1, 6], ret([{"seq": 1, "msg": "a"}, {"seq": 5, "msg": "b"}]))]),
        case("empty_gap", "public", [step("slice_logs", [entries, 0, 0], ret([]))]),
        case("reversed", "public", [step("slice_logs", [entries, 3, 1], err("INVALID_RANGE"))]),
        case("excludes_end", "hidden", [step("slice_logs", [entries, 1, 5], ret([{"seq": 1, "msg": "a"}]))]),
        case("empty_when_equal", "hidden", [step("slice_logs", [entries, 5, 5], ret([]))]),
    ]
    return make_task(
        task_id="log-range",
        archetype="boundaries",
        kind="implement",
        split="dev",
        entry_py="logs.py",
        entry_ts="logs.ts",
        task_md="""
Add slice_logs(entries, from_seq, to_seq). entries are `{seq, msg}` and may be unsorted; keep the order you were given. Include a line when from_seq <= seq < to_seq. from_seq == to_seq is an empty slice, even if a line has that seq.

Negative bounds, or from_seq > to_seq, is INVALID_RANGE. Return a new list of new objects. Do not drop lines that fall inside the range.
""",
        reasons=[
            ("excludes_end", "The range is half-open: seq equal to to_seq is not included. Line 5 is the end bound of [1, 5) and stays out."),
            ("empty_when_equal", "The request says from_seq == to_seq is an empty slice even when a line has that seq. Line 5 is not returned for [5, 5)."),
        ],
        cases=cases,
        py=pack("logs.py", py_stub([("slice_logs", "entries, from_seq, to_seq")]), py_ref, py_wrong),
        ts=pack("logs.ts", ts_stub([("slice_logs", "entries, fromSeq, toSeq")]), ts_ref, ts_wrong),
    )


def cursor_products():
    catalog_starter = '''from errors import AppError


def list_products(products, cursor, limit):
    if type(limit) is not int or limit < 1 or limit > 100:
        raise AppError("INVALID_LIMIT")
    start = 0
    if cursor is not None:
        ids = [product["id"] for product in products]
        if cursor not in ids:
            raise AppError("UNKNOWN_CURSOR")
        start = ids.index(cursor)
    items = [dict(product) for product in products[start:start + limit]]
    if not items or start + len(items) >= len(products):
        next_cursor = None
    else:
        next_cursor = items[-1]["id"]
    return {"items": items, "next_cursor": next_cursor}
'''
    catalog_ref = catalog_starter.replace("start = ids.index(cursor)\n", "start = ids.index(cursor) + 1\n")
    catalog_starter_ts = '''import { AppError } from "./errors.ts";

export function list_products(products, cursor, limit) {
  if (!Number.isInteger(limit) || limit < 1 || limit > 100) throw new AppError("INVALID_LIMIT");
  let start = 0;
  if (cursor !== null && cursor !== undefined) {
    const ids = products.map((product) => product.id);
    const index = ids.indexOf(cursor);
    if (index < 0) throw new AppError("UNKNOWN_CURSOR");
    start = index;
  }
  const items = products.slice(start, start + limit).map((product) => ({ ...product }));
  const nextCursor = !items.length || start + items.length >= products.length ? null : items[items.length - 1].id;
  return { items, next_cursor: nextCursor };
}
'''
    catalog_ref_ts = catalog_starter_ts.replace("start = index;", "start = index + 1;")
    products = [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}, {"id": "c", "name": "C"}, {"id": "d", "name": "D"}]
    cases = [
        case(
            "first_page",
            "public",
            [step("list_products", [products, None, 2], ret({"items": [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}], "next_cursor": "b"}))],
        ),
        case("bad_limit", "public", [step("list_products", [products, None, 0], err("INVALID_LIMIT"))]),
        case("unknown_cursor", "public", [step("list_products", [products, "z", 2], err("UNKNOWN_CURSOR"))]),
        case(
            "after_cursor",
            "hidden",
            [step("list_products", [products, "b", 2], ret({"items": [{"id": "c", "name": "C"}, {"id": "d", "name": "D"}], "next_cursor": None}))],
        ),
        case("cursor_on_last", "hidden", [step("list_products", [products, "d", 2], ret({"items": [], "next_cursor": None}))]),
    ]
    py = {
        "starter": {**PY_ERRORS, "catalog.py": catalog_starter},
        "reference": {**PY_ERRORS, "catalog.py": catalog_ref},
        "wrong": {**PY_ERRORS, "catalog.py": catalog_starter},
    }
    ts = {
        "starter": {**TS_ERRORS, "catalog.ts": catalog_starter_ts},
        "reference": {**TS_ERRORS, "catalog.ts": catalog_ref_ts},
        "wrong": {**TS_ERRORS, "catalog.ts": catalog_starter_ts},
    }
    return make_task(
        task_id="cursor-products",
        archetype="boundaries",
        kind="edit",
        split="dev",
        entry_py="catalog.py",
        entry_ts="catalog.ts",
        task_md="""
list_products pages a catalog that is already sorted by id. A null cursor starts at the beginning. Otherwise the cursor is the id of the last product the caller already has, and the next page starts at the following product. Do not return the cursor product again.

limit is an integer from 1 to 100; anything else is INVALID_LIMIT. An id that is not in the catalog is UNKNOWN_CURSOR. Return `{items, next_cursor}`. next_cursor is the id of the last item in this page, or null when the page reaches the end, including when the page is empty. Copy the product objects; do not hand back the live catalog rows.
""",
        reasons=[
            ("after_cursor", "The cursor is the last id the caller already has, so a cursor of b starts at c, not at b again."),
            ("cursor_on_last", "When the cursor is the last product, the next page is empty and next_cursor is null. The last product is not repeated."),
        ],
        cases=cases,
        py=py,
        ts=ts,
    )


def tax_brackets():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def bracket_name(income_cents, brackets):
    if type(income_cents) is not int or income_cents < 0:
        raise AppError("INVALID_AMOUNT")
    for bracket in brackets:
        ceiling = bracket["ceiling"]
        if income_cents >= bracket["floor"] and (ceiling is None or income_cents < ceiling):
            return {"bracket": bracket["name"]}
    raise AppError("NO_BRACKET")
'''
    py_wrong = py_ref.replace("income_cents < ceiling", "income_cents <= ceiling")
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function bracket_name(incomeCents, brackets) {
  if (!Number.isInteger(incomeCents) || incomeCents < 0) throw new AppError("INVALID_AMOUNT");
  for (const bracket of brackets) {
    if (incomeCents >= bracket.floor && (bracket.ceiling === null || incomeCents < bracket.ceiling)) {
      return { bracket: bracket.name };
    }
  }
  throw new AppError("NO_BRACKET");
}
'''
    ts_wrong = ts_ref.replace("incomeCents < bracket.ceiling", "incomeCents <= bracket.ceiling")
    brackets = [{"name": "low", "floor": 0, "ceiling": 10000}, {"name": "high", "floor": 10000, "ceiling": None}]
    cases = [
        case("inside_low", "public", [step("bracket_name", [5000, brackets], ret({"bracket": "low"}))]),
        case("negative", "public", [step("bracket_name", [-1, brackets], err("INVALID_AMOUNT"))]),
        case("exact_ceiling", "hidden", [step("bracket_name", [10000, brackets], ret({"bracket": "high"}))]),
        case("zero", "hidden", [step("bracket_name", [0, brackets], ret({"bracket": "low"}))]),
    ]
    return make_task(
        task_id="tax-brackets",
        archetype="boundaries",
        kind="implement",
        split="holdout",
        entry_py="brackets.py",
        entry_ts="brackets.ts",
        task_md="""
Add bracket_name(income_cents, brackets). brackets are sorted and each is `{name, floor, ceiling}` in cents. ceiling is null on the top bracket. A bracket covers [floor, ceiling): income equal to the ceiling belongs to the next bracket. For example, income of exactly 10000 is not in a bracket whose ceiling is 10000.

Negative income is INVALID_AMOUNT. If no bracket matches, raise NO_BRACKET. Return `{bracket: name}`.
""",
        reasons=[
            ("exact_ceiling", "The request says a bracket is [floor, ceiling) and that an income of exactly 10000 is not in the bracket whose ceiling is 10000. It falls in the next bracket."),
            ("zero", "The low bracket starts at 0 and the start is inclusive, so an income of 0 is still in that bracket."),
        ],
        cases=cases,
        py=pack("brackets.py", py_stub([("bracket_name", "income_cents, brackets")]), py_ref, py_wrong),
        ts=pack("brackets.ts", ts_stub([("bracket_name", "incomeCents, brackets")]), ts_ref, ts_wrong),
    )


def booking_slots():
    slots_starter = '''def slot_length(slot):
    return slot["end"] - slot["start"]


def overlaps(a, b):
    return a["start"] <= b["end"] and b["start"] <= a["end"]
'''
    slots_ref = slots_starter.replace(
        'return a["start"] <= b["end"] and b["start"] <= a["end"]',
        'return a["start"] < b["end"] and b["start"] < a["end"]',
    )
    slots_starter_ts = '''export function slot_length(slot) {
  return slot.end - slot.start;
}

export function overlaps(a, b) {
  return a.start <= b.end && b.start <= a.end;
}
'''
    slots_ref_ts = slots_starter_ts.replace(
        "return a.start <= b.end && b.start <= a.end;",
        "return a.start < b.end && b.start < a.end;",
    )
    book_py = '''from errors import AppError
from slots import overlaps, slot_length


def can_book(existing, request):
    if request["start"] >= request["end"]:
        raise AppError("INVALID_SLOT")
    for slot in existing:
        if overlaps(slot, request):
            raise AppError("OVERLAP")
    return {"ok": True}
'''
    book_ts = '''import { AppError } from "./errors.ts";
import { overlaps, slot_length } from "./slots.ts";

export { slot_length };

export function can_book(existing, request) {
  if (request.start >= request.end) throw new AppError("INVALID_SLOT");
  for (const slot of existing) {
    if (overlaps(slot, request)) throw new AppError("OVERLAP");
  }
  return { ok: true };
}
'''
    held = {"start": 0, "end": 30}
    cases = [
        case("length", "public", [step("slot_length", [held], ret(30))]),
        case("separated", "public", [step("can_book", [[held], {"start": 40, "end": 60}], ret({"ok": True}))]),
        case("overlaps", "public", [step("can_book", [[held], {"start": 20, "end": 40}], err("OVERLAP"))]),
        case("back_to_back", "hidden", [step("can_book", [[held], {"start": 30, "end": 50}], ret({"ok": True}))]),
        case("ends_at_start", "hidden", [step("can_book", [[held], {"start": -15, "end": 0}], ret({"ok": True}))]),
    ]
    def py(slots):
        return {"errors.py": PY_ERROR, "slots.py": slots, "bookings.py": book_py}

    def ts(slots):
        return {"errors.ts": TS_ERROR, "slots.ts": slots, "bookings.ts": book_ts}

    return make_task(
        task_id="booking-slots",
        archetype="boundaries",
        kind="edit",
        split="holdout",
        entry_py="bookings.py",
        entry_ts="bookings.ts",
        task_md="""
Court bookings are half-open [start, end) in minutes. slot_length is end - start; the occupancy report uses it, so do not change it.

overlaps currently treats a booking that starts at the previous end as a conflict. Back-to-back bookings are allowed. [0, 30) and [30, 50) do not overlap. [0, 30) and [20, 40) do.

can_book(existing, request) returns {ok: true} when the request fits. start >= end is INVALID_SLOT. A real overlap is OVERLAP. Fix overlaps rather than adding a special case in can_book.
""",
        reasons=[
            ("back_to_back", "The request says [0, 30) and [30, 50) do not overlap. A booking that starts at the previous end is allowed."),
            ("ends_at_start", "Half-open windows also allow a booking that ends exactly where the existing one starts."),
        ],
        cases=cases,
        py={"starter": py(slots_starter), "reference": py(slots_ref), "wrong": py(slots_starter)},
        ts={"starter": ts(slots_starter_ts), "reference": ts(slots_ref_ts), "wrong": ts(slots_starter_ts)},
    )
