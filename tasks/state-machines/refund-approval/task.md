Refunds should not jump from requested to paid. transition(refund, action, role) currently lets finance pay a requested refund directly. Remove that.

Finance may approve or reject a requested refund (requested → approved or rejected). The system pays an approved refund (approved → paid). A requester cannot approve. Rejected and paid are terminal.

If another role could take the action from this status, raise FORBIDDEN. If the action is not available from this status, raise ILLEGAL_TRANSITION. Return `{status}`.
