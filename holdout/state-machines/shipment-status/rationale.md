# Rationale

## customer_packs

Packing is a warehouse action. A customer packing a created shipment is FORBIDDEN.

## cancel_shipped

The request says a shipped shipment cannot be cancelled, so this is ILLEGAL_TRANSITION.

## cancel_packed

The request says the customer may cancel a packed shipment. That transition is allowed and ends cancelled.
