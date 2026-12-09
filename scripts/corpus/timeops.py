"""Injected clocks: windows, idempotency, backoff, dedupe, holds."""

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


def tasks():
    return [
        fixed_window_limit(),
        idempotent_charge(),
        retry_backoff(),
        dedupe_events(),
        hold_expiry(),
        login_throttle(),
        outbox_send(),
    ]


def fixed_window_limit():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def allow(key, limit, window_ms, clock, store):
    if type(limit) is not int or type(window_ms) is not int or limit < 1 or window_ms < 1:
        raise AppError("INVALID_LIMIT")
    now = clock.now()
    start = now - (now % window_ms)
    state = store.get(key)
    if state is None or state["window_start"] != start:
        state = {"window_start": start, "count": 0}
    if state["count"] >= limit:
        store.set(key, state)
        return {"allowed": False, "remaining": 0}
    state["count"] += 1
    store.set(key, state)
    return {"allowed": True, "remaining": limit - state["count"]}
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def allow(key, limit, window_ms, clock, store):
    if type(limit) is not int or type(window_ms) is not int or limit < 1 or window_ms < 1:
        raise AppError("INVALID_LIMIT")
    now = clock.now()
    state = store.get(key)
    if state is None or now > state["window_start"] + window_ms:
        start = now - (now % window_ms)
        state = {"window_start": start, "count": 0}
    if state["count"] >= limit:
        store.set(key, state)
        return {"allowed": False, "remaining": 0}
    state["count"] += 1
    store.set(key, state)
    return {"allowed": True, "remaining": limit - state["count"]}
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function allow(key, limit, windowMs, clock, store) {
  if (!Number.isInteger(limit) || !Number.isInteger(windowMs) || limit < 1 || windowMs < 1) {
    throw new AppError("INVALID_LIMIT");
  }
  const now = clock.now();
  const start = now - (now % windowMs);
  let state = store.get(key);
  if (state === null || state === undefined || state.window_start !== start) {
    state = { window_start: start, count: 0 };
  }
  if (state.count >= limit) {
    store.set(key, state);
    return { allowed: false, remaining: 0 };
  }
  state.count += 1;
  store.set(key, state);
  return { allowed: true, remaining: limit - state.count };
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function allow(key, limit, windowMs, clock, store) {
  if (!Number.isInteger(limit) || !Number.isInteger(windowMs) || limit < 1 || windowMs < 1) {
    throw new AppError("INVALID_LIMIT");
  }
  const now = clock.now();
  let state = store.get(key);
  if (state === null || state === undefined || now > state.window_start + windowMs) {
    const start = now - (now % windowMs);
    state = { window_start: start, count: 0 };
  }
  if (state.count >= limit) {
    store.set(key, state);
    return { allowed: false, remaining: 0 };
  }
  state.count += 1;
  store.set(key, state);
  return { allowed: true, remaining: limit - state.count };
}
'''

    def ports(now):
        return {
            "clock": {"now": {"returns": now}},
            "store": {"kind": "kv", "state": {}},
        }

    cases = [
        case(
            "inside_window",
            "public",
            [
                step("allow", ["ip", 2, 1000], ret({"allowed": True, "remaining": 1}), ports(1000), ["clock", "store"]),
                step("allow", ["ip", 2, 1000], ret({"allowed": True, "remaining": 0}), port_updates={"clock": {"now": {"returns": 1500}}}),
                step("allow", ["ip", 2, 1000], ret({"allowed": False, "remaining": 0}), port_updates={"clock": {"now": {"returns": 1600}}}),
            ],
        ),
        case("bad_limit", "public", [step("allow", ["ip", 0, 1000], err("INVALID_LIMIT"), ports(1000), ["clock", "store"])]),
        case(
            "exact_boundary",
            "hidden",
            [
                step("allow", ["ip", 1, 1000], ret({"allowed": True, "remaining": 0}), ports(1000), ["clock", "store"]),
                step("allow", ["ip", 1, 1000], ret({"allowed": False, "remaining": 0}), port_updates={"clock": {"now": {"returns": 1500}}}),
                step("allow", ["ip", 1, 1000], ret({"allowed": True, "remaining": 0}), port_updates={"clock": {"now": {"returns": 2000}}}),
            ],
        ),
    ]
    return make_task(
        task_id="fixed-window-limit",
        archetype="time",
        kind="implement",
        split="dev",
        entry_py="limit.py",
        entry_ts="limit.ts",
        task_md="""
Add allow(key, limit, window_ms, clock, store). clock.now() is epoch milliseconds. Windows are aligned to the epoch and half-open: the window containing t starts at t - (t mod window_ms) and excludes the next boundary. A call at the exact next boundary starts a fresh count.

limit is how many calls are allowed in the window. Return `{allowed, remaining}`. remaining is how many further calls would still be allowed after this one, or 0 when this call is denied. Persist `{window_start, count}` in the store under the key. limit < 1 or window_ms < 1 is INVALID_LIMIT. Use clock.now(), not the wall clock.
""",
        reasons=[
            ("exact_boundary", "The request says a call at the exact next boundary starts a fresh count. With limit 1 and window 1000, t=1000 is allowed, t=1500 is denied, and t=2000 is allowed again."),
        ],
        cases=cases,
        py=pack("limit.py", py_stub([("allow", "key, limit, window_ms, clock, store")]), ref_py, wrong_py),
        ts=pack("limit.ts", ts_stub([("allow", "key, limit, windowMs, clock, store")]), ref_ts, wrong_ts),
    )


def idempotent_charge():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def charge(key, account, cents, clock, store, ledger):
    if type(cents) is not int or cents <= 0 or not key or not account:
        raise AppError("INVALID_REQUEST")
    now = clock.now()
    fingerprint = f"{account}:{cents}"
    existing = store.get(key)
    if existing is not None and now < existing["stored_at"] + 86400000:
        if existing["fingerprint"] != fingerprint:
            raise AppError("IDEMPOTENCY_CONFLICT")
        return existing["result"]
    ledger.post(account, cents)
    result = {"charged": True, "account": account, "cents": cents}
    store.set(key, {"fingerprint": fingerprint, "stored_at": now, "result": result})
    return result
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def charge(key, account, cents, clock, store, ledger):
    if type(cents) is not int or cents <= 0 or not key or not account:
        raise AppError("INVALID_REQUEST")
    now = clock.now()
    ledger.post(account, cents)
    result = {"charged": True, "account": account, "cents": cents}
    store.set(key, {"fingerprint": f"{account}:{cents}", "stored_at": now, "result": result})
    return result
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function charge(key, account, cents, clock, store, ledger) {
  if (!Number.isInteger(cents) || cents <= 0 || !key || !account) throw new AppError("INVALID_REQUEST");
  const now = clock.now();
  const fingerprint = account + ":" + cents;
  const existing = store.get(key);
  if (existing !== null && existing !== undefined && now < existing.stored_at + 86400000) {
    if (existing.fingerprint !== fingerprint) throw new AppError("IDEMPOTENCY_CONFLICT");
    return existing.result;
  }
  ledger.post(account, cents);
  const result = { charged: true, account, cents };
  store.set(key, { fingerprint, stored_at: now, result });
  return result;
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function charge(key, account, cents, clock, store, ledger) {
  if (!Number.isInteger(cents) || cents <= 0 || !key || !account) throw new AppError("INVALID_REQUEST");
  const now = clock.now();
  ledger.post(account, cents);
  const result = { charged: true, account, cents };
  store.set(key, { fingerprint: account + ":" + cents, stored_at: now, result });
  return result;
}
'''

    def ports(now):
        return {"clock": {"now": {"returns": now}}, "store": {"kind": "kv", "state": {}}, "ledger": {"post": {"returns": None}}}

    charged = {"charged": True, "account": "acme", "cents": 100}
    cases = [
        case(
            "first_charge",
            "public",
            [step(
                "charge",
                ["k1", "acme", 100],
                {"return": charged, "include": [{"port": "ledger", "method": "post", "args": ["acme", 100]}]},
                ports(0),
                ["clock", "store", "ledger"],
            )],
        ),
        case("bad_amount", "public", [step("charge", ["k1", "acme", 0], err("INVALID_REQUEST", forbidden=["ledger.post"]), ports(0), ["clock", "store", "ledger"])]),
        case(
            "replay",
            "hidden",
            [
                step("charge", ["k1", "acme", 100], ret(charged), ports(0), ["clock", "store", "ledger"]),
                step("charge", ["k1", "acme", 100], {"return": charged, "forbidden": ["ledger.post"]}, port_updates={"clock": {"now": {"returns": 1000}}}),
                step("charge", ["k1", "acme", 200], err("IDEMPOTENCY_CONFLICT", forbidden=["ledger.post"]), port_updates={"clock": {"now": {"returns": 2000}}}),
            ],
        ),
        case(
            "expired",
            "hidden",
            [
                step("charge", ["k1", "acme", 100], ret(charged), ports(0), ["clock", "store", "ledger"]),
                step(
                    "charge",
                    ["k1", "acme", 100],
                    {"return": charged, "include": [{"port": "ledger", "method": "post", "args": ["acme", 100]}]},
                    port_updates={"clock": {"now": {"returns": 86400000}}},
                ),
            ],
        ),
    ]
    return make_task(
        task_id="idempotent-charge",
        archetype="time",
        kind="implement",
        split="dev",
        entry_py="charge.py",
        entry_ts="charge.ts",
        task_md="""
Add charge(key, account, cents, clock, store, ledger). cents must be a positive integer and key and account must be non-empty; otherwise INVALID_REQUEST and do not post.

The fingerprint is the account, a colon, and the cents (`acme:100`). Store `{fingerprint, stored_at, result}` under the key. result is `{charged: true, account, cents}`. If the same key is replayed with the same fingerprint while clock.now() is strictly less than stored_at + 86400000, return the stored result and do not call ledger.post again. A different fingerprint in that window is IDEMPOTENCY_CONFLICT and must not post. At exactly stored_at + 86400000 the key has expired and a new charge is posted.

Use the store. Do not keep the result only in a process-global variable, and use clock.now() rather than the wall clock.
""",
        reasons=[
            ("replay", "The request says a replay of the same key and fingerprint inside 24 hours returns the stored result and does not post again. A different amount on that key is IDEMPOTENCY_CONFLICT and also does not post."),
            ("expired", "The request says the key expires at exactly stored_at + 86400000, so a charge at that instant posts again."),
        ],
        cases=cases,
        py=pack("charge.py", py_stub([("charge", "key, account, cents, clock, store, ledger")]), ref_py, wrong_py),
        ts=pack("charge.ts", ts_stub([("charge", "key, account, cents, clock, store, ledger")]), ref_ts, wrong_ts),
    )


def retry_backoff():
    ref_py = '''from errors import AppError


def next_retry(attempt, clock):
    if type(attempt) is not int or attempt < 1:
        raise AppError("INVALID_ATTEMPT")
    delay = 1000 * (2 ** (attempt - 1))
    if delay > 300000:
        delay = 300000
    return {"retry_at": clock.now() + delay}
'''
    wrong_py = '''from errors import AppError


def next_retry(attempt, clock):
    if type(attempt) is not int or attempt < 1:
        raise AppError("INVALID_ATTEMPT")
    delay = 1000 * (2 ** (attempt - 1))
    return {"retry_at": clock.now() + delay}
'''
    ref_ts = '''import { AppError } from "./errors.ts";

export function next_retry(attempt, clock) {
  if (!Number.isInteger(attempt) || attempt < 1) throw new AppError("INVALID_ATTEMPT");
  let delay = 1000 * 2 ** (attempt - 1);
  if (delay > 300000) delay = 300000;
  return { retry_at: clock.now() + delay };
}
'''
    wrong_ts = '''import { AppError } from "./errors.ts";

export function next_retry(attempt, clock) {
  if (!Number.isInteger(attempt) || attempt < 1) throw new AppError("INVALID_ATTEMPT");
  const delay = 1000 * 2 ** (attempt - 1);
  return { retry_at: clock.now() + delay };
}
'''
    ports = {"clock": {"now": {"returns": 5000}}}
    cases = [
        case("first", "public", [step("next_retry", [1], ret({"retry_at": 6000}), ports, ["clock"])]),
        case("second", "public", [step("next_retry", [2], ret({"retry_at": 7000}), ports, ["clock"])]),
        case("zero", "public", [step("next_retry", [0], err("INVALID_ATTEMPT"), ports, ["clock"])]),
        case("capped", "hidden", [step("next_retry", [12], ret({"retry_at": 305000}), {"clock": {"now": {"returns": 5000}}}, ["clock"])]),
        case("just_under_cap", "hidden", [step("next_retry", [9], ret({"retry_at": 261000}), {"clock": {"now": {"returns": 5000}}}, ["clock"])]),
    ]
    return make_task(
        task_id="retry-backoff",
        archetype="time",
        kind="edit",
        split="dev",
        entry_py="retry.py",
        entry_ts="retry.ts",
        task_md="""
next_retry(attempt, clock) is missing its cap. attempt is the number of failures so far, starting at 1. The delay is min(300000, 1000 * 2^(attempt-1)) milliseconds. There is no jitter. Return `{retry_at: clock.now() + delay}`.

attempt < 1 is INVALID_ATTEMPT. Use clock.now(). Attempt 1 waits 1 second. Attempt 2 waits 2 seconds. Attempt 12 would be 2048 seconds and must be capped at 5 minutes.
""",
        reasons=[
            ("capped", "The request says the delay is capped at 300000 ms. Attempt 12 is 2^(11) seconds, which is past the cap, so retry_at is now + 300000."),
            ("just_under_cap", "Attempt 9 is 2^(8) seconds = 256000 ms, which is under the 300000 cap, so it is not capped."),
        ],
        cases=cases,
        py=pack("retry.py", wrong_py, ref_py, wrong_py, {"errors.py": PY_ERROR}),
        ts=pack("retry.ts", wrong_ts, ref_ts, wrong_ts, {"errors.ts": TS_ERROR}),
    )


def dedupe_events():
    limits = "WINDOW_MS = 60000\n"
    limits_ts = "export const WINDOW_MS = 60000;\n"
    ref_py = '''from limits import WINDOW_MS


def accept_event(event, clock, store, sink):
    now = clock.now()
    prev = store.get(event["id"])
    if prev is not None and now < prev + WINDOW_MS:
        return {"accepted": False}
    store.set(event["id"], now)
    sink.push(event)
    return {"accepted": True}
'''
    wrong_py = ref_py.replace("now < prev + WINDOW_MS", "now <= prev + WINDOW_MS")
    ref_ts = '''import { WINDOW_MS } from "./limits.ts";

export function accept_event(event, clock, store, sink) {
  const now = clock.now();
  const prev = store.get(event.id);
  if (prev !== null && prev !== undefined && now < prev + WINDOW_MS) return { accepted: false };
  store.set(event.id, now);
  sink.push(event);
  return { accepted: true };
}
'''
    wrong_ts = ref_ts.replace("now < prev + WINDOW_MS", "now <= prev + WINDOW_MS")
    event = {"id": "e1", "body": "hello"}

    def ports(now):
        return {"clock": {"now": {"returns": now}}, "store": {"kind": "kv", "state": {}}, "sink": {"push": {"returns": None}}}

    cases = [
        case(
            "first_then_dup",
            "public",
            [
                step("accept_event", [event], {"return": {"accepted": True}, "include": [{"port": "sink", "method": "push", "args": [event]}]}, ports(0), ["clock", "store", "sink"]),
                step("accept_event", [event], {"return": {"accepted": False}, "forbidden": ["sink.push"]}),
            ],
        ),
        case(
            "exact_window",
            "hidden",
            [
                step("accept_event", [event], ret({"accepted": True}), ports(1000), ["clock", "store", "sink"]),
                step(
                    "accept_event",
                    [event],
                    {"return": {"accepted": True}, "include": [{"port": "sink", "method": "push", "args": [event]}]},
                    port_updates={"clock": {"now": {"returns": 61000}}},
                ),
            ],
        ),
        case(
            "just_inside",
            "hidden",
            [
                step("accept_event", [event], ret({"accepted": True}), ports(1000), ["clock", "store", "sink"]),
                step("accept_event", [event], {"return": {"accepted": False}, "forbidden": ["sink.push"]}, port_updates={"clock": {"now": {"returns": 60999}}}),
            ],
        ),
    ]
    return make_task(
        task_id="dedupe-events",
        archetype="time",
        kind="edit",
        split="dev",
        entry_py="dedupe.py",
        entry_ts="dedupe.ts",
        task_md="""
accept_event(event, clock, store, sink) drops a duplicate too late. An event is `{id, body}`. Accept it the first time its id is seen: store the clock.now() under the id, call sink.push(event), and return `{accepted: true}`.

If the same id arrives again while clock.now() is strictly less than the stored time plus WINDOW_MS (60000), return `{accepted: false}` and do not push. At exactly 60000 ms later, accept it again and push. Use clock.now(), not a timestamp on the event. WINDOW_MS lives in limits and other code imports it, so leave that constant at 60000.
""",
        reasons=[
            ("exact_window", "The request says that at exactly 60000 ms later the event is accepted again and pushed. 61000 is exactly 60000 after 1000."),
            ("just_inside", "One millisecond before the boundary is still inside the window, so the duplicate is dropped and sink.push is not called."),
        ],
        cases=cases,
        py=pack("dedupe.py", wrong_py, ref_py, wrong_py, {"limits.py": limits}),
        ts=pack("dedupe.ts", wrong_ts, ref_ts, wrong_ts, {"limits.ts": limits_ts}),
    )


def hold_expiry():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def create_hold(hold_id, sku, qty, clock, db, stock):
    if type(qty) is not int or qty <= 0:
        raise AppError("INVALID_QTY")
    available = stock.available(sku)
    if available is None:
        raise AppError("UNKNOWN_SKU")
    if available < qty:
        raise AppError("INSUFFICIENT")
    now = clock.now()
    hold = {"sku": sku, "qty": qty, "expires_at": now + 900000, "state": "held"}
    db.set(hold_id, hold)
    return {"hold_id": hold_id, "expires_at": hold["expires_at"]}


def confirm_hold(hold_id, clock, db, stock):
    hold = db.get(hold_id)
    if hold is None:
        raise AppError("UNKNOWN_HOLD")
    if hold["state"] == "confirmed":
        return {"confirmed": True, "hold_id": hold_id}
    now = clock.now()
    if now >= hold["expires_at"]:
        raise AppError("EXPIRED")
    stock.commit(hold["sku"], hold["qty"])
    updated = dict(hold)
    updated["state"] = "confirmed"
    db.set(hold_id, updated)
    return {"confirmed": True, "hold_id": hold_id}
'''
    wrong_py = ref_py.replace("if now >= hold[\"expires_at\"]:", "if now > hold[\"expires_at\"]:").replace(
        '''    if hold["state"] == "confirmed":
        return {"confirmed": True, "hold_id": hold_id}
    now = clock.now()
''',
        "    now = clock.now()\n",
    )
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function create_hold(holdId, sku, qty, clock, db, stock) {
  if (!Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const available = stock.available(sku);
  if (available === null || available === undefined) throw new AppError("UNKNOWN_SKU");
  if (available < qty) throw new AppError("INSUFFICIENT");
  const now = clock.now();
  const hold = { sku, qty, expires_at: now + 900000, state: "held" };
  db.set(holdId, hold);
  return { hold_id: holdId, expires_at: hold.expires_at };
}

export function confirm_hold(holdId, clock, db, stock) {
  const hold = db.get(holdId);
  if (hold === null || hold === undefined) throw new AppError("UNKNOWN_HOLD");
  if (hold.state === "confirmed") return { confirmed: true, hold_id: holdId };
  const now = clock.now();
  if (now >= hold.expires_at) throw new AppError("EXPIRED");
  stock.commit(hold.sku, hold.qty);
  db.set(holdId, { ...hold, state: "confirmed" });
  return { confirmed: true, hold_id: holdId };
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function create_hold(holdId, sku, qty, clock, db, stock) {
  if (!Number.isInteger(qty) || qty <= 0) throw new AppError("INVALID_QTY");
  const available = stock.available(sku);
  if (available === null || available === undefined) throw new AppError("UNKNOWN_SKU");
  if (available < qty) throw new AppError("INSUFFICIENT");
  const now = clock.now();
  const hold = { sku, qty, expires_at: now + 900000, state: "held" };
  db.set(holdId, hold);
  return { hold_id: holdId, expires_at: hold.expires_at };
}

export function confirm_hold(holdId, clock, db, stock) {
  const hold = db.get(holdId);
  if (hold === null || hold === undefined) throw new AppError("UNKNOWN_HOLD");
  const now = clock.now();
  if (now > hold.expires_at) throw new AppError("EXPIRED");
  stock.commit(hold.sku, hold.qty);
  db.set(holdId, { ...hold, state: "confirmed" });
  return { confirmed: true, hold_id: holdId };
}
'''
    stock = {"available": lookup([(["pen"], 5)]), "commit": {"returns": None}}

    def ports(now):
        return {"clock": {"now": {"returns": now}}, "db": {"kind": "kv", "state": {}}, "stock": stock}

    cases = [
        case(
            "confirm_in_time",
            "public",
            [
                step("create_hold", ["h1", "pen", 1], ret({"hold_id": "h1", "expires_at": 900000}), ports(0), ["clock", "db", "stock"]),
                step(
                    "confirm_hold",
                    ["h1"],
                    {"return": {"confirmed": True, "hold_id": "h1"}, "include": [{"port": "stock", "method": "commit", "args": ["pen", 1]}]},
                    port_updates={"clock": {"now": {"returns": 1000}}},
                ),
            ],
        ),
        case("unknown_sku", "public", [step("create_hold", ["h1", "nope", 1], err("UNKNOWN_SKU", forbidden=["db.set"]), ports(0), ["clock", "db", "stock"])]),
        case(
            "exact_expiry",
            "hidden",
            [
                step("create_hold", ["h1", "pen", 1], ret({"hold_id": "h1", "expires_at": 900000}), ports(0), ["clock", "db", "stock"]),
                step("confirm_hold", ["h1"], err("EXPIRED", forbidden=["stock.commit"]), port_updates={"clock": {"now": {"returns": 900000}}}),
            ],
        ),
        case(
            "second_confirm",
            "hidden",
            [
                step("create_hold", ["h1", "pen", 1], ret({"hold_id": "h1", "expires_at": 900000}), ports(0), ["clock", "db", "stock"]),
                step("confirm_hold", ["h1"], ret({"confirmed": True, "hold_id": "h1"}), port_updates={"clock": {"now": {"returns": 1000}}}),
                step("confirm_hold", ["h1"], {"return": {"confirmed": True, "hold_id": "h1"}, "forbidden": ["stock.commit"]}, port_updates={"clock": {"now": {"returns": 2000}}}),
            ],
        ),
    ]
    return make_task(
        task_id="hold-expiry",
        archetype="time",
        kind="implement",
        split="dev",
        entry_py="holds.py",
        entry_ts="holds.ts",
        task_md="""
Add create_hold(hold_id, sku, qty, clock, db, stock) and confirm_hold(hold_id, clock, db, stock).

create_hold checks stock.available(sku), which is null for an unknown sku (UNKNOWN_SKU). qty must be a positive integer (INVALID_QTY). Not enough stock is INSUFFICIENT and must not write a hold. A hold lasts 15 minutes: expires_at is clock.now() + 900000. Store `{sku, qty, expires_at, state: "held"}` with db.set. Creating a hold does not commit stock. Return `{hold_id, expires_at}`.

confirm_hold commits stock.commit(sku, qty) only while clock.now() < expires_at. At expires_at, raise EXPIRED and do not commit. Confirming a hold that is already confirmed returns `{confirmed: true, hold_id}` and does not commit again. An unknown hold is UNKNOWN_HOLD. Use clock.now().
""",
        reasons=[
            ("exact_expiry", "The request says confirm at expires_at raises EXPIRED and does not commit. The hold was created at 0, so 900000 is the expiry instant."),
            ("second_confirm", "The request says a second confirm returns success and does not commit again."),
        ],
        cases=cases,
        py=pack("holds.py", py_stub([("create_hold", "hold_id, sku, qty, clock, db, stock"), ("confirm_hold", "hold_id, clock, db, stock")]), ref_py, wrong_py),
        ts=pack("holds.ts", ts_stub([("create_hold", "holdId, sku, qty, clock, db, stock"), ("confirm_hold", "holdId, clock, db, stock")]), ref_ts, wrong_ts),
    )


def login_throttle():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def login(user, password, clock, store, auth):
    now = clock.now()
    state = store.get(user) or {"failures": [], "locked_until": None}
    locked_until = state["locked_until"]
    if locked_until is not None and now < locked_until:
        raise AppError("LOCKED")
    failures = [stamp for stamp in state["failures"] if now - stamp < 600000]
    if auth.check(user, password) is not True:
        failures.append(now)
        locked = now + 600000 if len(failures) >= 5 else None
        store.set(user, {"failures": failures, "locked_until": locked})
        raise AppError("LOCKED" if locked is not None else "BAD_PASSWORD")
    store.set(user, {"failures": [], "locked_until": None})
    return {"ok": True}
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def login(user, password, clock, store, auth):
    now = clock.now()
    if auth.check(user, password) is True:
        store.set(user, {"failures": [], "locked_until": None})
        return {"ok": True}
    state = store.get(user) or {"failures": [], "locked_until": None}
    failures = [stamp for stamp in state["failures"] if now - stamp < 600000]
    failures.append(now)
    locked = now + 600000 if len(failures) >= 5 else None
    store.set(user, {"failures": failures, "locked_until": locked})
    raise AppError("LOCKED" if locked is not None else "BAD_PASSWORD")
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function login(user, password, clock, store, auth) {
  const now = clock.now();
  const state = store.get(user) || { failures: [], locked_until: null };
  if (state.locked_until !== null && state.locked_until !== undefined && now < state.locked_until) {
    throw new AppError("LOCKED");
  }
  const failures = (state.failures || []).filter((stamp) => now - stamp < 600000);
  if (auth.check(user, password) !== true) {
    failures.push(now);
    const locked = failures.length >= 5 ? now + 600000 : null;
    store.set(user, { failures, locked_until: locked });
    throw new AppError(locked !== null ? "LOCKED" : "BAD_PASSWORD");
  }
  store.set(user, { failures: [], locked_until: null });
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

export function login(user, password, clock, store, auth) {
  const now = clock.now();
  if (auth.check(user, password) === true) {
    store.set(user, { failures: [], locked_until: null });
    return { ok: true };
  }
  const state = store.get(user) || { failures: [], locked_until: null };
  const failures = (state.failures || []).filter((stamp) => now - stamp < 600000);
  failures.push(now);
  const locked = failures.length >= 5 ? now + 600000 : null;
  store.set(user, { failures, locked_until: locked });
  throw new AppError(locked !== null ? "LOCKED" : "BAD_PASSWORD");
}
'''
    auth = {"check": lookup([[["u", "no"], False], [["u", "yes"], True]])}

    def ports(now):
        return {"clock": {"now": {"returns": now}}, "store": {"kind": "kv", "state": {}}, "auth": auth}

    bad = step("login", ["u", "no"], err("BAD_PASSWORD"), ports(0), ["clock", "store", "auth"])
    # The public case needs its own ports, and a second step.
    cases = [
        case(
            "bad_then_good",
            "public",
            [
                step("login", ["u", "no"], err("BAD_PASSWORD"), ports(0), ["clock", "store", "auth"]),
                step("login", ["u", "yes"], ret({"ok": True})),
            ],
        ),
        case(
            "locked_rejects_password",
            "hidden",
            [
                step("login", ["u", "no"], err("BAD_PASSWORD"), ports(0), ["clock", "store", "auth"]),
                step("login", ["u", "no"], err("BAD_PASSWORD")),
                step("login", ["u", "no"], err("BAD_PASSWORD")),
                step("login", ["u", "no"], err("BAD_PASSWORD")),
                step("login", ["u", "no"], err("LOCKED")),
                step("login", ["u", "yes"], err("LOCKED"), port_updates={"clock": {"now": {"returns": 1000}}}),
            ],
        ),
        case(
            "lock_expires",
            "hidden",
            [
                step("login", ["u", "no"], err("BAD_PASSWORD"), ports(0), ["clock", "store", "auth"]),
                step("login", ["u", "no"], err("BAD_PASSWORD")),
                step("login", ["u", "no"], err("BAD_PASSWORD")),
                step("login", ["u", "no"], err("BAD_PASSWORD")),
                step("login", ["u", "no"], err("LOCKED")),
                step("login", ["u", "yes"], ret({"ok": True}), port_updates={"clock": {"now": {"returns": 600000}}}),
            ],
        ),
    ]
    return make_task(
        task_id="login-throttle",
        archetype="time",
        kind="implement",
        split="holdout",
        entry_py="login.py",
        entry_ts="login.ts",
        task_md="""
Add login(user, password, clock, store, auth). auth.check(user, password) is true when the password is right.

Five bad passwords whose timestamps are still inside the last 10 minutes lock the account until 10 minutes after the fifth failure. A failure at exactly now - 600000 no longer counts (keep a failure only when now - stamp < 600000). The fifth failure raises LOCKED, not BAD_PASSWORD. While clock.now() < locked_until, even the right password raises LOCKED and you must not call auth.check. At exactly locked_until the lock is over. A successful login clears the failures.

Store `{failures: [timestamps], locked_until}` under the user id. locked_until is null when the account is not locked. Use clock.now().
""",
        reasons=[
            ("locked_rejects_password", "The request says that while the lock is active, even the right password raises LOCKED. Five failures at t=0 lock the account, and the correct password at t=1000 is still locked."),
            ("lock_expires", "The request says the lock is over at exactly locked_until. The fifth failure at t=0 sets locked_until to 600000, so the correct password at 600000 succeeds."),
        ],
        cases=cases,
        py=pack("login.py", py_stub([("login", "user, password, clock, store, auth")]), ref_py, wrong_py),
        ts=pack("login.ts", ts_stub([("login", "user, password, clock, store, auth")]), ref_ts, wrong_ts),
    )


def outbox_send():
    ref_py = '''def publish(store, bus):
    messages = store.get("outbox") or []
    ordered = sorted(messages, key=lambda message: (message["created_at"], message["id"]))
    sent = []
    updated = []
    changed = False
    for message in ordered:
        if message["status"] == "sent":
            updated.append(dict(message))
            continue
        bus.send(message["id"], message["body"])
        sent.append(message["id"])
        copy = dict(message)
        copy["status"] = "sent"
        updated.append(copy)
        changed = True
    if changed:
        store.set("outbox", updated)
    return {"sent": sent}
'''
    wrong_py = ref_py.replace(
        'key=lambda message: (message["created_at"], message["id"])',
        'key=lambda message: message["id"]',
    )
    ref_ts = '''export function publish(store, bus) {
  const messages = store.get("outbox") || [];
  const ordered = [...messages].sort((a, b) => a.created_at - b.created_at || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const sent = [];
  const updated = [];
  let changed = false;
  for (const message of ordered) {
    if (message.status === "sent") {
      updated.push({ ...message });
      continue;
    }
    bus.send(message.id, message.body);
    sent.push(message.id);
    updated.push({ ...message, status: "sent" });
    changed = true;
  }
  if (changed) store.set("outbox", updated);
  return { sent };
}
'''
    wrong_ts = ref_ts.replace(
        "a.created_at - b.created_at || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)",
        "a.id < b.id ? -1 : a.id > b.id ? 1 : 0",
    )
    ordered = [
        {"id": "a", "created_at": 1, "status": "pending", "body": "x"},
        {"id": "b", "created_at": 2, "status": "pending", "body": "y"},
    ]
    tied = [
        {"id": "b", "created_at": 1, "status": "pending", "body": "b"},
        {"id": "a", "created_at": 2, "status": "pending", "body": "a"},
    ]

    def ports(messages):
        return {"store": {"kind": "kv", "state": {"outbox": messages}}, "bus": {"send": {"returns": None}}}

    cases = [
        case("in_order", "public", [step("publish", [], ret({"sent": ["a", "b"]}), ports(ordered), ["store", "bus"])]),
        case(
            "time_then_id",
            "hidden",
            [
                step("publish", [], ret({"sent": ["b", "a"]}), ports(tied), ["store", "bus"]),
                step("publish", [], {"return": {"sent": []}, "forbidden": ["bus.send"]}),
            ],
        ),
    ]
    return make_task(
        task_id="outbox-send",
        archetype="time",
        kind="implement",
        split="holdout",
        entry_py="outbox.py",
        entry_ts="outbox.ts",
        task_md="""
Add publish(store, bus). The store key "outbox" is a list of `{id, created_at, status, body}`. Send every message whose status is "pending", in order of created_at ascending, breaking ties by id ascending as strings. bus.send(id, body) sends one message. Mark each sent message as "sent" and save the list back.

A second publish sends nothing when everything is already sent. Do not send a message that is already sent. Return `{sent: [ids...]}` in the order you sent them.
""",
        reasons=[
            ("time_then_id", "The request says to order by created_at, then by id. b was created at 1 and a at 2, so b is sent before a. A second publish sends nothing and does not call bus.send."),
        ],
        cases=cases,
        py=pack("outbox.py", py_stub([("publish", "store, bus")]), ref_py, wrong_py),
        ts=pack("outbox.ts", ts_stub([("publish", "store, bus")]), ref_ts, wrong_ts),
    )
