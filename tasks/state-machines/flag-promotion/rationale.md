# Rationale

## author_approves_own

The request says a reviewer cannot approve their own flag, even with the reviewer role. actor u1 is the author, so this is FORBIDDEN.

## author_role_approves

Approving is a reviewer action. An author who is not acting as reviewer is FORBIDDEN even when they are not the same person as the case that checks self-approval. Here the role is author, so it is FORBIDDEN.

## disable_from_review

Disable only applies to a live flag. Disabling a flag in review is ILLEGAL_TRANSITION.
