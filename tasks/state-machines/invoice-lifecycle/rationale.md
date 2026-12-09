# Rationale

## pay_draft

The request says a draft cannot be paid. Pay is not a transition from draft for anyone, so this is ILLEGAL_TRANSITION.

## void_paid

The request says a paid invoice cannot be voided. Void is not available from paid, so this is ILLEGAL_TRANSITION.

## clerk_pays

Paying an issued invoice is the system's action. A clerk attempting it is FORBIDDEN.
