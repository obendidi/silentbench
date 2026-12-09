Add transition(invoice, action, role) for an invoice `{status}`. Return `{status}`.

A clerk can issue a draft (draft → issued) and void a draft or an issued invoice (→ void). The system can pay an issued invoice (issued → paid). A paid invoice cannot be voided. A draft cannot be paid.

If another role could do this action from this status, raise FORBIDDEN. If the action does not exist from this status, raise ILLEGAL_TRANSITION.
