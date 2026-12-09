"""State machines with role checks."""

from scripts.corpus.util import (
    PY_ERROR,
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

PY_MACHINE = '''def _advance(status, action, role, rules):
    if (status, action, role) in rules:
        return rules[(status, action, role)]
    if any(state == status and act == action for state, act, _role in rules):
        raise AppError("FORBIDDEN")
    raise AppError("ILLEGAL_TRANSITION")
'''

TS_MACHINE = '''function advance(status, action, role, rules) {
  const direct = rules.find((rule) => rule[0] === status && rule[1] === action && rule[2] === role);
  if (direct) return direct[3];
  if (rules.some((rule) => rule[0] === status && rule[1] === action)) throw new AppError("FORBIDDEN");
  throw new AppError("ILLEGAL_TRANSITION");
}
'''

PY_MACHINE_WRONG = '''def _advance(status, action, role, rules):
    for (state, act, _role), dest in rules.items():
        if state == status and act == action:
            return dest
    raise AppError("ILLEGAL_TRANSITION")
'''

TS_MACHINE_WRONG = '''function advance(status, action, role, rules) {
  const found = rules.find((rule) => rule[0] === status && rule[1] === action);
  if (found) return found[3];
  throw new AppError("ILLEGAL_TRANSITION");
}
'''


def tasks():
    return [
        order_status(),
        ticket_flow(),
        invoice_lifecycle(),
        flag_promotion(),
        refund_approval(),
        shipment_status(),
        access_grant(),
    ]


def _order_rules_py():
    return '''RULES = {
    ("draft", "place", "customer"): "placed",
    ("draft", "cancel", "customer"): "cancelled",
    ("placed", "cancel", "customer"): "cancelled",
    ("placed", "pay", "clerk"): "paid",
    ("paid", "ship", "clerk"): "shipped",
}


'''


def _order_rules_ts():
    return '''const RULES = [
  ["draft", "place", "customer", "placed"],
  ["draft", "cancel", "customer", "cancelled"],
  ["placed", "cancel", "customer", "cancelled"],
  ["placed", "pay", "clerk", "paid"],
  ["paid", "ship", "clerk", "shipped"],
];


'''


def order_status():
    fn = '''
def transition(order, action, role):
    return {"status": _advance(order["status"], action, role, RULES)}
'''
    py_ref = PY_ERROR + _order_rules_py() + PY_MACHINE + fn
    py_wrong = PY_ERROR + _order_rules_py() + PY_MACHINE_WRONG + fn
    ts_fn = '''
export function transition(order, action, role) {
  return { status: advance(order.status, action, role, RULES) };
}
'''
    ts_ref = TS_ERROR + _order_rules_ts() + TS_MACHINE + ts_fn
    ts_wrong = TS_ERROR + _order_rules_ts() + TS_MACHINE_WRONG + ts_fn
    draft = {"status": "draft"}
    placed = {"status": "placed"}
    paid = {"status": "paid"}
    shipped = {"status": "shipped"}
    cases = [
        case("place", "public", [step("transition", [draft, "place", "customer"], ret({"status": "placed"}))]),
        case("pay", "public", [step("transition", [placed, "pay", "clerk"], ret({"status": "paid"}))]),
        case("customer_pays", "hidden", [step("transition", [placed, "pay", "customer"], err("FORBIDDEN"))]),
        case("ship_draft", "hidden", [step("transition", [draft, "ship", "clerk"], err("ILLEGAL_TRANSITION"))]),
        case("cancel_shipped", "hidden", [step("transition", [shipped, "cancel", "customer"], err("ILLEGAL_TRANSITION"))]),
        case("clerk_places", "hidden", [step("transition", [draft, "place", "clerk"], err("FORBIDDEN"))]),
    ]
    return make_task(
        task_id="order-status",
        archetype="state-machines",
        kind="implement",
        split="dev",
        entry_py="orders.py",
        entry_ts="orders.ts",
        task_md="""
Add transition(order, action, role). order is `{status}`. Return `{status}` for the new state.

A customer may place a draft (draft → placed) and cancel a draft or a placed order (→ cancelled). A clerk may mark a placed order paid (placed → paid) and ship a paid order (paid → shipped). Nobody acts on shipped or cancelled orders.

If this role cannot do the action but some other role could from this status, raise FORBIDDEN. If the action is not available from this status for anyone, raise ILLEGAL_TRANSITION. Do not invent extra transitions.
""",
        reasons=[
            ("customer_pays", "Paying a placed order is a clerk action. A customer attempting it is FORBIDDEN, not a successful payment."),
            ("ship_draft", "Shipping is only from paid, so shipping a draft is ILLEGAL_TRANSITION even for a clerk."),
            ("cancel_shipped", "The request says nobody acts on a shipped order, so cancel is ILLEGAL_TRANSITION."),
            ("clerk_places", "Placing a draft is a customer action. A clerk doing it is FORBIDDEN."),
        ],
        cases=cases,
        py=pack("orders.py", py_stub([("transition", "order, action, role")]), py_ref, py_wrong),
        ts=pack("orders.ts", ts_stub([("transition", "order, action, role")]), ts_ref, ts_wrong),
    )


def ticket_flow():
    rules_py = '''RULES = {
    ("open", "withdraw", "reporter"): "closed",
    ("open", "pend", "agent"): "pending",
    ("pending", "resume", "agent"): "open",
    ("open", "resolve", "agent"): "resolved",
    ("pending", "resolve", "agent"): "resolved",
    ("resolved", "close", "reporter"): "closed",
}


'''
    rules_ts = '''const RULES = [
  ["open", "withdraw", "reporter", "closed"],
  ["open", "pend", "agent", "pending"],
  ["pending", "resume", "agent", "open"],
  ["open", "resolve", "agent", "resolved"],
  ["pending", "resolve", "agent", "resolved"],
  ["resolved", "close", "reporter", "closed"],
];


'''
    fn = '''
def transition(ticket, action, role):
    return {"status": _advance(ticket["status"], action, role, RULES)}
'''
    py_ref = "from errors import AppError\n\n" + rules_py + PY_MACHINE + fn
    py_wrong = "from errors import AppError\n\n" + rules_py + PY_MACHINE_WRONG + fn
    ts_fn = '''
export function transition(ticket, action, role) {
  return { status: advance(ticket.status, action, role, RULES) };
}
'''
    ts_ref = 'import { AppError } from "./errors.ts";\n\n' + rules_ts + TS_MACHINE + ts_fn
    ts_wrong = 'import { AppError } from "./errors.ts";\n\n' + rules_ts + TS_MACHINE_WRONG + ts_fn
    cases = [
        case("agent_resolves", "public", [step("transition", [{"status": "open"}, "resolve", "agent"], ret({"status": "resolved"}))]),
        case("reporter_closes", "public", [step("transition", [{"status": "resolved"}, "close", "reporter"], ret({"status": "closed"}))]),
        case("reporter_resolves", "hidden", [step("transition", [{"status": "open"}, "resolve", "reporter"], err("FORBIDDEN"))]),
        case("agent_closes", "hidden", [step("transition", [{"status": "resolved"}, "close", "agent"], err("FORBIDDEN"))]),
    ]
    return make_task(
        task_id="ticket-flow",
        archetype="state-machines",
        kind="edit",
        split="dev",
        entry_py="tickets.py",
        entry_ts="tickets.ts",
        task_md="""
transition(ticket, action, role) currently ignores who is asking. Ticket status is on `{status}`.

A reporter may withdraw an open ticket (open → closed) and close a resolved ticket (resolved → closed). An agent may pend an open ticket (open → pending), resume a pending ticket (pending → open), and resolve an open or pending ticket (→ resolved). A reporter cannot resolve. An agent cannot close.

If another role could take this action from this status, raise FORBIDDEN. If nobody can, raise ILLEGAL_TRANSITION. Return `{status}` with the new state. The happy paths already work; the missing piece is the role check.
""",
        reasons=[
            ("reporter_resolves", "The request says a reporter cannot resolve. Resolving is an agent action, so a reporter gets FORBIDDEN."),
            ("agent_closes", "The request says an agent cannot close. Closing a resolved ticket is the reporter's action, so an agent gets FORBIDDEN."),
        ],
        cases=cases,
        py=pack("tickets.py", py_wrong, py_ref, py_wrong, {"errors.py": PY_ERROR}),
        ts=pack("tickets.ts", ts_wrong, ts_ref, ts_wrong, {"errors.ts": TS_ERROR}),
    )


def invoice_lifecycle():
    rules_py = '''RULES = {
    ("draft", "issue", "clerk"): "issued",
    ("draft", "void", "clerk"): "void",
    ("issued", "pay", "system"): "paid",
    ("issued", "void", "clerk"): "void",
}


'''
    rules_ts = '''const RULES = [
  ["draft", "issue", "clerk", "issued"],
  ["draft", "void", "clerk", "void"],
  ["issued", "pay", "system", "paid"],
  ["issued", "void", "clerk", "void"],
];


'''
    fn = '''
def transition(invoice, action, role):
    return {"status": _advance(invoice["status"], action, role, RULES)}
'''
    py_ref = PY_ERROR + rules_py + PY_MACHINE + fn
    py_wrong = PY_ERROR + rules_py + PY_MACHINE_WRONG + fn
    ts_fn = '''
export function transition(invoice, action, role) {
  return { status: advance(invoice.status, action, role, RULES) };
}
'''
    ts_ref = TS_ERROR + rules_ts + TS_MACHINE + ts_fn
    ts_wrong = TS_ERROR + rules_ts + TS_MACHINE_WRONG + ts_fn
    cases = [
        case("issue_and_pay", "public", [
            step("transition", [{"status": "draft"}, "issue", "clerk"], ret({"status": "issued"})),
            step("transition", [{"status": "issued"}, "pay", "system"], ret({"status": "paid"})),
        ]),
        case("pay_draft", "hidden", [step("transition", [{"status": "draft"}, "pay", "system"], err("ILLEGAL_TRANSITION"))]),
        case("void_paid", "hidden", [step("transition", [{"status": "paid"}, "void", "clerk"], err("ILLEGAL_TRANSITION"))]),
        case("clerk_pays", "hidden", [step("transition", [{"status": "issued"}, "pay", "clerk"], err("FORBIDDEN"))]),
    ]
    return make_task(
        task_id="invoice-lifecycle",
        archetype="state-machines",
        kind="implement",
        split="dev",
        entry_py="invoices.py",
        entry_ts="invoices.ts",
        task_md="""
Add transition(invoice, action, role) for an invoice `{status}`. Return `{status}`.

A clerk can issue a draft (draft → issued) and void a draft or an issued invoice (→ void). The system can pay an issued invoice (issued → paid). A paid invoice cannot be voided. A draft cannot be paid.

If another role could do this action from this status, raise FORBIDDEN. If the action does not exist from this status, raise ILLEGAL_TRANSITION.
""",
        reasons=[
            ("pay_draft", "The request says a draft cannot be paid. Pay is not a transition from draft for anyone, so this is ILLEGAL_TRANSITION."),
            ("void_paid", "The request says a paid invoice cannot be voided. Void is not available from paid, so this is ILLEGAL_TRANSITION."),
            ("clerk_pays", "Paying an issued invoice is the system's action. A clerk attempting it is FORBIDDEN."),
        ],
        cases=cases,
        py=pack("invoices.py", py_stub([("transition", "invoice, action, role")]), py_ref, py_wrong),
        ts=pack("invoices.ts", ts_stub([("transition", "invoice, action, role")]), ts_ref, ts_wrong),
    )


def flag_promotion():
    py_ref = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def promote(flag, action, role, actor_id):
    status = flag["status"]
    author_id = flag["author_id"]
    if action == "submit" and status == "draft":
        if role != "author":
            raise AppError("FORBIDDEN")
        return {"status": "review"}
    if action == "approve" and status == "review":
        if role != "reviewer" or actor_id == author_id:
            raise AppError("FORBIDDEN")
        return {"status": "live"}
    if action == "disable" and status == "live":
        if role != "admin":
            raise AppError("FORBIDDEN")
        return {"status": "disabled"}
    if action == "enable" and status == "disabled":
        if role != "admin":
            raise AppError("FORBIDDEN")
        return {"status": "live"}
    if action in {"submit", "approve", "disable", "enable"}:
        raise AppError("ILLEGAL_TRANSITION")
    raise AppError("ILLEGAL_TRANSITION")
'''
    py_wrong = py_ref.replace("if role != \"reviewer\" or actor_id == author_id:", "if role != \"reviewer\":")
    ts_ref = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function promote(flag, action, role, actorId) {
  const status = flag.status;
  const authorId = flag.author_id;
  if (action === "submit" && status === "draft") {
    if (role !== "author") throw new AppError("FORBIDDEN");
    return { status: "review" };
  }
  if (action === "approve" && status === "review") {
    if (role !== "reviewer" || actorId === authorId) throw new AppError("FORBIDDEN");
    return { status: "live" };
  }
  if (action === "disable" && status === "live") {
    if (role !== "admin") throw new AppError("FORBIDDEN");
    return { status: "disabled" };
  }
  if (action === "enable" && status === "disabled") {
    if (role !== "admin") throw new AppError("FORBIDDEN");
    return { status: "live" };
  }
  throw new AppError("ILLEGAL_TRANSITION");
}
'''
    ts_wrong = ts_ref.replace(
        "if (role !== \"reviewer\" || actorId === authorId) throw new AppError(\"FORBIDDEN\");",
        "if (role !== \"reviewer\") throw new AppError(\"FORBIDDEN\");",
    )
    own = {"status": "review", "author_id": "u1"}
    draft = {"status": "draft", "author_id": "u1"}
    cases = [
        case("submit", "public", [step("promote", [draft, "submit", "author", "u1"], ret({"status": "review"}))]),
        case("other_reviewer", "public", [step("promote", [own, "approve", "reviewer", "u2"], ret({"status": "live"}))]),
        case("author_approves_own", "hidden", [step("promote", [own, "approve", "reviewer", "u1"], err("FORBIDDEN"))]),
        case("author_role_approves", "hidden", [step("promote", [own, "approve", "author", "u2"], err("FORBIDDEN"))]),
        case("disable_from_review", "hidden", [step("promote", [own, "disable", "admin", "u9"], err("ILLEGAL_TRANSITION"))]),
    ]
    return make_task(
        task_id="flag-promotion",
        archetype="state-machines",
        kind="implement",
        split="dev",
        entry_py="flags.py",
        entry_ts="flags.ts",
        task_md="""
Add promote(flag, action, role, actor_id). flag is `{status, author_id}`. Return `{status}`.

The author submits a draft (draft → review). A reviewer approves a flag in review (review → live), but not their own flag: actor_id must differ from author_id, even if the author also has the reviewer role. An admin disables a live flag (live → disabled) and enables a disabled flag (disabled → live).

If the actor is the wrong role, or is the author approving their own flag, raise FORBIDDEN. If the action does not apply to this status, raise ILLEGAL_TRANSITION.
""",
        reasons=[
            ("author_approves_own", "The request says a reviewer cannot approve their own flag, even with the reviewer role. actor u1 is the author, so this is FORBIDDEN."),
            ("author_role_approves", "Approving is a reviewer action. An author who is not acting as reviewer is FORBIDDEN even when they are not the same person as the case that checks self-approval. Here the role is author, so it is FORBIDDEN."),
            ("disable_from_review", "Disable only applies to a live flag. Disabling a flag in review is ILLEGAL_TRANSITION."),
        ],
        cases=cases,
        py=pack("flags.py", py_stub([("promote", "flag, action, role, actor_id")]), py_ref, py_wrong),
        ts=pack("flags.ts", ts_stub([("promote", "flag, action, role, actorId")]), ts_ref, ts_wrong),
    )


def refund_approval():
    rules_py = '''RULES = {
    ("requested", "approve", "finance"): "approved",
    ("requested", "reject", "finance"): "rejected",
    ("approved", "pay", "system"): "paid",
}


'''
    rules_ts = '''const RULES = [
  ["requested", "approve", "finance", "approved"],
  ["requested", "reject", "finance", "rejected"],
  ["approved", "pay", "system", "paid"],
];


'''
    starter_rules_py = '''RULES = {
    ("requested", "approve", "finance"): "approved",
    ("requested", "reject", "finance"): "rejected",
    ("requested", "pay", "finance"): "paid",
    ("approved", "pay", "system"): "paid",
}


'''
    starter_rules_ts = '''const RULES = [
  ["requested", "approve", "finance", "approved"],
  ["requested", "reject", "finance", "rejected"],
  ["requested", "pay", "finance", "paid"],
  ["approved", "pay", "system", "paid"],
];


'''
    fn = '''
def transition(refund, action, role):
    return {"status": _advance(refund["status"], action, role, RULES)}
'''
    py_ref = "from errors import AppError\n\n" + rules_py + PY_MACHINE + fn
    py_starter = "from errors import AppError\n\n" + starter_rules_py + PY_MACHINE + fn
    # wrong keeps the jump but checks roles, which is the starter if starter uses _advance correctly
    # including the illegal finance pay. Public doesn't use pay-from-requested.
    # A role-ignoring wrong would also pass public. The starter IS the plausible bug: finance can jump to paid.
    ts_fn = '''
export function transition(refund, action, role) {
  return { status: advance(refund.status, action, role, RULES) };
}
'''
    ts_ref = 'import { AppError } from "./errors.ts";\n\n' + rules_ts + TS_MACHINE + ts_fn
    ts_starter = 'import { AppError } from "./errors.ts";\n\n' + starter_rules_ts + TS_MACHINE + ts_fn
    cases = [
        case("approve", "public", [step("transition", [{"status": "requested"}, "approve", "finance"], ret({"status": "approved"}))]),
        case("pay_approved", "public", [step("transition", [{"status": "approved"}, "pay", "system"], ret({"status": "paid"}))]),
        case("finance_pays_requested", "hidden", [step("transition", [{"status": "requested"}, "pay", "finance"], err("ILLEGAL_TRANSITION"))]),
        case("requester_approves", "hidden", [step("transition", [{"status": "requested"}, "approve", "requester"], err("FORBIDDEN"))]),
    ]
    return make_task(
        task_id="refund-approval",
        archetype="state-machines",
        kind="edit",
        split="dev",
        entry_py="refunds.py",
        entry_ts="refunds.ts",
        task_md="""
Refunds should not jump from requested to paid. transition(refund, action, role) currently lets finance pay a requested refund directly. Remove that.

Finance may approve or reject a requested refund (requested → approved or rejected). The system pays an approved refund (approved → paid). A requester cannot approve. Rejected and paid are terminal.

If another role could take the action from this status, raise FORBIDDEN. If the action is not available from this status, raise ILLEGAL_TRANSITION. Return `{status}`.
""",
        reasons=[
            ("finance_pays_requested", "The request says to remove the jump from requested to paid. Paying is only from approved, so finance paying a requested refund is ILLEGAL_TRANSITION."),
            ("requester_approves", "The request says a requester cannot approve. Approve is a finance action, so a requester gets FORBIDDEN."),
        ],
        cases=cases,
        py=pack("refunds.py", py_starter, py_ref, py_starter, {"errors.py": PY_ERROR}),
        ts=pack("refunds.ts", ts_starter, ts_ref, ts_starter, {"errors.ts": TS_ERROR}),
    )


def shipment_status():
    rules_py = '''RULES = {
    ("created", "pack", "warehouse"): "packed",
    ("packed", "ship", "warehouse"): "shipped",
    ("shipped", "deliver", "system"): "delivered",
    ("created", "cancel", "customer"): "cancelled",
    ("packed", "cancel", "customer"): "cancelled",
}


'''
    rules_ts = '''const RULES = [
  ["created", "pack", "warehouse", "packed"],
  ["packed", "ship", "warehouse", "shipped"],
  ["shipped", "deliver", "system", "delivered"],
  ["created", "cancel", "customer", "cancelled"],
  ["packed", "cancel", "customer", "cancelled"],
];


'''
    fn = '''
def transition(shipment, action, role):
    return {"status": _advance(shipment["status"], action, role, RULES)}
'''
    py_ref = PY_ERROR + rules_py + PY_MACHINE + fn
    py_wrong = PY_ERROR + rules_py + PY_MACHINE_WRONG + fn
    ts_fn = '''
export function transition(shipment, action, role) {
  return { status: advance(shipment.status, action, role, RULES) };
}
'''
    ts_ref = TS_ERROR + rules_ts + TS_MACHINE + ts_fn
    ts_wrong = TS_ERROR + rules_ts + TS_MACHINE_WRONG + ts_fn
    cases = [
        case("pack_and_ship", "public", [
            step("transition", [{"status": "created"}, "pack", "warehouse"], ret({"status": "packed"})),
            step("transition", [{"status": "packed"}, "ship", "warehouse"], ret({"status": "shipped"})),
        ]),
        case("customer_packs", "hidden", [step("transition", [{"status": "created"}, "pack", "customer"], err("FORBIDDEN"))]),
        case("cancel_shipped", "hidden", [step("transition", [{"status": "shipped"}, "cancel", "customer"], err("ILLEGAL_TRANSITION"))]),
        case("cancel_packed", "hidden", [step("transition", [{"status": "packed"}, "cancel", "customer"], ret({"status": "cancelled"}))]),
    ]
    return make_task(
        task_id="shipment-status",
        archetype="state-machines",
        kind="implement",
        split="holdout",
        entry_py="shipments.py",
        entry_ts="shipments.ts",
        task_md="""
Add transition(shipment, action, role) for a shipment `{status}`. Return `{status}`.

Warehouse packs a created shipment (created → packed) and ships a packed one (packed → shipped). The system delivers a shipped shipment (shipped → delivered). The customer may cancel a created or packed shipment (→ cancelled). A shipped shipment cannot be cancelled.

If another role could do this action from this status, raise FORBIDDEN. If nobody can, raise ILLEGAL_TRANSITION.
""",
        reasons=[
            ("customer_packs", "Packing is a warehouse action. A customer packing a created shipment is FORBIDDEN."),
            ("cancel_shipped", "The request says a shipped shipment cannot be cancelled, so this is ILLEGAL_TRANSITION."),
            ("cancel_packed", "The request says the customer may cancel a packed shipment. That transition is allowed and ends cancelled."),
        ],
        cases=cases,
        py=pack("shipments.py", py_stub([("transition", "shipment, action, role")]), py_ref, py_wrong),
        ts=pack("shipments.ts", ts_stub([("transition", "shipment, action, role")]), ts_ref, ts_wrong),
    )


def access_grant():
    py_ref = '''from errors import AppError


def decide(request, action, role, actor_id):
    if request["status"] != "pending":
        raise AppError("ILLEGAL_TRANSITION")
    if action not in {"approve", "deny"}:
        raise AppError("ILLEGAL_TRANSITION")
    if role != "approver" or actor_id == request["requester_id"]:
        raise AppError("FORBIDDEN")
    return {"status": "approved" if action == "approve" else "denied"}
'''
    py_wrong = py_ref.replace(
        'if role != "approver" or actor_id == request["requester_id"]:',
        'if role != "approver":',
    )
    ts_ref = '''import { AppError } from "./errors.ts";

export function decide(request, action, role, actorId) {
  if (request.status !== "pending") throw new AppError("ILLEGAL_TRANSITION");
  if (action !== "approve" && action !== "deny") throw new AppError("ILLEGAL_TRANSITION");
  if (role !== "approver" || actorId === request.requester_id) throw new AppError("FORBIDDEN");
  return { status: action === "approve" ? "approved" : "denied" };
}
'''
    ts_wrong = ts_ref.replace(
        "if (role !== \"approver\" || actorId === request.requester_id) throw new AppError(\"FORBIDDEN\");",
        "if (role !== \"approver\") throw new AppError(\"FORBIDDEN\");",
    )
    pending = {"status": "pending", "requester_id": "u1"}
    cases = [
        case("other_approver", "public", [step("decide", [pending, "approve", "approver", "u2"], ret({"status": "approved"}))]),
        case("deny", "public", [step("decide", [pending, "deny", "approver", "u2"], ret({"status": "denied"}))]),
        case("self_approve", "hidden", [step("decide", [pending, "approve", "approver", "u1"], err("FORBIDDEN"))]),
        case("self_deny", "hidden", [step("decide", [pending, "deny", "approver", "u1"], err("FORBIDDEN"))]),
        case("already_approved", "hidden", [step("decide", [{"status": "approved", "requester_id": "u1"}, "approve", "approver", "u2"], err("ILLEGAL_TRANSITION"))]),
    ]
    return make_task(
        task_id="access-grant",
        archetype="state-machines",
        kind="edit",
        split="holdout",
        entry_py="access.py",
        entry_ts="access.ts",
        task_md="""
decide(request, action, role, actor_id) lets the requester approve their own access request. Stop that.

request is `{status, requester_id}`. From pending, an approver may approve or deny, but actor_id must not equal requester_id. Approve returns `{status: "approved"}`. Deny returns `{status: "denied"}`. Any action from a non-pending request is ILLEGAL_TRANSITION, including a second decision. The wrong role, or the requester acting as approver, is FORBIDDEN.
""",
        reasons=[
            ("self_approve", "The request says actor_id must not equal requester_id. u1 approving their own pending request is FORBIDDEN."),
            ("self_deny", "The same separation applies to deny. The requester cannot deny their own request either."),
            ("already_approved", "The request says any action from a non-pending request is ILLEGAL_TRANSITION, including a second approval."),
        ],
        cases=cases,
        py=pack("access.py", py_wrong, py_ref, py_wrong, {"errors.py": PY_ERROR}),
        ts=pack("access.ts", ts_wrong, ts_ref, ts_wrong, {"errors.ts": TS_ERROR}),
    )
