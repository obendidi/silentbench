Add transition(order, action, role). order is `{status}`. Return `{status}` for the new state.

A customer may place a draft (draft → placed) and cancel a draft or a placed order (→ cancelled). A clerk may mark a placed order paid (placed → paid) and ship a paid order (paid → shipped). Nobody acts on shipped or cancelled orders.

If this role cannot do the action but some other role could from this status, raise FORBIDDEN. If the action is not available from this status for anyone, raise ILLEGAL_TRANSITION. Do not invent extra transitions.
