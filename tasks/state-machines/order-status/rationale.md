# Rationale

## customer_pays

Paying a placed order is a clerk action. A customer attempting it is FORBIDDEN, not a successful payment.

## ship_draft

Shipping is only from paid, so shipping a draft is ILLEGAL_TRANSITION even for a clerk.

## cancel_shipped

The request says nobody acts on a shipped order, so cancel is ILLEGAL_TRANSITION.

## clerk_places

Placing a draft is a customer action. A clerk doing it is FORBIDDEN.
