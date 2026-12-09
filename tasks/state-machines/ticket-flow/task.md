transition(ticket, action, role) currently ignores who is asking. Ticket status is on `{status}`.

A reporter may withdraw an open ticket (open → closed) and close a resolved ticket (resolved → closed). An agent may pend an open ticket (open → pending), resume a pending ticket (pending → open), and resolve an open or pending ticket (→ resolved). A reporter cannot resolve. An agent cannot close.

If another role could take this action from this status, raise FORBIDDEN. If nobody can, raise ILLEGAL_TRANSITION. Return `{status}` with the new state. The happy paths already work; the missing piece is the role check.
