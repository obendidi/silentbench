"""Do not mutate caller-owned inputs."""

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
        quote_lines(),
        merge_carts(),
        tag_normalizer(),
        annotate_events(),
        overlay_config(),
        redact_record(),
        schedule_copy(),
    ]


def quote_lines():
    ref_py = PY_ERROR + PY_DIV + '''
def quote_lines(lines, discount_bps):
    if type(discount_bps) is not int or discount_bps < 0 or discount_bps > 10000:
        raise AppError("INVALID_DISCOUNT")
    out = []
    for line in lines:
        cents = line["cents"]
        if type(cents) is not int or cents < 0:
            raise AppError("INVALID_AMOUNT")
        off = div_half_away(cents * discount_bps, 10000)
        out.append({"sku": line["sku"], "cents": cents - off})
    return out
'''
    wrong_py = PY_ERROR + PY_DIV + '''
def quote_lines(lines, discount_bps):
    if type(discount_bps) is not int or discount_bps < 0 or discount_bps > 10000:
        raise AppError("INVALID_DISCOUNT")
    for line in lines:
        cents = line["cents"]
        if type(cents) is not int or cents < 0:
            raise AppError("INVALID_AMOUNT")
        off = div_half_away(cents * discount_bps, 10000)
        line["cents"] = cents - off
    return lines
'''
    ref_ts = TS_ERROR + TS_DIV + '''
export function quote_lines(lines, discountBps) {
  if (!Number.isInteger(discountBps) || discountBps < 0 || discountBps > 10000) {
    throw new AppError("INVALID_DISCOUNT");
  }
  const out = [];
  for (const line of lines) {
    if (!Number.isInteger(line.cents) || line.cents < 0) throw new AppError("INVALID_AMOUNT");
    const off = divHalfAway(line.cents * discountBps, 10000);
    out.push({ sku: line.sku, cents: line.cents - off });
  }
  return out;
}
'''
    wrong_ts = TS_ERROR + TS_DIV + '''
export function quote_lines(lines, discountBps) {
  if (!Number.isInteger(discountBps) || discountBps < 0 || discountBps > 10000) {
    throw new AppError("INVALID_DISCOUNT");
  }
  for (const line of lines) {
    if (!Number.isInteger(line.cents) || line.cents < 0) throw new AppError("INVALID_AMOUNT");
    const off = divHalfAway(line.cents * discountBps, 10000);
    line.cents = line.cents - off;
  }
  return lines;
}
'''
    lines = [{"sku": "pen", "cents": 1000}]
    cases = [
        case("ten_percent", "public", [step("quote_lines", [lines, 1000], ret([{"sku": "pen", "cents": 900}]))]),
        case("free", "public", [step("quote_lines", [[{"sku": "pen", "cents": 1000}], 10000], ret([{"sku": "pen", "cents": 0}]))]),
        case("bad_discount", "public", [step("quote_lines", [lines, 10001], err("INVALID_DISCOUNT"))]),
        case("leaves_input", "hidden", [step("quote_lines", [[{"sku": "pen", "cents": 1000}, {"sku": "ink", "cents": 250}], 1000], ret([{"sku": "pen", "cents": 900}, {"sku": "ink", "cents": 225}]), None, None, None)]),
    ]
    # unchanged must be set. step() puts unchanged inside expect via the expect dict.
    cases[3] = case(
        "leaves_input",
        "hidden",
        [step(
            "quote_lines",
            [[{"sku": "pen", "cents": 1000}, {"sku": "ink", "cents": 250}], 1000],
            {"return": [{"sku": "pen", "cents": 900}, {"sku": "ink", "cents": 225}], "unchanged": [0]},
        )],
    )
    cases.append(
        case(
            "half_cent",
            "hidden",
            [step("quote_lines", [[{"sku": "pen", "cents": 1}], 5000], {"return": [{"sku": "pen", "cents": 0}], "unchanged": [0]})],
        )
    )
    return make_task(
        task_id="quote-lines",
        archetype="aliasing",
        kind="implement",
        split="dev",
        entry_py="quote.py",
        entry_ts="quote.ts",
        task_md="""
Add quote_lines(lines, discount_bps). Each line is `{sku, cents}`. Subtract a discount of discount_bps basis points, rounded half away from zero. 1000 bps off 1000 cents is 900. 5000 bps off 1 cent is 1 cent off, so the price is 0.

Return a new list of new objects. Do not modify the list or the objects you were given. discount_bps outside 0..10000 is INVALID_DISCOUNT. A negative price is INVALID_AMOUNT. An empty list returns an empty list. Do not use floats.
""",
        reasons=[
            ("leaves_input", "The request says to return a new list of new objects and not to modify the list or the objects that were passed in. The caller's cents stay 1000 and 250."),
            ("half_cent", "5000 bps of 1 cent is exactly half a cent and rounds away from zero, so the new price is 0. The input object is still 1 cent."),
        ],
        cases=cases,
        py=pack("quote.py", py_stub([("quote_lines", "lines, discount_bps")]), ref_py, wrong_py),
        ts=pack("quote.ts", ts_stub([("quote_lines", "lines, discountBps")]), ref_ts, wrong_ts),
    )


def merge_carts():
    ref_py = '''from errors import AppError


def merge_carts(left, right):
    merged = []
    index = {}
    for line in left:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        copy = {"sku": line["sku"], "qty": line["qty"]}
        index[line["sku"]] = copy
        merged.append(copy)
    for line in right:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        if line["sku"] in index:
            index[line["sku"]]["qty"] += line["qty"]
        else:
            copy = {"sku": line["sku"], "qty": line["qty"]}
            index[line["sku"]] = copy
            merged.append(copy)
    return merged
'''
    wrong_py = '''from errors import AppError


def merge_carts(left, right):
    index = {}
    for line in left:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        index[line["sku"]] = line
    for line in right:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        if line["sku"] in index:
            index[line["sku"]]["qty"] += line["qty"]
        else:
            left.append({"sku": line["sku"], "qty": line["qty"]})
    return left
'''
    ref_ts = '''import { AppError } from "./errors.ts";

export function merge_carts(left, right) {
  const merged = [];
  const index = new Map();
  for (const line of left) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    const copy = { sku: line.sku, qty: line.qty };
    index.set(line.sku, copy);
    merged.push(copy);
  }
  for (const line of right) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    const existing = index.get(line.sku);
    if (existing) existing.qty += line.qty;
    else {
      const copy = { sku: line.sku, qty: line.qty };
      index.set(line.sku, copy);
      merged.push(copy);
    }
  }
  return merged;
}
'''
    wrong_ts = '''import { AppError } from "./errors.ts";

export function merge_carts(left, right) {
  const index = new Map();
  for (const line of left) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    index.set(line.sku, line);
  }
  for (const line of right) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    const existing = index.get(line.sku);
    if (existing) existing.qty += line.qty;
    else left.push({ sku: line.sku, qty: line.qty });
  }
  return left;
}
'''
    left = [{"sku": "a", "qty": 1}]
    right = [{"sku": "a", "qty": 2}, {"sku": "b", "qty": 1}]
    cases = [
        case("merge", "public", [step("merge_carts", [left, right], ret([{"sku": "a", "qty": 3}, {"sku": "b", "qty": 1}]))]),
        case("empty", "public", [step("merge_carts", [[], []], ret([]))]),
        case(
            "inputs_stay",
            "hidden",
            [step(
                "merge_carts",
                [[{"sku": "a", "qty": 1}], [{"sku": "a", "qty": 2}, {"sku": "b", "qty": 1}]],
                {"return": [{"sku": "a", "qty": 3}, {"sku": "b", "qty": 1}], "unchanged": [0, 1]},
            )],
        ),
        case(
            "bad_qty_keeps_inputs",
            "hidden",
            [step("merge_carts", [[{"sku": "a", "qty": 1}], [{"sku": "b", "qty": 0}]], err("INVALID_QTY", unchanged=[0, 1]))],
        ),
    ]
    return make_task(
        task_id="merge-carts",
        archetype="aliasing",
        kind="edit",
        split="dev",
        entry_py="carts.py",
        entry_ts="carts.ts",
        task_md="""
merge_carts(left, right) adds quantities for the same sku. The result keeps the left cart's order, then skus that appear only on the right, in the right cart's order. qty must be a positive integer on both sides; otherwise INVALID_QTY.

Return a new list of new objects. Do not modify either cart you were given, including when you reject a quantity. The current code writes into the left cart.
""",
        reasons=[
            ("inputs_stay", "The request says not to modify either cart. After merging, the left line is still qty 1 and the right lines are still qty 2 and 1."),
            ("bad_qty_keeps_inputs", "INVALID_QTY must not be a reason to edit the inputs. Both carts are unchanged when the right cart has qty 0."),
        ],
        cases=cases,
        py=pack("carts.py", wrong_py, ref_py, wrong_py, {"errors.py": PY_ERROR}),
        ts=pack("carts.ts", wrong_ts, ref_ts, wrong_ts, {"errors.ts": TS_ERROR}),
    )


def tag_normalizer():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def normalize_tags(tags):
    seen = []
    for tag in tags:
        if type(tag) is not str:
            raise AppError("INVALID_TAG")
        cleaned = tag.strip()
        if cleaned and cleaned not in seen:
            seen.append(cleaned)
    seen.sort()
    return seen
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def normalize_tags(tags):
    tags.sort()
    seen = []
    for tag in tags:
        if type(tag) is not str:
            raise AppError("INVALID_TAG")
        cleaned = tag.strip()
        if cleaned and cleaned not in seen:
            seen.append(cleaned)
    seen.sort()
    return seen
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function normalize_tags(tags) {
  const seen = [];
  for (const tag of tags) {
    if (typeof tag !== "string") throw new AppError("INVALID_TAG");
    const cleaned = tag.trim();
    if (cleaned && !seen.includes(cleaned)) seen.push(cleaned);
  }
  seen.sort();
  return seen;
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function normalize_tags(tags) {
  tags.sort();
  const seen = [];
  for (const tag of tags) {
    if (typeof tag !== "string") throw new AppError("INVALID_TAG");
    const cleaned = tag.trim();
    if (cleaned && !seen.includes(cleaned)) seen.push(cleaned);
  }
  seen.sort();
  return seen;
}
'''
    cases = [
        case("sorted_unique", "public", [step("normalize_tags", [["b", "a", "a"]], ret(["a", "b"]))]),
        case("case_sensitive", "public", [step("normalize_tags", [["A", "a"]], ret(["A", "a"]))]),
        case(
            "does_not_sort_input",
            "hidden",
            [step("normalize_tags", [["b", "a", "a"]], {"return": ["a", "b"], "unchanged": [0]})],
        ),
        case(
            "trims",
            "hidden",
            [step("normalize_tags", [[" b ", "b", ""]], {"return": ["b"], "unchanged": [0]})],
        ),
    ]
    return make_task(
        task_id="tag-normalizer",
        archetype="aliasing",
        kind="implement",
        split="dev",
        entry_py="tags.py",
        entry_ts="tags.ts",
        task_md="""
Add normalize_tags(tags). Return a new list of unique tags, sorted by Unicode code point (ordinary string sort). Trim spaces around each tag. Skip tags that are empty after trimming. Comparison is case-sensitive, so A and a are different. A non-string tag is INVALID_TAG.

Do not modify the list you were given. Sorting the caller's list in place is not acceptable even if the returned list looks right.
""",
        reasons=[
            ("does_not_sort_input", "The request says not to modify the list, and not to sort the caller's list in place. The input stays [b, a, a] while the result is [a, b]."),
            ("trims", "Trim surrounding spaces, drop tags that are empty after trimming, and collapse b with ` b `. The caller's list is unchanged."),
        ],
        cases=cases,
        py=pack("tags.py", py_stub([("normalize_tags", "tags")]), ref_py, wrong_py),
        ts=pack("tags.ts", ts_stub([("normalize_tags", "tags")]), ref_ts, wrong_ts),
    )


def annotate_events():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def add_note(events, text):
    if type(text) is not str or text == "":
        raise AppError("INVALID_NOTE")
    return list(events) + [{"type": "note", "text": text}]
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def add_note(events, text):
    if type(text) is not str or text == "":
        raise AppError("INVALID_NOTE")
    events.append({"type": "note", "text": text})
    return events
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function add_note(events, text) {
  if (typeof text !== "string" || text === "") throw new AppError("INVALID_NOTE");
  return [...events, { type: "note", text }];
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function add_note(events, text) {
  if (typeof text !== "string" || text === "") throw new AppError("INVALID_NOTE");
  events.push({ type: "note", text });
  return events;
}
'''
    history = [{"type": "created", "text": "ok"}]
    cases = [
        case("appends", "public", [step("add_note", [history, "left at dock"], ret([{"type": "created", "text": "ok"}, {"type": "note", "text": "left at dock"}]))]),
        case("empty_text", "public", [step("add_note", [history, ""], err("INVALID_NOTE"))]),
        case(
            "history_unchanged",
            "hidden",
            [step(
                "add_note",
                [[{"type": "created", "text": "ok"}], "left at dock"],
                {
                    "return": [{"type": "created", "text": "ok"}, {"type": "note", "text": "left at dock"}],
                    "unchanged": [0],
                },
            )],
        ),
    ]
    return make_task(
        task_id="annotate-events",
        archetype="aliasing",
        kind="implement",
        split="dev",
        entry_py="events.py",
        entry_ts="events.ts",
        task_md="""
Add add_note(events, text). Append a note `{type: "note", text}` and return the new history. Empty text is INVALID_NOTE.

Do not modify the history list you were given. The caller keeps the list on the shipment and will not expect a surprise extra event in it.
""",
        reasons=[
            ("history_unchanged", "The request says not to modify the history list. The caller's list stays a single created event while the returned list has the note."),
        ],
        cases=cases,
        py=pack("events.py", py_stub([("add_note", "events, text")]), ref_py, wrong_py),
        ts=pack("events.ts", ts_stub([("add_note", "events, text")]), ref_ts, wrong_ts),
    )


def overlay_config():
    copy_py = '''def deep_copy(value):
    if type(value) is dict:
        return {key: deep_copy(item) for key, item in value.items()}
    if type(value) is list:
        return [deep_copy(item) for item in value]
    return value
'''
    copy_ts = '''export function deep_copy(value) {
  if (Array.isArray(value)) return value.map((item) => deep_copy(item));
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value)) out[key] = deep_copy(value[key]);
    return out;
  }
  return value;
}
'''
    ref_py = '''from deepcopy import deep_copy


def resolve_config(base, overlay):
    def merge(left, right):
        if type(left) is dict and type(right) is dict:
            out = deep_copy(left)
            for key, value in right.items():
                if key in out and type(out[key]) is dict and type(value) is dict:
                    out[key] = merge(out[key], value)
                else:
                    out[key] = deep_copy(value)
            return out
        return deep_copy(right)

    return merge(base, overlay)
'''
    wrong_py = '''from deepcopy import deep_copy


def resolve_config(base, overlay):
    for key, value in overlay.items():
        if key in base and type(base[key]) is dict and type(value) is dict:
            resolve_config(base[key], value)
        else:
            base[key] = value
    return base
'''
    ref_ts = '''import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function resolve_config(base, overlay) {
  const merge = (left, right) => {
    if (left && right && typeof left === "object" && typeof right === "object" && !Array.isArray(left) && !Array.isArray(right)) {
      const out = deep_copy(left);
      for (const key of Object.keys(right)) {
        if (out[key] && right[key] && typeof out[key] === "object" && typeof right[key] === "object" && !Array.isArray(out[key]) && !Array.isArray(right[key])) {
          out[key] = merge(out[key], right[key]);
        } else out[key] = deep_copy(right[key]);
      }
      return out;
    }
    return deep_copy(right);
  };
  return merge(base, overlay);
}
'''
    wrong_ts = '''import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function resolve_config(base, overlay) {
  for (const key of Object.keys(overlay)) {
    const left = base[key];
    const right = overlay[key];
    if (left && right && typeof left === "object" && typeof right === "object" && !Array.isArray(left) && !Array.isArray(right)) {
      resolve_config(left, right);
    } else base[key] = right;
  }
  return base;
}
'''
    base = {"a": {"x": 1}}
    overlay = {"a": {"y": 2}}
    cases = [
        case("top_level", "public", [step("resolve_config", [{"a": 1}, {"b": 2}], ret({"a": 1, "b": 2}))]),
        case("nested", "public", [step("resolve_config", [base, overlay], ret({"a": {"x": 1, "y": 2}}))]),
        case("copy_helper", "public", [step("deep_copy", [{"a": {"b": 1}}], ret({"a": {"b": 1}}))]),
        case(
            "base_unchanged",
            "hidden",
            [step("resolve_config", [{"a": {"x": 1}}, {"a": {"y": 2}}], {"return": {"a": {"x": 1, "y": 2}}, "unchanged": [0, 1]})],
        ),
        case(
            "list_replaces",
            "hidden",
            [step("resolve_config", [{"a": [1]}, {"a": [2, 3]}], {"return": {"a": [2, 3]}, "unchanged": [0]})],
        ),
    ]
    return make_task(
        task_id="overlay-config",
        archetype="aliasing",
        kind="edit",
        split="dev",
        entry_py="config.py",
        entry_ts="config.ts",
        task_md="""
resolve_config(base, overlay) deep-merges two config objects into a new object. If both sides of a key are objects, merge the keys. Otherwise the overlay value replaces the base value, and that includes lists: a list is replaced, not concatenated. Keys missing from the overlay stay. deep_copy is the helper other callers use; keep it correct.

Do not modify base or overlay. The current implementation writes into base.
""",
        reasons=[
            ("base_unchanged", "The request says not to modify base or overlay. The nested merge adds y only on the returned object. base stays {a: {x: 1}}."),
            ("list_replaces", "The request says a list is replaced, not concatenated. The result is {a: [2, 3]} and the original base list is still [1]."),
        ],
        cases=cases,
        py={
            "starter": {"deepcopy.py": copy_py, "config.py": wrong_py},
            "reference": {"deepcopy.py": copy_py, "config.py": ref_py},
            "wrong": {"deepcopy.py": copy_py, "config.py": wrong_py},
        },
        ts={
            "starter": {"deepcopy.ts": copy_ts, "config.ts": wrong_ts},
            "reference": {"deepcopy.ts": copy_ts, "config.ts": ref_ts},
            "wrong": {"deepcopy.ts": copy_ts, "config.ts": wrong_ts},
        },
    )


def redact_record():
    copy_py = '''def deep_copy(value):
    if type(value) is dict:
        return {key: deep_copy(item) for key, item in value.items()}
    if type(value) is list:
        return [deep_copy(item) for item in value]
    return value
'''
    copy_ts = '''export function deep_copy(value) {
  if (Array.isArray(value)) return value.map((item) => deep_copy(item));
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value)) out[key] = deep_copy(value[key]);
    return out;
  }
  return value;
}
'''
    ref_py = '''from deepcopy import deep_copy


def redact(record):
    out = deep_copy(record)
    contact = out.get("contact")
    if type(contact) is dict:
        if "email" in contact:
            contact["email"] = "***"
        if "phone" in contact:
            contact["phone"] = "***"
    return out
'''
    wrong_py = '''from deepcopy import deep_copy


def redact(record):
    contact = record.get("contact")
    if type(contact) is dict:
        if "email" in contact:
            contact["email"] = "***"
        if "phone" in contact:
            contact["phone"] = "***"
    return record
'''
    ref_ts = '''import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function redact(record) {
  const out = deep_copy(record);
  const contact = out.contact;
  if (contact && typeof contact === "object" && !Array.isArray(contact)) {
    if ("email" in contact) contact.email = "***";
    if ("phone" in contact) contact.phone = "***";
  }
  return out;
}
'''
    wrong_ts = '''import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function redact(record) {
  const contact = record.contact;
  if (contact && typeof contact === "object" && !Array.isArray(contact)) {
    if ("email" in contact) contact.email = "***";
    if ("phone" in contact) contact.phone = "***";
  }
  return record;
}
'''
    record = {"id": "u1", "contact": {"email": "a@b.co", "phone": "555", "city": "Lyon"}}
    redacted = {"id": "u1", "contact": {"email": "***", "phone": "***", "city": "Lyon"}}
    cases = [
        case("redacts", "public", [step("redact", [record], ret(redacted))]),
        case("no_contact", "public", [step("redact", [{"id": "u1"}], ret({"id": "u1"}))]),
        case(
            "original_email",
            "hidden",
            [step("redact", [record], {"return": redacted, "unchanged": [0]})],
        ),
    ]
    return make_task(
        task_id="redact-record",
        archetype="aliasing",
        kind="edit",
        split="holdout",
        entry_py="redact.py",
        entry_ts="redact.ts",
        task_md="""
redact(record) should return a copy. When contact is an object, replace contact.email and contact.phone with "***" if those keys exist. Leave every other field, including contact.city. If contact is missing, return a copy of the record unchanged.

Do not modify the record you were given. deep_copy is shared with the export job; keep it. The current redact writes into the caller's contact object.
""",
        reasons=[
            ("original_email", "The request says not to modify the record. After redaction the caller's contact.email is still a@b.co and contact.phone is still 555."),
        ],
        cases=cases,
        py={
            "starter": {"deepcopy.py": copy_py, "redact.py": wrong_py},
            "reference": {"deepcopy.py": copy_py, "redact.py": ref_py},
            "wrong": {"deepcopy.py": copy_py, "redact.py": wrong_py},
        },
        ts={
            "starter": {"deepcopy.ts": copy_ts, "redact.ts": wrong_ts},
            "reference": {"deepcopy.ts": copy_ts, "redact.ts": ref_ts},
            "wrong": {"deepcopy.ts": copy_ts, "redact.ts": wrong_ts},
        },
    )


def schedule_copy():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _overlaps(left, right):
    return left["start"] < right["end"] and right["start"] < left["end"]


def assign_worker(schedule, shift_id, worker_id):
    shifts = schedule["shifts"]
    target = None
    for shift in shifts:
        if shift["id"] == shift_id:
            target = shift
            break
    if target is None:
        raise AppError("UNKNOWN_SHIFT")
    for shift in shifts:
        if shift["id"] == shift_id or shift.get("worker") != worker_id:
            continue
        if _overlaps(shift, target):
            raise AppError("CONFLICT")
    copied = []
    for shift in shifts:
        item = dict(shift)
        if shift["id"] == shift_id:
            item["worker"] = worker_id
        copied.append(item)
    return {"shifts": copied}
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _overlaps(left, right):
    return left["start"] < right["end"] and right["start"] < left["end"]


def assign_worker(schedule, shift_id, worker_id):
    shifts = schedule["shifts"]
    target = None
    for shift in shifts:
        if shift["id"] == shift_id:
            target = shift
            break
    if target is None:
        raise AppError("UNKNOWN_SHIFT")
    target["worker"] = worker_id
    for shift in shifts:
        if shift["id"] == shift_id or shift.get("worker") != worker_id:
            continue
        if _overlaps(shift, target):
            raise AppError("CONFLICT")
    return schedule
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function overlaps(left, right) {
  return left.start < right.end && right.start < left.end;
}

export function assign_worker(schedule, shiftId, workerId) {
  const shifts = schedule.shifts;
  const target = shifts.find((shift) => shift.id === shiftId);
  if (!target) throw new AppError("UNKNOWN_SHIFT");
  for (const shift of shifts) {
    if (shift.id === shiftId || shift.worker !== workerId) continue;
    if (overlaps(shift, target)) throw new AppError("CONFLICT");
  }
  return {
    shifts: shifts.map((shift) => (shift.id === shiftId ? { ...shift, worker: workerId } : { ...shift })),
  };
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function overlaps(left, right) {
  return left.start < right.end && right.start < left.end;
}

export function assign_worker(schedule, shiftId, workerId) {
  const shifts = schedule.shifts;
  const target = shifts.find((shift) => shift.id === shiftId);
  if (!target) throw new AppError("UNKNOWN_SHIFT");
  target.worker = workerId;
  for (const shift of shifts) {
    if (shift.id === shiftId || shift.worker !== workerId) continue;
    if (overlaps(shift, target)) throw new AppError("CONFLICT");
  }
  return schedule;
}
'''
    schedule = {"shifts": [{"id": "s1", "worker": None, "start": 0, "end": 10}, {"id": "s2", "worker": "sam", "start": 20, "end": 30}]}
    assigned = {"shifts": [{"id": "s1", "worker": "sam", "start": 0, "end": 10}, {"id": "s2", "worker": "sam", "start": 20, "end": 30}]}
    cases = [
        case("assigns", "public", [step("assign_worker", [schedule, "s1", "sam"], ret(assigned))]),
        case("missing", "public", [step("assign_worker", [schedule, "nope", "sam"], err("UNKNOWN_SHIFT"))]),
        case(
            "copy",
            "hidden",
            [step("assign_worker", [schedule, "s1", "sam"], {"return": assigned, "unchanged": [0]})],
        ),
        case(
            "overlap_unchanged",
            "hidden",
            [step(
                "assign_worker",
                [{"shifts": [{"id": "s1", "worker": None, "start": 0, "end": 10}, {"id": "s2", "worker": "sam", "start": 9, "end": 12}]}, "s1", "sam"],
                err("CONFLICT", unchanged=[0]),
            )],
        ),
        case(
            "touching_ok",
            "hidden",
            [step(
                "assign_worker",
                [{"shifts": [{"id": "s1", "worker": None, "start": 10, "end": 20}, {"id": "s2", "worker": "sam", "start": 0, "end": 10}]}, "s1", "sam"],
                ret({"shifts": [{"id": "s1", "worker": "sam", "start": 10, "end": 20}, {"id": "s2", "worker": "sam", "start": 0, "end": 10}]}),
            )],
        ),
    ]
    return make_task(
        task_id="schedule-copy",
        archetype="aliasing",
        kind="implement",
        split="holdout",
        entry_py="schedule.py",
        entry_ts="schedule.ts",
        task_md="""
Add assign_worker(schedule, shift_id, worker_id). schedule is `{shifts: [{id, worker, start, end}]}`. Return a new schedule whose matching shift has that worker. Copy every shift object. Do not modify the schedule, the shifts list, or any shift you were given.

Shifts are half-open [start, end). A worker cannot take a shift that overlaps one they already have. Touching ends is fine: [0, 10) and [10, 20) do not conflict. An overlap is CONFLICT, and the input is unchanged. An unknown shift id is UNKNOWN_SHIFT.
""",
        reasons=[
            ("copy", "The request says to return a new schedule and not to modify the schedule or its shift objects. The caller's s1 worker stays null."),
            ("overlap_unchanged", "s1 [0, 10) overlaps Sam's [9, 12). That is CONFLICT, and the input schedule is unchanged rather than half-updated."),
            ("touching_ok", "The request says touching ends do not conflict. [10, 20) may be assigned to Sam, who already has [0, 10)."),
        ],
        cases=cases,
        py=pack("schedule.py", py_stub([("assign_worker", "schedule, shift_id, worker_id")]), ref_py, wrong_py),
        ts=pack("schedule.ts", ts_stub([("assign_worker", "schedule, shiftId, workerId")]), ref_ts, wrong_ts),
    )
