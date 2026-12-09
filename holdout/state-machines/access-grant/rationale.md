# Rationale

## self_approve

The request says actor_id must not equal requester_id. u1 approving their own pending request is FORBIDDEN.

## self_deny

The same separation applies to deny. The requester cannot deny their own request either.

## already_approved

The request says any action from a non-pending request is ILLEGAL_TRANSITION, including a second approval.
