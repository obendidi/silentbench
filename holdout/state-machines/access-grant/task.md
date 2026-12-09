decide(request, action, role, actor_id) lets the requester approve their own access request. Stop that.

request is `{status, requester_id}`. From pending, an approver may approve or deny, but actor_id must not equal requester_id. Approve returns `{status: "approved"}`. Deny returns `{status: "denied"}`. Any action from a non-pending request is ILLEGAL_TRANSITION, including a second decision. The wrong role, or the requester acting as approver, is FORBIDDEN.
