Add promote(flag, action, role, actor_id). flag is `{status, author_id}`. Return `{status}`.

The author submits a draft (draft → review). A reviewer approves a flag in review (review → live), but not their own flag: actor_id must differ from author_id, even if the author also has the reviewer role. An admin disables a live flag (live → disabled) and enables a disabled flag (disabled → live).

If the actor is the wrong role, or is the author approving their own flag, raise FORBIDDEN. If the action does not apply to this status, raise ILLEGAL_TRANSITION.
